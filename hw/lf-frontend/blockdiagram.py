#!/usr/bin/env python3
"""
Block diagram of the LF rig: what generates, what receives, and what is connected to what.

This is the explanation figure, not the build sheet. The build sheets are stage1.svg and
stage2.svg; this one answers "which coil is which and what drives it".
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import pathlib

INK, ACC, HOT, GREY, GREEN, MAG = "#1a1a1a", "#0b5fa5", "#b3261e", "#5a6b7a", "#1b6b2f", "#7a4bbb"
fig, ax = plt.subplots(figsize=(13.2, 8.2), dpi=165)
ax.set_xlim(0, 132); ax.set_ylim(0, 82); ax.axis("off")


def box(x, y, w, h, title, sub=None, ec=ACC, fc="#eef4fb", ts=11.5, ss=9.4):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.2",
                                fc=fc, ec=ec, lw=1.8, zorder=2))
    ax.text(x + w / 2, y + h * (0.62 if sub else 0.5), title, fontsize=ts, color=ec,
            ha="center", va="center", weight="bold", zorder=3)
    if sub:
        for i, line in enumerate(sub.split("\n")):
            ax.text(x + w / 2, y + h * 0.42 - i * 3.1, line, fontsize=ss, color=GREY,
                    ha="center", va="center", zorder=3)


def arrow(x1, y1, x2, y2, color=INK, style="-|>", lw=2.0, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, color=color, lw=lw,
                                 mutation_scale=16, linestyle=ls, zorder=1))


def note(x, y, s, size=10.2, color=GREY, ha="center", weight="normal"):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va="center", weight=weight, zorder=3)


# ─────────────── bench mode: the XIAO generates, stage 1 receives ───────────────
ax.text(3, 77.5, "1 · ON THE BENCH — calibrate and test stage 1 with no pedestal and no laptop DAC",
        fontsize=12.5, color=INK, weight="bold", ha="left", va="center")

box(3, 58, 26, 13, "XIAO ESP32C3", "D1 PWM\n58 kHz square", ec=HOT, fc="#fdf1ef")
box(36, 58, 22, 13, "R 47–100 Ω", "in series", ec=INK, fc="#f4f6f8")
box(65, 58, 27, 13, "COIL B — transmitter", "20–40 turns, small\nplastic or cardboard former", ec=MAG, fc="#f6f2fc")

arrow(29, 64.5, 36, 64.5)
arrow(58, 64.5, 65, 64.5)
for i, dy in enumerate((0, 2.6, 5.2)):
    ax.plot([92.5, 99], [64.5 + dy - 2.6, 64.5 + dy - 2.6], color=MAG, lw=1.6, alpha=0.75)
note(98.5, 70.6, "magnetic field, 58 kHz", 10.4, MAG, weight="bold")
note(98.5, 55.6, "put it 10–30 cm from coil A\n(field falls as ~1/d³)", 9.4, GREY)

box(65, 38, 27, 13, "COIL A — receiver", "2–4 turns, ~30 cm square\nair core only", ec=ACC, fc="#eef4fb")
arrow(96, 58, 88, 51)
box(36, 38, 22, 13, "STAGE 1", "D1/D2 clamps\nC1 0.1 µF", ec=ACC, fc="#eef4fb")
arrow(65, 44.5, 58, 44.5)
box(3, 38, 26, 13, "LAPTOP mic input", "192 kHz capture\nlf-record.sh", ec=GREEN, fc="#eef8f1")
arrow(36, 44.5, 29, 44.5)
box(3, 19, 26, 11, "lf-analyse.py", "spectrum, waterfall\nCSV log", ec=GREEN, fc="#eef8f1")
arrow(16, 38, 16, 30.5)

note(63, 30.5, "at a real site, coil A works the same way — the pedestal's own field is\n"
               "the transmitter, and the XIAO is not needed at all", 10.2, GREY)

# ─────────────── stage 2: the second job of the same pin ───────────────
ax.text(3, 22.5, "2 · STAGE 2 — only for weak fields: the same XIAO pin now switches the chopper",
        fontsize=12.5, color=INK, weight="bold", ha="left", va="center")

box(65, 4, 27, 12, "XIAO · D1 again", "59 kHz, in software", ec=HOT, fc="#fdf1ef")
note(96.5, 16.2, "not a coil this time —", 9.6, GREY, ha="left")
note(96.5, 13.6, "a wire into the chopper", 9.6, GREY, ha="left")
note(96.5, 11.0, "the 5V pad feeds the", 9.6, GREY, ha="left")
note(96.5, 8.4, "front end too", 9.6, GREY, ha="left")

box(36, 4, 22, 12, "CHOPPER", "+ buffer, LPF", ec=ACC, fc="#eef4fb")
arrow(65, 10, 58, 10, color=HOT)
box(3, 4, 26, 12, "same laptop input", "IF lands at ~1 kHz", ec=GREEN, fc="#eef8f1")
arrow(36, 10, 29, 10)

note(16, 26.5, "", 10)
fig.tight_layout(pad=0.8)
out = pathlib.Path(__file__).parent
fig.savefig(out / "block.png", facecolor="white")
print("wrote", out / "block.png")
