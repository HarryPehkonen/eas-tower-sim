# EAS tower simulator

A magnetoquasistatic model of an EAS gate, built to answer questions that are hard to answer on
site: *what changes when there are several labels instead of one?  What does a cluster do?  How
much does spacing, orientation, label Q, or the metal around a gate matter?*

## What runs today

**v0, 2026-11-25.** Two scripts, each printing its own tables and writing PNGs to `renders/`.

- `sim/rf_gate.py` — the gate and its labels:
  - `fig1_dips.png`: label signal at the RX coil across a frequency sweep — one label, three labels
    20 cm apart, three labels 2 cm apart.
  - `fig2_cloud.png`: the "cloud" — field magnitude over the gate cross-section, from the pedestal
    **plus** each label's own induced magnetic moment.
- `sim/metal_env.py` — the metal-environment proxy:
  - `fig3_metal.png`: the label's own signal with metal present.
  - `fig4_metal_cloud.png`: the cloud, with the metal wires masked out of the map.
  - `fig5_margin.png`: the label's signal against the metal's own background — the margin a gate
    actually has to work with.

```sh
uv venv .venv --python 3.13          # numpy + matplotlib, nothing system-wide
uv pip install --python .venv/bin/python numpy matplotlib
.venv/bin/python sim/rf_gate.py      # about 10 s
.venv/bin/python sim/metal_env.py    # about 19 s
```

**Output is static figures plus printed tables — not an interactive scene.** No sliders, no
animation, no 3D yet. An animation (matplotlib to MP4) or a rotatable scene (plotly, as a
self-contained HTML) is a next step, not a current feature.

## What is modelled, and what is not

Modelled: the interaction physics that decides detection — mutual inductance between the pedestal
coils and every object (Biot–Savart for the coils, Neumann integration between loops, never a typed
coefficient), label↔label and label↔metal coupling, label resonance and detuning, and the resulting
signal at the receiver.

Not modelled: the gate's own detection algorithm (AGC, phase windows, thresholds, alarm logic), and
whatever the environment does that a lumped proxy cannot express. Those are where a real gate's
behaviour actually comes from: this model says what the *field* is doing, not what the *box* decides.

**Absolute numbers are not trustworthy until calibrated.** Geometry and currents are assumed
(`I_TX = 2 A`, 3 cm labels, Q = 60). What is robust is the *structure*: which effects exist, how
they scale, and what changes when the label count doubles. The calibration plan — a NanoVNA sweep of
one real label for f0 and Q, then the same label against known geometry — is in `docs/PHYSICS.md`,
along with the traps already hit and one result that is **not** usable, with the reason.

## Next

1. Fix the large-sheet model (`docs/PHYSICS.md`): loops sized to the field, or sheet impedance.
2. Calibrate against the VNA (label f0/Q; coupling vs distance) — this is what makes it predictive.
3. Animate it: a label walking through the gate, the cloud warping, the RX response traced below.
4. AM (58 kHz) time domain: pulsed transmitter, ringing strip, listen-between-pulses window.

## Licence

Public domain, per the Unlicense — see `LICENSE`.
