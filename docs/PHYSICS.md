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

## Calibration plan (what makes this a tool rather than a toy)

1. NanoVNA S21 sweep of one real label → f0 and Q.
2. The same label at a series of known positions in a real gate → the coupling curve k(d).
3. Fit the model's assumed geometry and current to those measurements.
4. Only then predict the multi-label case, and check it against the gate.
5. When a prediction fails, treat it as a *model* error — ask what was left out — rather than
   fudging parameters until the curve looks right.
