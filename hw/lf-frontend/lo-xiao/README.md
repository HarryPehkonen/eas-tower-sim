# lo-xiao — the LF source, LO and 5 V supply in one board

A XIAO ESP32C3 with a coil on **D1 (GPIO3)** and a series resistor does three jobs for the
sound-card receiver, all from one USB-C cable:

| Job | How |
|---|---|
| **Signal source** — test stage 1 on the bench | PWM square into a small coil = a known magnetic field at 58 kHz |
| **Local oscillator** — stage 2's chopper | same output, set to 59 kHz (or whatever you tune to) |
| **+5 V supply** — the analogue front end | the **5V pad is USB VBUS**, so it feeds the buffer and chopper from the same cable |

## Why this closes the gap you spotted

Stage 1 receives; nothing in it *generates*. Without a source it can only be tested at a live
pedestal — and the test I suggested earlier, playing 58 kHz out the laptop's headphone jack,
**cannot work on your machine**: its DAC is limited to 48 kHz, so a 59 kHz tone never comes out.
The XIAO replaces that dead end and adds a source you can set numerically.

## Wiring

- **Coil**: 20–40 turns on a 30–40 mm former, air core.
- **Series resistor**: 47–100 Ω in line with the coil. The pin sources ~20 mA; at 59 kHz a
  300 µH coil is already ~110 Ω, so the resistor is mostly there to bound the current.
- **5V** and **GND** pads from the XIAO feed the analogue board.
- Put the coil **10–30 cm** from the receiving loop. The field falls as roughly 1/d³, so 10 cm
  is about a hundred times stronger than 30 cm — start at 30 cm and move in.

## Console (115200)

```
f59000      set frequency in Hz (a bare number works too)
s           sweep ±2 kHz, one frequency per line, one pass per 40 s
on / off    enable or disable the output
?           help
```

The sweep prints `sweep <Hz>` on every step so a recorded file can be matched against it — that
is how you plot the receiving loop's resonance and Q: sweep the source, record with
`lf-record.sh`, and plot level against the frequency lines in the log.

## Flashing

```sh
pio run                      # build
pio run -t upload            # flash, board on USB
pio device monitor           # talk to it
```

Pinned to `espressif32@8.0.0`, the same platform the SSR bring-up uses. If the upload fails
complaining about `/dev/ttyS0`, that is the phantom-port trap: pass
`--upload-port /dev/ttyACM0`.

## What it lets you predict

The simulator in `sim/` computes the field from a coil of given turns, area and current. Feed it
your coil's numbers, predict the level stage 1 should see at 30 cm, then measure it. That
prediction-versus-measurement pair is the first honest calibration this rig can have.
