#!/usr/bin/env python3
"""
Emit proper SVG schematics for the EAS LF front end: stage1.svg and stage2.svg.

Hand-authored SVG (not a matplotlib plot) so the files stay vector: zoomable in a browser
or Inkscape, editable, and readable on a phone. Every symbol is drawn from primitives with
a reference designator and value beside it, because the point is that you can build from
the sheet.

Values are deliberately not critical — anything within a factor of two works, and the
capacitors only set corner frequencies, so the junk box decides. All resistors 1/4 W.
Crossings without a dot are not connections.
"""
import pathlib

W, H = 1240, 700
INK, ACC, HOT, GREY, GREEN = "#1a1a1a", "#0b5fa5", "#b3261e", "#5a6b7a", "#1b6b2f"
FONT = "DejaVu Sans, Verdana, Helvetica, Arial, sans-serif"
MONO = "DejaVu Sans Mono, Consolas, monospace"


class Sheet:
    def __init__(self, title, subtitle):
        self.p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
                  f'width="{W}" height="{H}" font-family="{FONT}">',
                  f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
                  f'<text x="34" y="46" font-size="25" font-weight="bold" fill="{INK}">{title}</text>',
                  f'<text x="34" y="72" font-size="14.5" fill="{GREY}">{subtitle}</text>',
                  f'<line x1="34" y1="86" x2="{W-34}" y2="86" stroke="#d6dde4" stroke-width="1.5"/>']

    # ── primitives ───────────────────────────────────────────────────────────────
    def wire(self, pts, color=INK, w=2.0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s = " ".join(f"{x},{y}" for x, y in pts)
        self.p.append(f'<polyline points="{s}" fill="none" stroke="{color}" stroke-width="{w}" '
                      f'stroke-linecap="round" stroke-linejoin="round"{d}/>')

    def txt(self, x, y, s, size=13, color=INK, anchor="middle", weight="normal", mono=False):
        fam = f' font-family="{MONO}"' if mono else ""
        self.p.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
                      f'font-weight="{weight}"{fam}>{s}</text>')

    def dot(self, x, y, r=4.0, color=INK):
        self.p.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')

    def notes(self, x, y, lines, size=12.8, color=GREY, leading=20):
        for i, ln in enumerate(lines):
            self.txt(x, y + i * leading, ln, size, color, anchor="start")

    def panel(self, x, y, w, h, title):
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="#f7fafc" '
                      f'stroke="#cfdae4" stroke-width="1.4"/>')
        self.txt(x + 14, y + 25, title, 13.5, ACC, anchor="start", weight="bold")

    # ── symbols ──────────────────────────────────────────────────────────────────
    def res_h(self, x, y, ref, val, L=72):
        z, pts = 7, [(x, y)]
        seg = (L - z * 2) / 6
        for i in range(6):
            pts.append((x + z + seg * (i + 0.5), y + (-11 if i % 2 == 0 else 11)))
        pts.append((x + L, y))
        self.wire(pts)
        self.txt(x + L / 2, y - 26, ref, 13, ACC, weight="bold")
        self.txt(x + L / 2, y - 10, val, 13, INK)
        return x + L

    def res_v(self, x, y, ref, val, L=72, side="left"):
        z, pts = 7, [(x, y)]
        seg = (L - z * 2) / 6
        for i in range(6):
            pts.append((x + (-11 if i % 2 == 0 else 11), y + z + seg * (i + 0.5)))
        pts.append((x, y + L))
        self.wire(pts)
        tx, an = (x - 20, "end") if side == "left" else (x + 22, "start")
        self.txt(tx, y + L / 2 - 6, ref, 13, ACC, anchor=an, weight="bold")
        self.txt(tx, y + L / 2 + 11, val, 13, INK, anchor=an)
        return y + L

    def cap_h(self, x, y, ref, val, gap=18):
        self.wire([(x, y), (x + (gap - 6) / 2, y)])
        self.wire([(x + (gap + 6) / 2, y), (x + gap, y)])
        for dx in ((gap - 6) / 2, (gap + 6) / 2):
            self.wire([(x + dx, y - 21), (x + dx, y + 21)], w=3.4)
        self.txt(x + gap / 2, y - 32, ref, 13, ACC, weight="bold")
        self.txt(x + gap / 2, y - 16, val, 13, INK)
        return x + gap

    def cap_v(self, x, y, ref, val, gap=18, side="right"):
        self.wire([(x, y), (x, y + (gap - 6) / 2)])
        self.wire([(x, y + (gap + 6) / 2), (x, y + gap)])
        for dy in ((gap - 6) / 2, (gap + 6) / 2):
            self.wire([(x - 21, y + dy), (x + 21, y + dy)], w=3.4)
        tx, an = (x + 30, "start") if side == "right" else (x - 30, "end")
        self.txt(tx, y + gap / 2 - 5, ref, 13, ACC, anchor=an, weight="bold")
        self.txt(tx, y + gap / 2 + 12, val, 13, INK, anchor=an)
        return y + gap

    def diode_v(self, x, y, L=46, up=True, color=INK):
        s = 15
        if up:
            self.wire([(x, y), (x, y + (L - 2 * s) / 2)], color)
            self.p.append(f'<polygon points="{x-s},{y+L/2+s} {x+s},{y+L/2+s} {x},{y+L/2-s}" fill="{color}"/>')
            self.wire([(x - s, y + L / 2 - s), (x + s, y + L / 2 - s)], color, 3.4)
            self.wire([(x, y + L / 2 - s), (x, y + L)], color)
        else:
            self.wire([(x, y), (x, y + (L - 2 * s) / 2 + s * 0)], color)
            self.p.append(f'<polygon points="{x-s},{y+L/2-s} {x+s},{y+L/2-s} {x},{y+L/2+s}" fill="{color}"/>')
            self.wire([(x - s, y + L / 2 + s), (x + s, y + L / 2 + s)], color, 3.4)
            self.wire([(x, y + L / 2 + s), (x, y + L)], color)
        return y + L

    def pnp(self, cx, cy, r=27):
        self.p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="{INK}" stroke-width="2.2"/>')
        self.wire([(cx - 9, cy - 18), (cx - 9, cy + 18)], w=4.4)
        self.wire([(cx - 44, cy), (cx - 9, cy)])                                   # base lead
        self.wire([(cx - 9, cy - 11), (cx + 16, cy - 27), (cx + 16, cy - 50)])      # emitter
        self.wire([(cx - 9, cy + 11), (cx + 16, cy + 27), (cx + 16, cy + 50)])      # collector
        self.p.append(f'<polygon points="{cx+2},{cy-14} {cx-12},{cy-23} {cx-8},{cy-8}" fill="{INK}"/>')
        return (cx - 44, cy), (cx + 16, cy - 50), (cx + 16, cy + 50)

    def coil_h(self, x, y, ref, turns=4, r=17):
        for i in range(turns):
            x0 = x + i * 2 * r
            self.p.append(f'<path d="M {x0} {y} A {r} {r} 0 0 1 {x0+2*r} {y}" fill="none" '
                          f'stroke="{INK}" stroke-width="2.4"/>')
        self.txt(x + turns * r, y - 38, ref, 13, ACC, weight="bold")
        return x + turns * 2 * r

    def jack(self, x, y, w, h, title, sub):
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#eef4fb" '
                      f'stroke="{ACC}" stroke-width="1.9"/>')
        self.txt(x + w / 2, y + 30, title, 15, ACC, weight="bold")
        for i, s in enumerate(sub):
            self.txt(x + w / 2, y + 55 + i * 20, s, 12.5, GREY)

    def gnd(self, x, y, label=False):
        self.wire([(x, y), (x, y + 14)])
        for i, w in enumerate((20, 13, 6)):
            self.wire([(x - w, y + 14 + i * 7), (x + w, y + 14 + i * 7)], w=2.6)
        if label:
            self.txt(x + 30, y + 26, "GND", 12.5, GREY, anchor="start")

    def rail_vcc(self, x, y, label="+5 V"):
        self.wire([(x, y), (x, y - 22)])
        self.p.append(f'<polygon points="{x-10},{y-22} {x+10},{y-22} {x},{y-38}" fill="{HOT}"/>')
        self.txt(x, y - 48, label, 13, HOT, weight="bold")

    def save(self, path):
        self.p.append("</svg>")
        pathlib.Path(path).write_text("\n".join(self.p))
        print("wrote", path)


# ═══════════════════════════ STAGE 1 ═══════════════════════════
s1 = Sheet("Stage 1 — 58 kHz EAS receiver: loop straight into the laptop",
           "Build this tonight: four parts, no power supply, deadbug. Capture at 192 kHz and read the "
           "56–62 kHz window.")
YC, GY = 330, 520

s1.coil_h(90, YC, "L1", turns=4)
s1.txt(158, YC - 62, "air loop, 2–4 turns, ~30 cm square", 13.5, INK, weight="bold")
s1.txt(158, YC - 44, "no ferrite — it saturates in a tower’s field", 12.8, HOT)
s1.wire([(90, YC), (70, YC), (70, GY)])
s1.gnd(70, GY)
s1.wire([(226, YC), (330, YC)])
s1.txt(275, YC - 26, "twist these two leads together", 12.5, GREY)

# anti-parallel clamps to ground
s1.dot(300, YC)
s1.wire([(300, YC), (300, YC + 22)])
s1.diode_v(300, YC + 22, L=44, up=True)
s1.diode_v(300, YC + 66, L=44, up=False)
s1.wire([(300, YC + 110), (300, GY)])
s1.gnd(300, GY)
s1.txt(325, YC + 60, "D1, D2 — 1N5819 ×2", 13, ACC, anchor="start", weight="bold")
s1.txt(325, YC + 78, "clamp a strong field", 12.5, GREY, anchor="start")

# series DC block
s1.wire([(300, YC), (420, YC)])
s1.cap_h(420, YC, "C1", "0.1 µF")
s1.wire([(438, YC), (520, YC)])
s1.txt(479, YC + 40, "blocks the jack’s plug-in bias", 12.5, GREY)

s1.jack(520, YC - 96, 230, 172, "J1 — 3.5 mm TRRS",
        ["MIC = sleeve", "GND = ring 2", "into the laptop’s combo", "headset jack"])

s1.panel(800, 150, 400, 286, "How to run it")
s1.notes(816, 184, [
    "amixer -c0 sset Capture 20",
    "amixer -c0 sset 'Internal Mic Boost' 0",
    "",
    "./lf-record.sh tower.wav 10",
    "python3 lf-analyse.py tower.wav --png tower.png",
    "",
    "Energy in 56–62 kHz = a live tower.",
    "Pulses show as vertical stripes in the waterfall.",
], size=12.5)

s1.notes(60, 610, [
    "λ at 58 kHz is 5.2 km, so a 1 m lead is λ/5000: lead length, shielding and a PCB are irrelevant at this "
    "frequency. Deadbug is correct.",
    "No tuning capacitor here on purpose — the mic input’s ~2 kΩ load flattens a tuned loop anyway, so stage 1 keeps "
    "few turns and drives it directly.",
], size=12.8)
s1.save(pathlib.Path(__file__).parent / "stage1.svg")


# ═══════════════════════════ STAGE 2 ═══════════════════════════
s2 = Sheet("Stage 2 — the receiver: high-Z buffer, chopper, ~1 kHz IF",
           "Same front end, then a buffer that stops the loop being loaded, a chopper switched by a 59 kHz tone "
           "from the headphone jack, and a low-pass. Tuning is the LO frequency.")
Y, RAIL, GND = 420, 130, 620

# +5 V rail and ground rail
s2.wire([(330, RAIL), (1180, RAIL)], color=HOT, w=2.2)
s2.rail_vcc(340, RAIL, "+5 V from a spare USB lead")
s2.wire([(90, GND), (1180, GND)], color=INK, w=2.2)
s2.gnd(1140, GND, label=True)

# loop + tuning cap + clamps
s2.coil_h(90, Y, "L1", turns=4)
s2.txt(158, Y - 64, "loop, 10–20 turns, air core", 13, INK, weight="bold")
s2.txt(158, Y - 46, "C1 tunes it to 58 kHz", 12.5, GREY)
s2.wire([(90, Y), (70, Y), (70, GND)])
s2.wire([(226, Y), (250, Y)])
s2.dot(240, Y)
s2.cap_v(240, Y + 40, "C1", "0.1 µF", side="left")
s2.wire([(240, Y), (240, Y + 40)]); s2.wire([(240, Y + 58), (240, GND)])
s2.dot(300, Y)
s2.wire([(300, Y), (300, Y + 30)])
s2.diode_v(300, Y + 30, L=46, up=True)
s2.diode_v(300, Y + 76, L=46, up=False)
s2.wire([(300, Y + 122), (300, GND)])
s2.txt(325, Y + 60, "D1, D2  1N5819", 13, ACC, anchor="start", weight="bold")

# bias divider + buffer
s2.wire([(300, Y), (400, Y)])
s2.dot(370, Y)
s2.res_v(370, RAIL + 8, "R2", "100 kΩ", L=76, side="left")
s2.wire([(370, RAIL), (370, RAIL + 8)]); s2.wire([(370, RAIL + 84), (370, Y)])
s2.res_v(410, Y + 8, "R1", "100 kΩ", L=76, side="right")
s2.wire([(410, Y), (410, Y + 8)]); s2.wire([(410, Y + 84), (410, GND)])
s2.dot(470, Y)
s2.wire([(400, Y), (516, Y)])

b, e, c = s2.pnp(560, Y)
s2.txt(560, Y + 52, "Q1  PN2907A", 13, ACC, weight="bold")
s2.wire([e, (e[0], RAIL + 100)])
s2.res_v(e[0] + 0, RAIL + 100, "Re", "4.7 kΩ", L=76, side="right")
s2.wire([(e[0], RAIL + 176), (e[0], RAIL)])
# collector → node O, with Rc to ground, then the signal continues
s2.wire([c, (c[0], c[1] + 34)])
s2.dot(c[0], c[1] + 34)
s2.res_v(c[0], c[1] + 44, "Rc", "10 kΩ", L=76, side="right")
s2.wire([(c[0], c[1] + 120), (c[0], GND)])
s2.wire([(c[0], c[1] + 34), (c[0] + 46, c[1] + 34), (c[0] + 46, Y)])

# coupling into the chopper node
s2.cap_h(c[0] + 46, Y, "C2", "0.1 µF")
"""The chopper's collector node is at x = 776 (Q2 sits at cx = 760, its collector lead
   ends at cx + 16)."""
s2.wire([(c[0] + 64, Y), (776, Y)])
s2.dot(776, Y)

# chopper Q2
_, e2, c2 = s2.pnp(760, Y - 110)
s2.txt(760, Y - 58, "Q2  PN2907A", 13, ACC, weight="bold")
s2.wire([e2, (e2[0], RAIL)])
s2.wire([c2, (c2[0], Y)])                      # collector lands on the signal node
s2.res_v(776, Y + 120, "R4", "10 kΩ", L=76, side="right")
s2.wire([(776, Y), (776, Y + 120)]); s2.wire([(776, Y + 196), (776, GND)])
# base drive: R5 pull-up to +5 V, C3 from the headphone jack
s2.dot(716, Y - 110)                                   # Q2's base node
s2.res_v(716, RAIL + 20, "R5", "4.7 kΩ", L=76, side="left")
s2.wire([(716, RAIL), (716, RAIL + 20)]); s2.wire([(716, RAIL + 96), (716, Y - 110)])
s2.cap_h(654, Y - 110, "C3", "0.1 µF")
s2.wire([(672, Y - 110), (716, Y - 110)])
s2.wire([(608, Y - 110), (654, Y - 110)])
s2.jack(438, Y - 168, 170, 118, "J2 — headphone", ["play 59 000 Hz", "inaudible, exact"])
s2.wire([(608, Y - 110), (608, Y - 50)])

# LPF + output
s2.wire([(776, Y), (830, Y)])
s2.cap_h(830, Y, "C5", "0.1 µF")
s2.wire([(848, Y), (880, Y)])
s2.res_h(880, Y, "R6", "1 kΩ", L=76)
s2.dot(984, Y)
s2.cap_v(984, Y + 30, "C4", "47 nF", side="right")
s2.wire([(984, Y), (984, Y + 30)]); s2.wire([(984, Y + 48), (984, GND)])
s2.wire([(984, Y), (1030, Y)])
s2.jack(1030, Y - 96, 180, 172, "J3 — TRRS",
        ["MIC = sleeve", "GND = ring 2", "the 1 kHz IF", "arrives here"])

s2.notes(500, 300, [
    "R1, R2 100 kΩ (bias)   Re 4.7 kΩ   Rc 10 kΩ   R4 10 kΩ   R5 4.7 kΩ   R6 1 kΩ",
    "C1 0.1 µF (tuning for L ≈ 75 µH)   C2, C3, C5 0.1 µF   C4 47 nF",
    "Q1, Q2 PN2907A   ·   any value within a factor of two works, junk box decides",
], size=12.3)

s2.notes(60, 660, [
    "C5/R6/C4 kill the 59 kHz LO leak and the 117 kHz sum before the card sees them. Full duplex: the laptop plays "
    "the LO and records at the same time, and because both share one clock the 1 kHz IF carries no crystal error.",
    "Sweep the LO frequency and read the peak — that is a scalar network analyser for the low band, and how you "
    "measure this loop’s resonance and Q without a VNA. Q2 can be a 74HC4066 instead.",
], size=12.4)
s2.save(pathlib.Path(__file__).parent / "stage2.svg")
