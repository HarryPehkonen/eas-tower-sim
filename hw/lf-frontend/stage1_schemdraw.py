#!/usr/bin/env python3
"""
Stage 1 of the LF front end, drawn with Schemdraw instead of hand-authored SVG.

Same circuit as stage1.svg, but every part is a library symbol with a real anchor, the taps are
junction dots rather than implied connections, and SVG + PNG come out of one script.

    python stage1_schemdraw.py      →  stage1_schemdraw.svg / .png

What Schemdraw gives: 247 element classes, junction dots, labels anchored to the part they
describe, orthogonal wires, and a real render path.
What it does not give: wire hop-overs at crossings — grep the package, there is no such feature.
That is acceptable because crossing wires without a junction dot are not connected, and the dot
convention carries the meaning. KiCad draws hop-overs natively if you prefer them
(Schematic Setup → Formatting → Hop-over size).
"""
import schemdraw
import schemdraw.elements as el

with schemdraw.Drawing(show=False) as d:
    d.config(unit=2.4, fontsize=12, lw=2)

    # ── the loop, then the signal run rightwards with three taps ───────────────────
    loop = d.add(el.Inductor2().right()
                 .label('L1\nair loop, 2–4 turns\n30 cm square, air core',
                        loc='top', ofst=0.7))
    left, hot = loop.start, loop.end

    d.add(el.Line().at(left).down().length(2.4))
    d.add(el.Ground())

    d.add(el.Line().at(hot).right().length(1.6))
    tapC = d.add(el.Dot())
    d.add(el.Line().right().length(1.6))
    tap1 = d.add(el.Dot())
    d.add(el.Line().right().length(1.6))
    tap2 = d.add(el.Dot())
    d.add(el.Line().right().length(1.6))
    d.add(el.Capacitor2().right().label('C2  0.1 µF\nblocks the jack’s bias', loc='top', ofst=0.5))
    plug = d.add(el.Header(2).right()
                 .label('J1  3.5 mm TRRS\nMIC = sleeve · GND = ring 2', loc='top', ofst=0.9))

    # ── the three vertical branches ───────────────────────────────────────────────
    d.add(el.Capacitor2().down().at(tapC.center).length(2.4)
          .label('C1  0.1 µF\ntunes the loop', loc='bottom', ofst=0.5))
    d.add(el.Ground())

    d.add(el.Diode().down().at(tap1.center).length(2.4).label('D1', loc='bottom'))
    d.add(el.Ground())

    d.add(el.Diode().down().flip().at(tap2.center).length(2.4)
          .label('D2  1N5819\nanti-parallel pair', loc='bottom'))
    d.add(el.Ground())

    # ── the plug's ground ─────────────────────────────────────────────────────────
    d.add(el.Line().at(plug.pin2).down().length(1.2))
    d.add(el.Ground())

    d.add(el.Label().label('C1 tunes L1 to 58 kHz.\nD1/D2 clamp a strong field.',
                           loc=(0, -3.4)))

d.save('stage1_schemdraw.svg')
d.save('stage1_schemdraw.png', dpi=180)
print('wrote stage1_schemdraw.svg and .png')
