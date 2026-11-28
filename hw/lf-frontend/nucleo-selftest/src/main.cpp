// nucleo-selftest — the board makes a 58 kHz magnetic field and then listens to it.
//
// One Nucleo does the whole self-proving loop, which is what makes this a test rather than a
// demonstration: TIM1 puts a square wave out of D7 into the transmit coil, and TIM2 triggers
// ADC1 on A0 (through the bias network) sampled by DMA at 400 kSa/s. The firmware runs an FFT
// and reports the peak, so any change you make to the receive loop shows up as a number.
//
// Why the HAL and not analogRead(): a conversion restarted by software after each result is
// what caps naive STM32 acquisition in the tens of kHz. Timer-triggered conversion with DMA
// costs no CPU and holds the sample interval exact.
//
// Wiring
//   D7  (PA8) ── 47–100 Ω ── transmit coil ── GND
//   A0  (PA0) ── bias network midpoint   (10 kΩ to 3.3 V, 10 kΩ to GND, 100 nF to GND)
//                 receive loop across the bias network: one lead to A0, the other to GND
//   D13 (PA5) blinks at 1 Hz when idle
//
// The bias is not optional: the loop produces a bipolar signal and the ADC only accepts
// 0–3.3 V. 28-cycle sampling at 21 MHz tolerates the 5 kΩ source impedance of that divider.
//
// Console (115200 over the ST-LINK virtual COM port):
//   f58000   set transmit frequency (a bare number works too)
//   s        sweep 54–62 kHz, one CSV line per step
//   on/off   enable or disable the transmit coil
//   ?        help
//
#include <Arduino.h>
#include "stm32f4xx_hal.h"

#define PIN_PWM    PA8        // Arduino D7  → TIM1_CH1
#define PIN_ADC    PA0        // Arduino A0  → ADC1_IN0
#define PIN_LED    PA5        // Arduino D13 → LD2

#define FFT_N      1024
#define SAMPLE_HZ  400000.0f  // TIM2 update → 12-bit conversions, 56+12 ADC clocks each
#define FS_3V3     3.3f

static uint16_t adc_buf[FFT_N];
static float    fr[FFT_N], fi[FFT_N];

static ADC_HandleTypeDef hadc1;
static DMA_HandleTypeDef hdma_adc1;
static TIM_HandleTypeDef htim1;   // PWM source
static TIM_HandleTypeDef htim2;   // ADC trigger

static uint32_t g_freq    = 58000;
static bool     g_out_on  = true;
static bool     g_sweep   = false;
static uint32_t g_sweep_t0 = 0, g_last_led = 0;

// ── hardware setup ───────────────────────────────────────────────────────────────────────
static void dma_init(void) {
    __HAL_RCC_DMA2_CLK_ENABLE();
    hdma_adc1.Instance                 = DMA2_Stream0;      // the only valid mapping for ADC1
    hdma_adc1.Init.Channel             = DMA_CHANNEL_0;
    hdma_adc1.Init.Direction           = DMA_PERIPH_TO_MEMORY;
    hdma_adc1.Init.PeriphInc           = DMA_PINC_DISABLE;
    hdma_adc1.Init.MemInc              = DMA_MINC_ENABLE;
    hdma_adc1.Init.PeriphDataAlignment = DMA_PDATAALIGN_HALFWORD;
    hdma_adc1.Init.MemDataAlignment    = DMA_MDATAALIGN_HALFWORD;
    hdma_adc1.Init.Mode                = DMA_CIRCULAR;
    hdma_adc1.Init.Priority            = DMA_PRIORITY_HIGH;
    HAL_DMA_Init(&hdma_adc1);
    __HAL_LINKDMA(&hadc1, DMA_Handle, hdma_adc1);

    HAL_NVIC_SetPriority(DMA2_Stream0_IRQn, 1, 0);
    HAL_NVIC_EnableIRQ(DMA2_Stream0_IRQn);
}

// Enabling the interrupt without defining its handler is a hang, not a warning: the first
// transfer-complete vectors to the startup file's Default_Handler, which is an infinite loop,
// and the firmware stops mid-capture with no output at all. HAL_ADC_Start_DMA runs the DMA in
// interrupt mode, so the handler has to exist even though nothing here needs the callback.
extern "C" void DMA2_Stream0_IRQHandler(void) {
    HAL_DMA_IRQHandler(&hdma_adc1);
}

static void adc_init(void) {
    __HAL_RCC_ADC1_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    GPIO_InitTypeDef g = {0};
    g.Pin  = GPIO_PIN_0;
    g.Mode = GPIO_MODE_ANALOG;
    g.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(GPIOA, &g);

    hadc1.Instance                   = ADC1;
    hadc1.Init.ClockPrescaler        = ADC_CLOCK_SYNC_PCLK_DIV4;   // 84/4 = 21 MHz, inside the
                                                                  // F401's 36 MHz ADC limit
    hadc1.Init.Resolution            = ADC_RESOLUTION_12B;
    hadc1.Init.ScanConvMode          = DISABLE;
    hadc1.Init.ContinuousConvMode    = DISABLE;                    // the timer decides
    hadc1.Init.DiscontinuousConvMode = DISABLE;
    hadc1.Init.ExternalTrigConv      = ADC_EXTERNALTRIGCONV_T2_TRGO;
    hadc1.Init.ExternalTrigConvEdge  = ADC_EXTERNALTRIGCONVEDGE_RISING;
    hadc1.Init.DataAlign             = ADC_DATAALIGN_RIGHT;
    hadc1.Init.NbrOfConversion       = 1;
    hadc1.Init.DMAContinuousRequests = ENABLE;
    hadc1.Init.EOCSelection          = ADC_EOC_SEQ_CONV;
    HAL_ADC_Init(&hadc1);

    ADC_ChannelConfTypeDef c = {0};
    c.Channel      = ADC_CHANNEL_0;
    c.Rank         = 1;
    c.SamplingTime = ADC_SAMPLETIME_28CYCLES;   // 40 clocks at 21 MHz → 525 kSa/s of headroom,
    c.Offset       = 0;                          // and still tolerant of the bias divider
    HAL_ADC_ConfigChannel(&hadc1, &c);

    // No self-calibration call. STM32duino's pack omits both the ADCEx module and the
    // ADC_CR2_CAL bit name for this device — I checked every other symbol used here and they
    // are all present — and the F4's calibration only trims offset error. This measurement is
    // relative: dBFS against the array's own peak, plus a bias check good to tens of
    // millivolts. HAL_ADC_Start_DMA powers the ADC, so there is nothing to do here.
}

static void trigger_init(void) {
    // TIM2 on APB1: 84 MHz timer clock → 400 kHz update → TRGO → one conversion per update
    __HAL_RCC_TIM2_CLK_ENABLE();
    htim2.Instance               = TIM2;
    htim2.Init.Prescaler         = 0;
    htim2.Init.CounterMode       = TIM_COUNTERMODE_UP;
    htim2.Init.Period            = (uint32_t)(84000000.0f / SAMPLE_HZ) - 1;
    htim2.Init.ClockDivision     = TIM_CLOCKDIVISION_DIV1;
    htim2.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
    HAL_TIM_Base_Init(&htim2);

    TIM_MasterConfigTypeDef m = {0};
    m.MasterOutputTrigger = TIM_TRGO_UPDATE;
    m.MasterSlaveMode     = TIM_MASTERSLAVEMODE_DISABLE;
    HAL_TIMEx_MasterConfigSynchronization(&htim2, &m);
    HAL_TIM_Base_Start(&htim2);
}

static void pwm_init(void) {
    __HAL_RCC_TIM1_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    GPIO_InitTypeDef g = {0};
    g.Pin       = GPIO_PIN_8;
    g.Mode      = GPIO_MODE_AF_PP;
    g.Pull      = GPIO_NOPULL;
    g.Speed     = GPIO_SPEED_FREQ_HIGH;
    g.Alternate = GPIO_AF1_TIM1;
    HAL_GPIO_Init(GPIOA, &g);

    htim1.Instance               = TIM1;
    htim1.Init.Prescaler         = 0;
    htim1.Init.CounterMode       = TIM_COUNTERMODE_UP;
    htim1.Init.Period            = 1000;
    htim1.Init.ClockDivision     = TIM_CLOCKDIVISION_DIV1;
    htim1.Init.RepetitionCounter = 0;
    htim1.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_ENABLE;
    HAL_TIM_PWM_Init(&htim1);

    TIM_OC_InitTypeDef oc = {0};
    oc.OCMode     = TIM_OCMODE_PWM1;
    oc.Pulse      = 500;
    oc.OCPolarity = TIM_OCPOLARITY_HIGH;
    oc.OCFastMode = TIM_OCFAST_DISABLE;
    HAL_TIM_PWM_ConfigChannel(&htim1, &oc, TIM_CHANNEL_1);
    HAL_TIM_PWM_Start(&htim1, TIM_CHANNEL_1);
    __HAL_TIM_MOE_ENABLE(&htim1);   // TIM1 is an advanced timer: PWM stays silent without this
}

static void set_freq(uint32_t hz) {
    if (hz < 1000)   hz = 1000;
    if (hz > 200000) hz = 200000;
    g_freq = hz;
    uint32_t period = (uint32_t)(84000000.0f / hz);
    __HAL_TIM_SET_AUTORELOAD(&htim1, period - 1);
    __HAL_TIM_SET_COMPARE(&htim1, TIM_CHANNEL_1, period / 2);
    // NB: never digitalWrite() this pin. PA8 is in alternate-function mode once TIM1 owns it,
    // and a digitalWrite would silently return it to GPIO — the coil would go quiet with the
    // firmware apparently running. Enable/disable with HAL_TIM_PWM_Start/Stop instead.
    Serial.printf("f = %lu Hz  (period %lu counts)\n", (unsigned long)g_freq,
                  (unsigned long)__HAL_TIM_GET_AUTORELOAD(&htim1) + 1);
}

// ── analysis ─────────────────────────────────────────────────────────────────────────────
static void capture(void) {
    HAL_ADC_Start_DMA(&hadc1, (uint32_t *)adc_buf, FFT_N);
    HAL_Delay(8);                                   // 1024 samples at 400 kSa/s = 2.6 ms
    HAL_ADC_Stop_DMA(&hadc1);
}

static float dc_volts(void) {
    uint32_t s = 0;
    for (int i = 0; i < FFT_N; i++) s += adc_buf[i];
    return (s / (float)FFT_N) * FS_3V3 / 4095.0f;
}

// iterative radix-2 Cooley–Tukey, in place
static void fft(void) {
    for (int i = 0; i < FFT_N; i++) { fr[i] = (float)adc_buf[i]; fi[i] = 0.0f; }
    for (int i = 0; i < FFT_N; i++) {               // Hann window, to keep one peak one peak
        float w = 0.5f * (1.0f - cosf(2.0f * PI * i / (FFT_N - 1)));
        fr[i] *= w;
    }
    for (int i = 1, j = 0; i < FFT_N; i++) {        // bit reversal
        int bit = FFT_N >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) { float t = fr[i]; fr[i] = fr[j]; fr[j] = t; }
    }
    for (int len = 2; len <= FFT_N; len <<= 1) {
        float ang = -2.0f * PI / len;
        float wr = cosf(ang), wi = sinf(ang);
        for (int i = 0; i < FFT_N; i += len) {
            float cr = 1.0f, ci = 0.0f;
            for (int k = 0; k < len / 2; k++) {
                float ur = fr[i + k],           ui = fi[i + k];
                float vr = fr[i + k + len / 2] * cr - fi[i + k + len / 2] * ci;
                float vi = fr[i + k + len / 2] * ci + fi[i + k + len / 2] * cr;
                fr[i + k] = ur + vr;            fi[i + k] = ui + vi;
                fr[i + k + len / 2] = ur - vr;  fi[i + k + len / 2] = ui - vi;
                float ncr = cr * wr - ci * wi;
                ci = cr * wi + ci * wr; cr = ncr;
            }
        }
    }
}

static void report(const char *tag) {
    fft();
    int    lo = (int)(40000.0f / SAMPLE_HZ * FFT_N);     // look where 58 kHz lives
    int    hi = (int)(80000.0f / SAMPLE_HZ * FFT_N);
    float  best = 0.0f; int bestk = lo;
    for (int k = lo; k <= hi; k++) {
        float m = sqrtf(fr[k] * fr[k] + fi[k] * fi[k]);
        if (m > best) { best = m; bestk = k; }
    }
    long hz   = lroundf(bestk * SAMPLE_HZ / FFT_N);
    float dbf = 20.0f * log10f((best / (FFT_N / 4.0f)) / 2047.0f + 1e-12f);
    // Integer formatting on purpose: newlib-nano in this toolchain carries no float printf,
    // so %.1f would print nothing at all. Tenths of a dB and millivolts instead.
    long db10 = lroundf(dbf * 10.0f), mv = lroundf(dc_volts() * 1000.0f);
    if (tag) Serial.printf("%s,%lu,%ld,%ld\n", tag, (unsigned long)g_freq, hz, db10);
    else     Serial.printf("peak %ld Hz (asked %lu), %ld.%ld dBFS, bias %ld mV\n",
                           hz, (unsigned long)g_freq, db10 / 10, labs(db10 % 10), mv);
}

static void help(void) {
    Serial.println("f<Hz> | s sweep 54-62 kHz | on | off | ?");
    Serial.printf("now %lu Hz, output %s, sweep %s\n", (unsigned long)g_freq,
                  g_out_on ? "on" : "off", g_sweep ? "on" : "off");
}

// ── arduino entry points ─────────────────────────────────────────────────────────────────
void setup() {
    Serial.begin(115200);
    delay(400);
    pinMode(PIN_LED, OUTPUT);
    digitalWrite(PIN_LED, HIGH);          // held low only by the write in set_freq
    pinMode(PIN_PWM, OUTPUT);
    digitalWrite(PIN_PWM, LOW);           // coil quiet until the timer is running

    adc_init();
    dma_init();
    trigger_init();
    pwm_init();
    set_freq(g_freq);

    Serial.println("\nnucleo-selftest — transmit on D7, receive on A0, 400 kSa/s, 1024-point FFT");
    help();
}

void loop() {
    if (Serial.available()) {
        String line = Serial.readStringUntil('\n');
        line.trim();
        String low = line; low.toLowerCase();
        if (low == "on")       { g_out_on = true;  HAL_TIM_PWM_Start(&htim1, TIM_CHANNEL_1);
                                 Serial.println("coil on"); }
        else if (low == "off") { g_out_on = false; HAL_TIM_PWM_Stop(&htim1, TIM_CHANNEL_1);
                                 Serial.println("coil off"); }
        else if (low == "s")   { g_sweep = !g_sweep; g_sweep_t0 = millis();
                                 Serial.printf("sweep %s\n", g_sweep ? "on (54-62 kHz, CSV lines)" : "off"); }
        else if (low == "?" || low == "h") help();
        else {
            String num = line;
            if (num.startsWith("f") || num.startsWith("F")) num = num.substring(1);
            long v = num.toInt();
            if (v >= 1000) set_freq((uint32_t)v);
            else if (line.length()) { Serial.print("? "); help(); }
        }
    }

    if (g_sweep) {
        const uint32_t span = 8000, steps = 40;               // 54.0 → 62.0 kHz
        uint32_t n = ((millis() - g_sweep_t0) / 400) % steps;
        uint32_t hz = 54000 + n * span / steps;
        set_freq(hz);
        HAL_Delay(40);                                        // a Q=50 loop settles in ~1 ms
        if (g_out_on) { capture(); report("SWEEP"); }
        HAL_Delay(160);
    } else {
        if (g_out_on) { capture(); report(nullptr); }
        if (millis() - g_last_led > 500) { g_last_led = millis(); HAL_GPIO_TogglePin(GPIOA, GPIO_PIN_5); }
        HAL_Delay(1000);
    }
}
