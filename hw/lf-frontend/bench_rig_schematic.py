#!/usr/bin/env python3
"""
The complete bench rig: transmit coil and receive loop, with every part and every pin.

    python bench_rig_schematic.py   →  bench_rig.svg / bench_rig.png

Receiver (coil A)                Transmitter (coil B)
  L1  the receive loop             L2  the drive coil
  D1, D2  rail clamps              R3  current-setting resistor
  R1, R2  bias divider             D7  the drive pin (PA8)
  C2  bypass at the pin
  C1  optional tuning capacitor
  A0  the ADC pin (PA0)

What this sheet corrects:
  * the clamps go to the RAILS (3V3 and GND), not anti-parallel to ground. An anti-parallel
    pair to ground would clip the very field strength you want to measure at ±0.3 V; clamping
    to the rails leaves the whole ±1.65 V around the bias available for signal.
  * no series capacitor between loop and A0 on this front end — the bias divider sets the DC
    point, which is exactly what the ADC needs.
  * C1 is optional and sits in parallel with the loop (the loop's far end is already grounded,
    so "across the loop" and "node to ground" are the same connection). Leave it off when you
    sweep for the loop's own resonance, or it flattens the curve you are measuring.
"""
import schemdraw
import schemdraw.elements as el

with schemdraw.Drawing(show=False) as d:
    d.config(unit=2.6, fontsize=12, lw=2)

    # ══════════════════ transmitter row (above) ══════════════════
    tx = d.add(el.Line().right().length(1.4)
               .label('D7  (PA8)\n58 kHz square', loc='top', ofst=0.7))
    d.add(el.Resistor().right().label('R3\n47–100 Ω', loc='top', ofst=0.5))
    d.add(el.Inductor2().right()
          .label('L2  coil B\n20–40 turns\n36 mm former, non-metal', loc='top', ofst=0.9))
    d.add(el.Line().right().length(1.0))
    d.add(el.Line().down().length(3.6))
    d.add(el.Ground())
    tx_left = tx.start

    # ══════════════════ receiver row (below) ══════════════════
    loop = d.add(el.Inductor2().at((tx_left[0], tx_left[1] - 7.2)).right()
                 .label('L1  coil A\n8–20 turns, ~30 cm square\nAIR core',
                        loc='top', ofst=0.9))
    left, hot = loop.start, loop.end

    d.add(el.Line().at(left).down().length(5.4))
    d.add(el.Ground())

    taps = []
    d.add(el.Line().at(hot).right().length(1.5)); taps.append(d.add(el.Dot()))
    for _ in range(5):
        d.add(el.Line().right().length(1.5)); taps.append(d.add(el.Dot()))
    d.add(el.Line().right().length(1.4)
          .label('A0  (PA0)\nthe bias midpoint', loc='right', ofst=0.3))

    # ── clamps to the rails ──────────────────────────────────────────────────────
    d1 = d.add(el.Diode().up().at(taps[0].center).length(2.5)
               .label('D1  1N5819', loc='left', ofst=0.4))
    d.add(el.Vdd().at(d1.end).label('3V3', loc='right', ofst=0.2))

    # ── the bias divider ────────────────────────────────────────────────────────
    r1 = d.add(el.Resistor().up().at(taps[1].center).length(2.5)
               .label('R1  10 kΩ', loc='right', ofst=0.4))
    d.add(el.Vdd().at(r1.end).label('3V3', loc='right', ofst=0.2))

    d2 = d.add(el.Diode().down().flip().at(taps[2].center).length(2.5)
               .label('D2  1N5819\n(reversed)', loc='left', ofst=0.4))
    d.add(el.Ground())

    d.add(el.Resistor().down().at(taps[3].center).length(2.5)
          .label('R2  10 kΩ', loc='right', ofst=0.4))
    d.add(el.Ground())

    # ── the pin's bypass, then the optional tuning capacitor ────────────────────
    d.add(el.Capacitor2().down().at(taps[4].center).length(2.5)
          .label('C2  100 nF', loc='right', ofst=0.4))
    d.add(el.Ground())

    d.add(el.Capacitor2().down().at(taps[5].center).length(2.5)
          .label('C1  0.1 µF\noptional: tunes\nthe loop', loc='right', ofst=0.4))
    d.add(el.Ground())

    d.save('bench_rig.svg')
    d.save('bench_rig.png', dpi=180)
print('wrote bench_rig.svg and bench_rig.png')
