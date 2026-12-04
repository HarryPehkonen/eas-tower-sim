# Field build — the Nucleo rig in a box

**Status: decisions only. Nothing is built and no firmware exists for any of this yet.**
Recorded 2026-12-03 so the reasoning survives the context switch; the build sheet is still
`bench_rig.svg` and the firmware is still `nucleo-selftest/`.

## Which coil is which

| | Coil A — receiver | Coil B — transmitter |
|---|---|---|
| Turns / size | 8–20, ~300 mm square | 20–40 on a 36 mm former |
| Core | air | plastic / card |
| Lives | **on the cord, out at the wand end** | **inside the case** |
| Job at a site | listens to the pedestal | calibration source only |

The 300 mm square is the **receiver**, the 36 mm former is the **transmitter**. This is the opposite
of how it was first described in conversation ("calibration coil, 30 × 30 cm; wand, 36 mm"), and the
correction is what makes the packaging sensible: the coil you move around should be the one that
listens. The calibration coil only has to be near the loop when you self-test, so it can live in the
lid.

## The cord

4-pair telephony cable, permanent, one pair carrying the loop.

- **One pair for the loop; the other three pairs open at both ends.** Floating copper carries no
  current, so it cannot act as a loop. A spare pair bonded to ground at *both* ends would be one.
- **If the cable has a foil shield, ground it at the case end only.** Both ends makes the shield a
  loop; at 58 kHz that hardly matters, but there is no reason to do it.
- Twist right up to the loop's terminals, strain-relieve through a gland, and leave a service loop
  inside the case so the cord cannot tug the joints.

Why 2 m of it is harmless — the numbers:

- λ(58 kHz) = 5.2 km, so **2 m is λ/2600**. No transmission-line behaviour, no matching.
- 24 AWG is ~0.085 Ω/m → **~0.34 Ω round trip**, against the loop's ~255 Ω of reactance.
- Twisted pair is ~50 pF/m → **~100 pF** for 2 m, against a 100 nF tuning capacitor: **~30 Hz** of
  resonance shift. Nothing.
- The number that *does* matter: **2 m of untwisted leads 50 mm apart enclose 0.1 m² — more than the
  0.09 m² loop itself.** Twisting is the whole reason the cord is invisible to the measurement.

## Power

USB battery bank into the **ST-LINK mini-USB** — that is the port that both powers the board and
carries the console, and its **+5 V** pin then feeds the LCD. Budget ~200 mA with the backlight, so
no bank will mistake it for a finished charge and sleep.

## Display — 16×2 HD44780

Two character LCDs on hand (`LOT-0004`) and twenty `PCF8574P` I2C expanders, so the interface is an
I2C backpack rather than six GPIO.

- **PCF8574 on D14 (PB9, SDA) / D15 (PB8, SCL)** — I2C1, the default `Wire` pins next to AREF.
- **The Nucleo has no I2C pull-ups on board: add 2 × 4.7 kΩ to 3.3 V.**
- **LCD VDD to +5 V (CN6 pin 5), PCF8574 VDD at 3.3 V, R/W tied to GND.** The mix needs no level
  shifter: HD44780's input threshold is 2.2 V, and with R/W grounded nothing is ever read back at
  5 V.
- Backlight through ~150 Ω. Contrast: no trimmer is in the parts record — a fixed divider of
  **8.2 kΩ top / 1 kΩ bottom off 5 V ≈ 0.54 V** is close, or use a 10 kΩ pot if the junk box has one.
- Content: page 1 `58012 Hz  -38.2 dB` / `bias 1.64 V  TX`; page 2 the sweep peak. The firmware
  already computes peak frequency, dBFS and bias volts — the display is only a second consumer.

## Buzzer

Four `CEB-1220-L100` piezo **elements** (8.5 kHz resonance) on hand — elements, not active buzzers.
A GPIO square through 100 Ω will be audible; add a PN2907A if it is too quiet.

**Drive it from the envelope, not the carrier.** 58 kHz is inaudible and a piezo will not reproduce
it, so firmware maps detected level to tick rate: silent below threshold, slow ticks near it, fast
ticks, then continuous. That is what lets him watch the aisle instead of the LCD.

## LEDs

Red and green 5 mm LEDs plus 100 panel holders are on hand. Three are worth a hole:

- **PWR** — green, hardwired through 1 kΩ.
- **TX** — lit while the calibration coil is driven.
- **CLIP** — red when the ADC sits within ~2 % of either rail. This is the one that matters: a
  saturated front end gives a confident, wrong number.

## Analog meter — not fitted

The buzzer covers eyes-free trend, and no moving-coil movement is in the record. If it is ever
wanted: 100 µA movement, 33 kΩ series, PWM through a two-stage RC (~0.1 s), reverse diode and 100 nF
across the movement.

## Pin map

- **PA8 / D7** — TIM1, 58 kHz transmit into coil B through R3 47–100 Ω
- **PA0 / A0** — ADC1_IN0, TIM2-triggered, DMA
- **D9 / PC7** — TIM3_CH2, buzzer tone
- **A1 / PA1** — TIM5_CH1, meter PWM (reserved, unused)
- **D4 / D5** — plain GPIO, TX and CLIP LEDs
- **D14 / D15** — I2C1 SDA / SCL

Avoid **D3/PB3** (SWO after reset) and **D6/PB10** (TIM2, the ADC trigger).

## Placement in the case

Coil B in the **lid**, in plastic, **at least 50 mm from the battery pack and its USB lead** — a
power bank is a metal can with a switch-mode converter in it. Mark the outside of the lid
"lay loop here" so the self-test has a repeatable position.

## Still open

- **Wand connector** — no terminal blocks in the parts record; check the junk box before buying.
  A 3.5 mm jack/socket pair or a 2-way screw terminal both work at 58 kHz.
- **Meter cutout** — provision it in the case even if the meter is never fitted?
- Firmware for display, buzzer, LEDs and the clip test does not exist yet.
