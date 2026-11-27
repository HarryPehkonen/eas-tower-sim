# The physics this simulator is allowed to claim

## Why quasistatic is the right approximation

| technology | carrier | lambda | lambda/2pi | gate spacing | regime |
| --- | --- | --- | --- | --- | --- |
| AM (acousto-magnetic) | 58 kHz | 5.17 km | 823 m | 1–2 m | deep near field |
| RF | 8.2 MHz | 36.6 m | 5.82 m | 1–2 m | deep near field |

At a 1.5 m gate both are far inside the near field, so the problem is **coupled coils** — mutual
inductance, resonant tanks, detuning — and not wave propagation. That is why a few hundred lines of
linear algebra is a legitimate model rather than a cartoon.

## How each technology actually detects (checked against sources, not assumed)

- **RF 8.2 MHz.** The system sweeps a magnetic (H) field around 8.2 MHz and watches for a **dip in
  its own coil's response** as a resonant label absorbs energy. Labels are LC tanks resonating
  anywhere in 1.75–9.5 MHz (8.2 MHz standard, ±4%). No non-linearity is involved.
- **AM 58 kHz.** The transmitter emits **pulses** at ~58 kHz; the magnetostrictive amorphous strip
  resonates *longitudinally* by magnetostriction and **keeps ringing after the burst**, and the
  receiver listens **between** pulses, checking frequency, time-synchronisation, level and
  repetition rate. A semi-hard bias magnet is required or the strip responds at 2F — and
  demagnetising that bias is how the tag is deactivated.
- **Microwave 2.45 GHz.** The only *harmonic* mechanism: a diode re-emits 4.9 GHz. Do not model
  RF labels as non-linear.

Implication: an AM tag is best represented by a **crystal-like motional branch** (mechanical damping
dominates the loss, so a bare LC tank gets the quality factor wrong by orders of magnitude), and the
AM observable is a *time-domain* ring-down rather than a swept dip.

## Label-to-label coupling (printed by the model: `k_table()`)

Two identical resonators coupled by k shift each other by ±k/2 and fall off their own resonance when
**k > 1/Q**. The distances below are from the model's own geometry, all labels aligned face to face
along the gate axis; the bare-loop column uses a 30 mm loop with 0.5 mm wire.

| separation | k, printed label (L = 1 µH) | k, bare 30 mm loop (L = 0.16 µH) | 1/Q at Q = 60 |
| --- | --- | --- | --- |
| 1.0 cm | 0.162 | 1.03 *(model breaking down: k cannot exceed ~1)* | 0.0167 |
| 2.0 cm | 0.020 | 0.129 | 0.0167 |
| 3.0 cm | 0.0060 | 0.038 | 0.0167 |
| 5.0 cm | 0.0013 | 0.0082 | 0.0167 |
| 10.0 cm | 0.0002 | 0.0010 | 0.0167 |

So "how close is too close" is a **parameter question, not a rule of thumb**: at Q = 60 the crowding
distance is roughly **2 cm for a printed label** and **4–5 cm for a bare loop**, and it scales as 1/Q
— a Q = 500 tag is detuned about eight times further out. The robust parts are the 1/d³ scaling and
the k > 1/Q threshold; the centimetres move with L, Q and geometry.

**This corrected an earlier hand-wave of mine.** A first pass claimed clusters are "still detuned at
10 cm" — true for a bare 0.16 µH loop, false for a printed 1 µH label tank, because k = M/L and the
two differ by 6×. Same coupling, different self-inductance. Generate the numbers, don't quote them.

## Two traps already hit, kept here so they are not hit again

1. **A near-lossless tag model makes the coupled system nearly singular at resonance.** With a bare
   loop, R = ωL/Q came out at ~0.3 mΩ and an "aggregate response vs number of labels" run returned
   thousands of times the single-label reading — nonsense. Fix: real loss, and evaluate a **sweep**,
   never a single point at f0.
2. **A field grid that passes through a label divides by zero.** A magnetic dipole cannot describe
   the field inside its own source region, so the model masks grid points within 1 cm of a label and
   leaves a hole rather than a fake spike.
3. **Dipole moments are phasors.** Casting the label current to float silently discards the phase;
   the field must stay complex and be turned into a magnitude only at the end.

## What this model must never be used to claim

- **The gate's verdict.** Detection thresholds, AGC, phase windows and alarm logic are the vendor's,
  not the physics'. The model says what the field does; only measurement says whether a particular
  gate alarms.
- **Absolute field strength or range** before calibration. Coil turns, current, geometry and even the
  label's own L/Q are assumed here; a 2× error in absolute terms would be unsurprising.
- **The environment.** Metal shelving, floor steel and door frames detune and shield dramatically —
  which is why EAS is finicky in real stores. A lumped proxy (shorted lossy loops) is the honest way
  to include it, and it is not in yet.

## Metal environment proxy (v0)

Metal near a gate is modelled as **shorted loops**: R from resistivity and conductor cross-section,
L from the loop geometry, every mutual inductance from Neumann integration, no capacitance. All
three real effects fall out of the one coupled solve — energy absorption, detuning of the pedestal
coil, and the re-radiated field that moves a label off the frequency the gate listens on.

The number that matters is not the label's own signal but the **margin against the metal's own
background** at the receiver: a gate can subtract a steady baseline, but the label still has to
stand out above the metal.

| scenario | label's signal | metal's background | margin |
| --- | --- | --- | --- |
| no metal | 0.00 dB | — | — |
| steel shelf, 30 cm outboard | 0.00 dB | −81.42 dB | +81.42 dB |
| alu sheet 5 mm behind the label | **−3.04 dB** | **+25.25 dB** | **−28.29 dB** |
| alu foil 3 cm from the label | −1.28 dB | +3.33 dB | −4.61 dB |

**The finding that matters for service work:** a metal sheet 5 mm behind a label costs the label
about 3 dB and puts the metal roughly **25 dB above the label** at the receiver — a −28 dB margin.
The gate is listening to the metal, not the label. That is the physical reason a label stuck to a
can or foil becomes undetectable, and it is a *detuning* effect as much as an amplitude one: the
sheet's re-radiated field drags the label's resonance, which is why the dipole in the field map
warps rather than simply fading.

**Honest failure, recorded rather than tuned away.** The first attempt modelled a large sheet as
many parallel thin strips, expecting convergence as the mesh got finer. It does not converge: the
background falls monotonically with strip count (−61.63 dB at 2 strips, −81.42 at 8, −91.16 at 32)
and the absolute magnitudes for a 1.0 × 1.8 m steel panel 30 cm from a pedestal are orders of
magnitude too small — the shelf row above is therefore **not usable**. The cause is physical, not
numerical: **eddy currents in a sheet circulate at the scale of the field, not at the scale of an
arbitrary mesh.** For a small object in a nearly uniform field that scale is the object itself, so
one loop is right; for a large sheet in a pedestal's field that scale is of the order of the
pedestal's own dimensions. A large sheet needs loops sized to the field, or a sheet-impedance
formulation — and the effective loop geometry is precisely what the calibration measurement should
fix. Until then: **the label-side results are usable; the structure-side magnitudes are not.**

## Calibration plan (what makes this a tool rather than a toy)

1. NanoVNA S21 sweep of one real label → f0 and Q.
2. The same label at a series of known positions in a real gate → the coupling curve k(d).
3. Fit the model's assumed geometry and current to those measurements.
4. Only then predict the multi-label case, and check it against the gate.
5. When a prediction fails, treat it as a *model* error — ask what was left out — rather than
   fudging parameters until the curve looks right.

### What that needs, and what it costs in Canada (prices checked 2026-11-25)

The one instrument that does **both** required jobs is a **NanoVNA-H4**: 10 kHz – 1.5 GHz, so it
reaches the 58 kHz AM band *and* 8.2 MHz RF, and it measures **phase**, which is what a
polarity/tuning diagnosis turns on.

| item | where | price |
| --- | --- | --- |
| NanoVNA-H4 (cal kit + cables usually included) | Amazon.ca | **CAD 115–140** |
| same, cheapest route | AliExpress | CAD 70–100, 2–6 weeks, duty/returns on you |
| tinySA Basic (100 kHz–350 MHz, RF only, + signal generator) | Amazon.ca / AliExpress | CAD ~100–150 |
| tinySA Ultra / Ultra+ (5.3–7.3 GHz) | Amazon.ca | CAD **322–400** |
| SMA attenuator set, cables, adapters | **Mouser.ca / DigiKey.ca** | CAD 15–35 — CAD billing, no brokerage surprises |
| H-field loop probe (or build one) | AliExpress, or the parts bin | CAD 20–40 |

Notes that matter more than the prices:

- **The tinySA does not see 58 kHz.** Its low input starts at 100 kHz, so the AM band is out of
  scope — and it has no phase measurement, so it cannot answer the polarity question. It is a
  spectrum tool (interference hunting, jammers, harmonics), not the calibration instrument.
- **The Ultra costs three times the H4** and still can't do the one thing the H4 can. Buy the H4
  first; a spectrum analyzer is a later, optional companion.
- **Mouser/DigiKey do not stock NanoVNA or tinySA** (no such product line), but they are the right
  place for the attenuators, cables and a proper cal kit — billed in CAD with no courier brokerage,
  which is the part that bites when ordering from US ham dealers.
