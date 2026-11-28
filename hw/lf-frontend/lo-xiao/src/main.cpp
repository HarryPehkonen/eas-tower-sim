// lo-xiao — an LF signal source and local oscillator for the EAS sound-card receiver.
//
// Pin D1 (GPIO3) drives a square wave of any frequency from ~1 kHz to ~300 kHz through a
// small coil, directly from the pin, with a series resistor to set the current. That one
// signal does three jobs: it generates a known magnetic field for bench-testing stage 1,
// it is the chopper's local oscillator for stage 2, and by sweeping it you can plot your
// own loop's resonance without owning a VNA.
//
// The radio is never started: a WiFi transmit burst would put 2.4 GHz hash and supply
// ripple into a measurement that cares about microvolts in the 58 kHz band.
//
// Serial console at 115200:
//   f59000     set frequency in Hz (also just type a number)
//   s          toggle a slow sweep of ±2 kHz around the set frequency
//   on / off   enable or disable the output
//   ?          help
//
#include <Arduino.h>

static const int PIN_OUT = D1;          // GPIO3 on the XIAO ESP32C3, the pad next to 5V's side
static const int LEDC_BITS = 8;         // 8-bit duty is plenty for a square

static uint32_t g_freq = 59000;
static bool     g_on = true;
static bool     g_sweep = false;
static uint32_t g_sweep_start_ms = 0;

static void apply_tone() {
    ledcWrite(PIN_OUT, g_on ? 128 : 0);   // 128/255 ≈ 50 % duty
}

static void set_freq(uint32_t hz) {
    if (hz < 1000)   hz = 1000;           // below this the pin's edges get coarse
    if (hz > 300000) hz = 300000;         // LEDC ceiling at 8-bit resolution
    g_freq = hz;
    ledcChangeFrequency(PIN_OUT, g_freq, LEDC_BITS);
    apply_tone();
    Serial.printf("f = %lu Hz\n", (unsigned long)g_freq);
}

static void help() {
    Serial.println("f<Hz> set frequency (e.g. f59000) | s sweep ±2 kHz | on | off | ?");
    Serial.printf("now: %lu Hz, output %s, sweep %s\n",
                  (unsigned long)g_freq, g_on ? "on" : "off", g_sweep ? "on" : "off");
}

void setup() {
    Serial.begin(115200);
    delay(300);
    // Hold the output low until the PWM is configured, so the coil never sees a glitch.
    pinMode(PIN_OUT, OUTPUT);
    digitalWrite(PIN_OUT, LOW);
    if (!ledcAttach(PIN_OUT, g_freq, LEDC_BITS)) {
        Serial.println("LEDC attach failed");
    }
    apply_tone();
    Serial.println("\nlo-xiao — LF source / local oscillator");
    help();
}

void loop() {
    // console
    if (Serial.available()) {
        String line = Serial.readStringUntil('\n');
        line.trim();
        String low = line; low.toLowerCase();
        if (low == "on")        { g_on = true;  apply_tone(); Serial.println("output on"); }
        else if (low == "off")  { g_on = false; apply_tone(); Serial.println("output off"); }
        else if (low == "s")    { g_sweep = !g_sweep; g_sweep_start_ms = millis();
                                  Serial.printf("sweep %s\n", g_sweep ? "on" : "off"); }
        else if (low == "?" || low == "h") { help(); }
        else {
            String num = line;
            if (num.startsWith("f") || num.startsWith("F")) num = num.substring(1);
            long v = num.toInt();
            if (v >= 1000) set_freq((uint32_t)v);
            else if (line.length()) { Serial.print("?"); help(); }
        }
    }

    // sweep: ±2 kHz in 4 Hz steps, one step every 40 ms ≈ 40 s for the full pass
    if (g_sweep) {
        uint32_t elapsed = millis() - g_sweep_start_ms;
        const uint32_t period_ms = 40000;
        float phase = (float)(elapsed % period_ms) / period_ms;       // 0..1
        uint32_t hz = g_freq - 2000 + (uint32_t)(phase * 4000.0f);
        ledcChangeFrequency(PIN_OUT, hz, LEDC_BITS);
        apply_tone();
        Serial.printf("sweep %lu\n", (unsigned long)hz);              // one line per step, for the log
        delay(40);
    }
}
