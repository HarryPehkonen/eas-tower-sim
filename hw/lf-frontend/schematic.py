#!/usr/bin/env python3
"""
Draw the EAS LF front-end schematic (two stages) as PNG + SVG.

Stage 1  - "tonight": loop straight into the laptop's mic input, direct 192 kHz capture.
Stage 2  - the receiver: buffer + chopper mixer, LO from the headphone jack, ~1 kHz IF output.

Layout rule: the signal chain owns its own horizontal band; every annotation lives in a
reserved band below or above it, so no text can land on a symbol or a wire.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np
import pathlib

LW, INK, ACC, HOT, GREY, GREEN = 1.6, "#1a1a1a", "#0b5fa5", "#b3261e", "#41556b", "#1b6b2f"
XMAX = 112

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.6, 9.0), dpi=165)
for ax in (ax1, ax2):
    ax.set_xlim(0, XMAX); ax.set_ylim(0, 44); ax.axis("off")


def wire(ax, pts, color=INK, lw=LW, ls="-"):
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=lw, ls=ls,
            solid_capstyle="round", zorder=2)


def dot(ax, x, y, c=INK):
    ax.add_patch(Circle((x, y), 0.5, color=c, zorder=4))


def txt(ax, x, y, s, size=8.4, color=INK, ha="center", va="center", weight="normal"):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, weight=weight, zorder=5)


def coil(ax, x0, x1, y, n=4, r=3.4, color=INK):
    w = (x1 - x0) / n
    for i in range(n):
        cx = x0 + w * (i + 0.5)
        th = np.linspace(np.pi, 0, 40)
        ax.plot(cx + (w / 2) * np.cos(th), y + r * np.sin(th), color=color, lw=LW, zorder=3)


def cap(ax, x, ylo, yhi, color=INK):
    ym = (ylo + yhi) / 2
    wire(ax, [(x, ylo), (x, ym - 0.75)], color); wire(ax, [(x, ym + 0.75), (x, yhi)], color)
    for dy in (-0.75, 0.75):
        wire(ax, [(x - 2.0, ym + dy), (x + 2.0, ym + dy)], color, lw=LW + 1.0)


def diode(ax, x, y, s=1.7, up=True, color=INK):
    d = -1 if up else 1
    ax.fill([x - s, x + s, x], [y - d * s, y - d * s, y + d * s], color=color, zorder=3)
    wire(ax, [(x - s, y + d * s), (x + s, y + d * s)], color, lw=LW + 1.0)


def box(ax, x0, y0, w, h, fc="#eef4fb", ec=ACC):
    ax.add_patch(plt.Rectangle((x0, y0), w, h, fc=fc, ec=ec, lw=1.5, zorder=1))
    return (x0 + w / 2, y0 + h / 2)


def gnd(ax, x, y):
    wire(ax, [(x, y), (x, y - 1.8)])
    for i, w in enumerate((2.6, 1.7, 0.9)):
        wire(ax, [(x - w, y - 1.8 - i * 0.85), (x + w, y - 1.8 - i * 0.85)], lw=1.6)


# ════════════════════════════ STAGE 1 ════════════════════════════
ax1.set_title("STAGE 1 — tonight:  loop straight into the laptop mic input (direct 192 kHz capture)",
              fontsize=11.5, color=INK, weight="bold", pad=9)
Y, YB = 26.0, 20.0           # top and bottom signal leads

# loop
coil(ax1, 5, 19, Y, n=4, r=3.4)
wire(ax1, [(5, Y), (4, Y), (4, YB)]); wire(ax1, [(19, Y), (24, Y)])
txt(ax1, 12, 34.5, "AIR LOOP — 2–4 turns, ~30 cm", 9.0, INK, weight="bold")
txt(ax1, 12, 32.2, "few turns: low source impedance suits the mic input", 8.0, GREY)

# twisted pair
wire(ax1, [(24, Y), (40, Y)]); wire(ax1, [(4, YB), (40, YB)])
for x in np.arange(25.5, 40, 2.0):
    wire(ax1, [(x, Y), (x + 1.0, YB)], color="#8b9aa8", lw=1.0)
txt(ax1, 22, 15.6, "twisted pair — so the leads can’t act as a second loop",
    8.0, GREY, ha="left")

# clamp
dot(ax1, 40, Y); dot(ax1, 40, YB)
wire(ax1, [(40, YB), (47, YB), (47, 23.6)])
diode(ax1, 47, 25.6, up=True, s=1.6)          # cathode up
diode(ax1, 47, 22.0, up=False, s=1.6)         # cathode down
wire(ax1, [(47, 20.4), (47, YB)]); wire(ax1, [(47, 27.2), (47, Y), (55, Y)])
txt(ax1, 47, 30.6, "2 × 1N5819", 8.2, INK)
txt(ax1, 47, 13.2, "clamps/limits a strong field", 8.0, GREY)

# DC block
cap(ax1, 55, YB, Y)
txt(ax1, 60.5, 30.6, "0.1 µF", 8.2, INK)
txt(ax1, 60.5, 10.4, "blocks jack plug-in bias", 8.0, GREY)
wire(ax1, [(55, YB), (66, YB)]); wire(ax1, [(55, Y), (66, Y)])

# laptop
box(ax1, 66, 15.5, 42, 21.0)
txt(ax1, 87, 33.6, "LAPTOP  ·  3.5 mm TRRS", 9.4, ACC, weight="bold")
txt(ax1, 87, 29.8, "mic = sleeve · ground = ring 2", 8.0, GREY)
txt(ax1, 87, 26.6, "arecord  -D hw:0,0  -f S32_LE", 8.2, INK)
txt(ax1, 87, 24.2, "-r 192000  -c 2   →  spectrum", 8.2, INK)
txt(ax1, 87, 21.0, "turn Capture to ~20, boost to 0", 8.0, GREY)
txt(ax1, 87, 17.8, "every part already in the bins", 8.2, GREEN, weight="bold")

txt(ax1, 3, 7.4, "λ(58 kHz) = 5.2 km, so a 1 m lead is λ/5000: lead length, shielding and a PCB are "
                 "irrelevant here — deadbug is correct.", 8.2, GREY, ha="left")
txt(ax1, 3, 4.0, "No tuning capacitor in stage 1: the mic input’s ~2 kΩ load flattens a tuned loop "
                 "anyway. Tune in stage 2, where the buffer stops the loading.",
    8.2, GREY, ha="left")

# ════════════════════════════ STAGE 2 ════════════════════════════
ax2.set_title("STAGE 2 — the receiver:  buffer + chopper mixer, LO from the headphone jack "
              "(software-tuned ~1 kHz IF)",
              fontsize=11.5, color=INK, weight="bold", pad=9)
Y2, Y2B = 25.0, 19.0

coil(ax2, 4, 16, Y2, n=4, r=3.0)
wire(ax2, [(4, Y2), (3, Y2), (3, Y2B)]); wire(ax2, [(16, Y2), (20, Y2)])
cap(ax2, 20, Y2B, Y2)
wire(ax2, [(3, Y2B), (20, Y2B)])
txt(ax2, 11, 33.0, "loop + 100 nF", 8.8, INK, weight="bold")
txt(ax2, 11, 30.6, "measure L with the tester,", 7.8, GREY)
txt(ax2, 11, 28.6, "then C = 1/(4π²f²L)", 7.8, GREY)
wire(ax2, [(20, Y2), (25, Y2)]); wire(ax2, [(20, Y2B), (25, Y2B)])

cx, cy = box(ax2, 25, 15.5, 16, 15.0)
txt(ax2, cx, cy + 4.0, "BUFFER", 9.2, ACC, weight="bold")
txt(ax2, cx, cy + 1.2, "PN2907A", 8.0, INK)
txt(ax2, cx, cy - 1.4, "emitter", 7.8, GREY)
txt(ax2, cx, cy - 3.4, "follower", 7.8, GREY)

wire(ax2, [(41, 22.5), (46, 22.5)])
cx, cy = box(ax2, 46, 15.5, 18, 15.0)
txt(ax2, cx, cy + 3.6, "CHOPPER", 9.2, ACC, weight="bold")
txt(ax2, cx, cy + 0.8, "74HC4066", 8.0, INK)
txt(ax2, cx, cy - 1.6, "or PN2907A", 7.8, GREY)
txt(ax2, cx, cy - 4.0, "(runs from 5 V)", 7.6, GREY)

wire(ax2, [(64, 22.5), (71, 22.5)])
cap(ax2, 71, Y2B, Y2)
txt(ax2, 71, 30.4, "0.1 µF", 8.0, INK)
wire(ax2, [(71, Y2), (78, Y2)]); wire(ax2, [(71, Y2B), (78, Y2B), (78, 15.0)])
gnd(ax2, 78, 15.0)
box(ax2, 82, 16.5, 27, 12.5)
txt(ax2, 95.5, 25.4, "TRRS mic input", 8.8, ACC, weight="bold")
txt(ax2, 95.5, 22.6, "IF ≈ 1 kHz", 8.2, INK)
txt(ax2, 95.5, 19.8, "exact, same clock", 7.8, GREY)

# LO
box(ax2, 46, 33.0, 24, 8.4, fc="#fdf1ef", ec=HOT)
txt(ax2, 58, 39.6, "HEADPHONE JACK", 8.8, HOT, weight="bold")
txt(ax2, 58, 37.0, "laptop plays 59 000 Hz", 8.0, INK)
txt(ax2, 58, 34.8, "→ via 0.1 µF, 120 Ω to +5 V", 7.8, GREY)
ax2.annotate("", xy=(55, 33.0), xytext=(55, 30.5),
             arrowprops=dict(arrowstyle="-|>", color=HOT, lw=1.8, mutation_scale=14))
txt(ax2, 86, 38.4, "the LO is inaudible, and its frequency is exact —", 8.0, GREY, ha="left")
txt(ax2, 86, 36.0, "it shares a clock with the ADC, so the IF", 8.0, GREY, ha="left")
txt(ax2, 86, 33.6, "frequency carries no crystal error", 8.0, GREY, ha="left")

# power
wire(ax2, [(46, 11.0), (109, 11.0)], color=HOT, lw=1.8)
txt(ax2, 46, 13.4, "+5 V from a spare USB lead", 8.2, HOT, weight="bold", ha="left")
for x in (54, 78):
    wire(ax2, [(x, 11.0), (x, 14.4)], color=HOT, lw=1.2, ls=(0, (3, 2)))
wire(ax2, [(109, 11.0), (109, 16.5)])
txt(ax2, 106, 8.0, "USB GND", 7.8, GREY, ha="right")

txt(ax2, 3, 9.0, "The RC low-pass (100 Ω + 0.1 µF) removes the 59 kHz LO leak and the 117 kHz sum before the "
                 "card ever sees them.", 8.2, GREY, ha="left")
txt(ax2, 3, 6.2, "Stage 2 in one sentence: the loop is no longer loaded, the IF lands at ~1 kHz where any card "
                 "is accurate, and tuning is a text box — sweep the LO and this is a scalar LF network analyser.",
    8.2, GREY, ha="left")
txt(ax2, 3, 3.4, "To buy: a resistor assortment above 1 kΩ (the bins stop at 360 Ω), a 74HC4066 or one TRRS plug. "
                 "Everything else in both stages is already in the bins.", 8.2, GREEN, ha="left")

out = pathlib.Path(__file__).parent
fig.tight_layout(pad=1.1)
fig.savefig(out / "schematic.png", facecolor="white")
fig.savefig(out / "schematic.svg", facecolor="white")
print("wrote", out / "schematic.png")
