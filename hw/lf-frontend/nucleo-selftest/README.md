# nucleo-selftest — the board generates and receives, so the circuit proves itself

One Nucleo-F401RE does the whole bench test:

- **D7 (PA8)** puts a square wave out through 47–100 Ω into the **transmit coil**, via TIM1.
- **A0 (PA0)** reads the **receive loop** through a bias network, via ADC1 triggered by **TIM2
  and moved by DMA** at **400 kSa/s**, 1024 samples, with an FFT on board.
- **D13 (PA5)** blinks once a second when idle, so you know it is alive.
- The **ST-LINK** carries the console: `pio device monitor` at 115200.

Why the HAL instead of `analogRead`: a conversion restarted in software after each result is what
caps naive STM32 acquisition in the tens of kHz. Timer-triggered conversions with DMA cost no CPU
and keep the sample interval exact, which is what makes the FFT trustworthy.

## Wiring

**The full sheet, with every part and pin, is `bench_rig.svg` (source: `bench_rig_schematic.py`).**
The pin map is the whole interface:

| What | Nucleo pin | Arduino name | Notes |
|---|---|---|---|
| Coil B drive | PA8 | **D7** | TIM1_CH1, 58 kHz square, through 47–100 Ω |
| Loop A input | PA0 | **A0** | ADC1_IN0, at the bias divider's midpoint |
| Ground | GND | GND | one common ground for both sides |
| 3V3 | 3V3 | 3V3 | divider top and the D1 clamp cathode |
| Heartbeat LED | PA5 | D13 | built in — leave it alone |

**Corrected: the clamps go to the rails, not anti-parallel to ground.** For *field strength* work,
an anti-parallel pair to ground would clip the measurement at ±0.3 V — the very thing you are
trying to read. So **D1's anode sits on the signal node with its cathode to 3V3**, and **D2 is
reversed, with its cathode on the node and its anode to ground**. That keeps the full ±1.65 V
around the bias available. It also means there is **no series capacitor** on this front end: the
bias divider sets the DC point, which is exactly what the ADC wants.

```
D7 (PA8) ──[47–100 Ω]── coil B ── GND

A0 (PA0) ──┬── loop lead 1
           ├── D1 ── 3V3        (cathode up)
           ├── R1 10 kΩ ── 3V3
           ├── D2 ── GND        (reversed)
           ├── R2 10 kΩ ── GND
           └── C2 100 nF ── GND
           (loop lead 2 ── GND)
```

Optional: a **C1 of 0.1 µF across the loop** tunes it to 58 kHz for maximum sensitivity — but
leave it off when you sweep for the loop's own resonance, because a tuned loop flattens the very
curve you are measuring.

The bias is not optional. The loop produces a bipolar signal and the ADC only accepts 0–3.3 V, so
the divider puts A0 at 1.65 V and the signal swings around it. Two notes:

- The divider also **loads** the loop. 10 kΩ ∥ 10 kΩ = **5 kΩ**, and the optimum turn count scales
  with that resistance — the 10-turn answer in `loop_sweep.py` was computed for the 2 kΩ mic input.
  Into 5 kΩ the peak moves to roughly 16–20 turns. Re-run the predictor with your real divider.
- Keep the divider resistors at 10 kΩ. 28-cycle sampling at 21 MHz tolerates their impedance;
  3-cycle sampling would not.

## Console

```
f58000     set the transmit frequency (a bare number also works)
s          sweep 54–62 kHz, one CSV line per step: SWEEP,<set Hz>,<peak Hz>,<tenths of a dBFS>
on / off   enable or disable the transmit coil
?          help
```

Idle mode prints one line per second: the detected peak, the frequency you asked for, the level in
dBFS, and the **bias voltage** — which is the fastest way to see whether the input is centred
(expect ~1.65 V; near 0 V or 3.3 V means the bias network or the loop connection is wrong).

## Reading a sweep

Point the sweep at `lf-analyse.py`'s plotting or any spreadsheet: the third column is the received
level. A tuned loop peaks sharply where its resonance sits; an untuned one rises slowly with
frequency. The optimum turn count is the peak of that curve, and it should land near what
`loop_sweep.py` predicted for your input resistance.

## Flashing

```sh
pio run -t upload      # ST-LINK, no bootloader, no buttons to hold
pio device monitor
```

If the upload says it cannot find a device, the board is not enumerating at all — see below.

## If nothing appears on USB

The board should show up as `0483:374b STMicroelectronics ST-LINK/V2.1` and give you a
`/dev/ttyACM0`. If it does not:

1. **Suspect the cable first.** Charge-only mini-USB cables are extremely common and they carry
   power while providing no data lines at all.
2. **Check the board's power LEDs.** If nothing lights, it is the cable or the port, not the
   software.
3. **Try another USB port**, preferably one directly on the machine rather than a hub.
4. If `lsusb` shows a **CH340 (`1a86:7523`) or CP210x** instead, the board is a clone without a
   real ST-LINK — it will still work, but through a serial bootloader rather than SWD.
