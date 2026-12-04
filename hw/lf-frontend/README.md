# LF front end — using the laptop sound card as an EAS field receiver

A loop, a handful of parts from the bins, and the laptop's audio input give you a working
receiver for the **58 kHz AM** band — the band no affordable spectrum analyser can reach
(the tinySA's floor is 100 kHz). It measures presence, strength, and pulse timing of a
pedestal's field, and it logs, which is what "the towers were going crazy on Tuesday"
actually needs.

![schematic](schematic.png)

**Packaged for the field (decisions only, nothing built): [FIELD-BOX.md](FIELD-BOX.md)** — which coil
goes in the case and which goes on the cord, the twisted-pair run, the 1602/buzzer/LED decisions and
the pin map.

Two zoomable sheets, drawn as real schematics with designators and values:
**[stage1.svg](stage1.svg)** — the four-part build for tonight · **[stage2.svg](stage2.svg)** — the
receiver. Regenerate them with `python schematic_svg.py`; the PNG above is the block overview
(`schematic.py`). SVG so you can zoom into a value on a phone or open it in Inkscape.

## Why a sound card can do this at all

The audio input is an analogue-to-digital converter. Two facts make it a radio down here:

- **The wavelength is enormous.** λ(58 kHz) = 5.2 km. A one-metre lead is λ/5000, so
  transmission-line effects, shielding and PCB layout simply do not exist at this frequency.
  Twisted pair is plenty.
- **Sample rate is bandwidth.** The hardware in the laptop captures at **192 kHz**, which
  means a 96 kHz-wide window — comfortably containing both the 58 kHz band and the mains hum
  that would otherwise be a problem. At the default 48 kHz it could only see to 24 kHz and
  the band would be invisible.

What it cannot do: **phase**. The mic input is mono. The polarity test (the 180° flip between
two loops) stays a job for a scope in X-Y mode.

## Stage 1 — the version to build tonight

| Part | Where it comes from |
|---|---|
| Loop: 2–4 turns of insulated wire, ~30 cm square | the junk bin |
| 2 × 1N5819 clamp diodes | DK-10, 4 on hand |
| 1 × 0.1 µF ceramic (K104K15X7RF5UH5) | on hand ×4 |
| 3.5 mm TRRS plug | look in the bin; otherwise buy |

Wire it as in the top panel: loop → clamps → 0.1 µF → into the plug's **mic** contact (the
sleeve on a CTIA plug), ground to the second ring. Point-to-point, in the air, is correct here.

**Why few turns and no tuning capacitor:** the mic input presents roughly 2 kΩ, which flattens
a tuned loop anyway. Few turns keeps the loop's own source impedance low, so it drives that
load without loss. This is the insensitive version — on purpose. Stand at a pedestal and the
field is tens of amperes per metre; a single turn in that field develops most of a volt.

Capture it:

```bash
./lf-record.sh tower.wav 10
python3 lf-analyse.py tower.wav --png tower.png
```

Then look for energy in the 56–62 kHz window, and for vertical stripes in the waterfall —
that is a transmitting tower pulsing.

## Stage 2 — the receiver

Adds three things, all of which matter only when the field is weak (mid-aisle, or a tower
that is under-performing):

1. **A buffer.** Q1, a PN2907A with emitter degeneration: base to the loop, emitter through
   Re to +5 V, collector through Rc to ground. Input impedance is roughly β·Re ≈ 470 kΩ in
   parallel with the bias divider, so a tuned loop keeps its resonance instead of being loaded
   flat. **Values:** R1, R2 = 100 kΩ, Re = 4.7 kΩ, Rc = 10 kΩ. Any value within a factor of
   two works — the *recorded* inventory stops at 360 Ω, so dig through the loose 1/4 W pile
   first; only if there is nothing above 1 kΩ is a resistor assortment worth buying.
2. **A chopper mixer.** A 74HC4066 (clean) or a PN2907A (already in the bin), switched by a
   square wave from the **headphone jack**. Loop × LO puts the difference at ~1 kHz, where
   every sound card is accurate, and it moves the measurement away from the anti-alias
   filter's ragged region near 96 kHz.
3. **An RC low-pass** (100 Ω + 0.1 µF) to remove the 59 kHz LO leak and the 117 kHz sum
   before the card sees them.

**Full parts list** (all 1/4 W; any resistor within a factor of two, any capacitor within ±50%):
R1, R2 = 100 kΩ · Re = 4.7 kΩ · Rc = 10 kΩ · R4 = 10 kΩ · R5 = 4.7 kΩ · R6 = 1 kΩ ·
C1 = 0.1 µF (tunes L ≈ 75 µH) · C2, C3, C5 = 0.1 µF · C4 = 47 nF · Q1, Q2 = PN2907A ·
J2, J3 = 3.5 mm sockets · +5 V from a spare USB lead. The caps only set corner frequencies:
R6 + C4 is a 3.4 kHz low-pass, C5 into the jack's 2 kΩ is ~100 Hz.

Two honest caveats about this first version. The chopper is **unbalanced**, so expect LO
leak-through — R6/C4 is what removes it; a 74HC4066 replaces the whole stage with a balanced
switch if you'd rather. And a PN2907A has more 1/f noise at 58 kHz than a JFET: if the pile
holds a 2N3819, MPF102 or J113, use that for Q1 and leave the chopper as drawn.

The elegant part: **the LO comes from the same clock as the ADC**, so the intermediate
frequency carries no crystal error, and tuning is a text box rather than a knob:

```bash
./lf-record.sh tower.wav 10 59000          # LO at 59 kHz → the 58 kHz band lands at 1 kHz
python3 lf-analyse.py tower.wav --if 1000
```

Sweep the LO and print the peak — that is a **scalar network analyser for the low band**, and
it is how you characterise your own loop's resonance and Q without owning a VNA yet.

## Building it: breadboard, formers, and which coil is which

![block diagram](block.png)

**Breadboard first — it is fine here.** At 58 kHz the wavelength is 5.2 km, so a breadboard's
contact resistance and stray inductance are irrelevant; the electrical reasons breadboards are bad
at RF do not exist at this frequency. Solder pin headers onto the XIAO so it plugs in (the header
kit on hand covers this), keep the loop's leads in a screw terminal or twisted rather than in a
breadboard row, and move to the pad-per-hole board once it works — that is what the build sheets
assume.

**Two coils, and they are not interchangeable:**

| | Coil A — receiver | Coil B — transmitter |
|---|---|---|
| Turns | **~8–12, about 30 cm square** (see `loop_sweep.py`) | 20–40 on a 30–40 mm former |
| Driven by | nothing — the field drives it | XIAO D1, through 47–100 Ω |
| Core | **air only, always** | plastic/cardboard/PVC; a ferrite rod would multiply the field if you want a stronger source |
| Role | stage 1's antenna | bench testing and calibration only |

**Corrected: a tuning capacitor belongs in stage 1 too.** An earlier version of this guide said
the mic input's 2 kΩ load made tuning pointless. The arithmetic says otherwise — the loop's own
reactance at 58 kHz stays small (255 Ω even at 24 turns), so the input barely loads it and a tuned
loop still multiplies the level by ten or more. `loop_sweep.py` predicts a **real optimum near ten
turns** for a tuned 30 cm loop into 2 kΩ: below that the induced EMF is small, above it the loop's
own reactance shorts the tuned circuit. So stage 1 becomes five parts: clamps, tuning capacitor
across the loop, DC block, jack.

The exception is deliberate broadband work — scanning 20–90 kHz for an interference source. A
tuned loop flattens the *shape* of what it receives, so for spectrum hunting leave the tuning
capacitor out and accept the lower level.


**The former** is just the shape you wind the wire around, and it **stays in** — it becomes the
coil's structure. What matters is the material: **never metal**, because a metal former is a
shorted turn that destroys the coil's inductance and Q. Plastic, cardboard, wood, PVC pipe, a pill
bottle, a food container, a plastic bucket rim, a picture frame or a hula hoop all work. What
sets sensitivity is **turns × area**, not the former.

**And you are reading the design correctly:** stage 1 is the detector with its coil, and yes there
is a second coil to transmit with — that is precisely what the XIAO drives. At a real site you
don't need it at all: the pedestal is the transmitter, throwing 0–200 A/m, and coil A receives it
exactly as it does on the bench. The only difference between bench and site is which transmitter
you are listening to.

**One pin, two different jobs, never at the same time.** In bench mode D1 drives *coil B* through a
resistor. In stage 2 the same pin drives the *chopper* through a capacitor — a wire, no coil.
That is the whole reason the diagram has two panels.

## The loop: measure it, don't guess it

Your component tester (`LOT-0010`) reads inductance. Wind the loop, measure `L`, then

```
C = 1 / (4π² f² L)          f = 58 kHz → 4π²f² = 1.328e11
```

| measured L | tuning C for 58 kHz |
|---|---|
| 50 µH | 150 nF |
| **75 µH** | **100 nF** ← matches the 0.1 µF you have |
| 200 µH | 38 nF |
| 470 µH | 16 nF |
| 1 mH | 7.5 nF |

A ten-turn 30 cm loop is in the tens-of-µH region, so a 0.1 µF is likely to be very close.
**Air core only** — a ferrite rod saturates in a tower's field and lies to you about strength.
And the resonance does not have to be exact: set the LO to (loop resonance − 1 kHz) and the
receiver works wherever the loop happens to sit.

## What a session on a tower looks like

1. **At the pedestal:** loop on the ground or held vertical, 1 m away. Record 10 s. You are
   looking for 56–62 kHz energy and a pulsed envelope.
2. **The aisle walk:** record at the same spot for each tower pair you switch, and compare
   peak levels in the CSV. This is the field map — amplitude only.
3. **Interference:** fluorescent fixtures, neon, LED drivers and switch-mode supplies all
   throw hash. Record, then have someone kill lights one at a time, and log what disappears.
   This is the diagnostic no wifi or EAS tool does for you.
4. **Drift:** leave it recording with `--csv` for an hour and plot the peak over time.

Limits worth stating: the numbers are **relative**, not calibrated field strength; there is no
phase; and 8.2 MHz RF is a different band for different instruments (tinySA, VNA).

## Roadmap

The same front end into an ESP32 with an SD card makes a **standalone aisle logger** — a pod
you leave for a week and read afterwards. That is the natural next build, and it needs no
laptop in the store.
