# EAS tower simulator

A magnetoquasistatic model of an EAS gate, built to answer questions that are hard to answer on
site: *what changes when there are several labels instead of one?  What does a cluster do?  How
much does spacing, orientation, and label Q matter?*

## Status

**v0 spike, 2026-11-25.** The RF (8.2 MHz) model runs and produces the two things worth looking at:

- `renders/fig1_dips.png` — the label signal at the RX coil across a frequency sweep, for one
  label, two labels 20 cm apart, and three labels in a 5 cm cluster.
- `renders/fig2_cloud.png` — the "cloud": field magnitude over the gate cross-section, from the
  pedestal **plus** each label's own induced magnetic moment, so the field warps where labels sit.

```sh
uv venv .venv --python 3.13          # numpy + matplotlib only
uv pip install --python .venv/bin/python numpy matplotlib
.venv/bin/python sim/rf_gate.py      # prints a summary table, writes renders/
```

## What is modelled, and what is not

Modelled: the interaction physics that decides detection — mutual inductance between the pedestal
coils and each label (Biot–Savart), label↔label coupling (each label as a magnetic dipole),
label resonance and detuning, and the resulting signal at the receiver coil.

Not modelled: the gate's own detection algorithm (AGC, phase windows, thresholds, alarm logic),
and the store environment — shelving, floor steel, doors, people. Those are where a real gate's
behaviour actually comes from, and they are additive: this model says what the *field* is doing,
not what the *box* decides.

**Absolute numbers are not trustworthy until calibrated.** The geometry and currents are assumed
(`I_TX = 2 A`, a 3 cm label, Q = 60). What is robust is the *structure*: which effects exist, how
they scale, and what changes when you double the label count. Calibration plan in
`docs/PHYSICS.md`: a NanoVNA sweep of one real label (f0, Q) plus gate↔label coupling vs distance,
then fit.

## Next

1. Calibrate against the VNA (label f0/Q; coupling vs distance).
2. Sweepable scene with a moving label and an animated cloud.
3. Metal-environment proxies (shorted lossy loops) — the effect that makes real stores hard.
4. AM (58 kHz) time-domain model: pulsed transmitter, ringing strip, listen-between-pulses.
