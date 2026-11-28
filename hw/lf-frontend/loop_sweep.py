#!/usr/bin/env python3
"""
loop_sweep.py — predict what the receive loop should hear before you wind it.

This is the "predict" half of predict-then-measure: it predicts the curve you are about to
measure by hand, one turn at a time, so the measurement has something to disagree with.

Model:
  transmitter  H = N_t·I·r_t² / (2·(r_t² + d²)^{3/2})     on-axis loop, A/m
  receiver     V = w·u0·H·N_r·A_r                         induced EMF, volts  (grows as N)
  loop react   wL = w·u0·r·N²·(ln(8r/a) - 2)              grows as N²
  tuning C     C = 1/(w²·L)                               puts the loop on the source frequency
  loaded Q     Q_load = min(Q_unloaded, R_in/(wL))         the input impedance caps the Q

The interesting result: into the laptop's 2 kΩ mic input, a TUNED loop has a real optimum
around ten turns. Below that the EMF is small; above it the loop's own reactance swells and
shorts the tuned circuit. Untuned, the level just creeps up with turns and stays ~50× lower.
That is the shape to look for when you add a turn and measure.

Draw the self-resonance line on the same chart: it stays far above 58 kHz for any plausible
turn count, which is why the limit is the amplifier, not the coil.

Edit the constants at the top to match your real hardware, then re-run.
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pathlib

MU0 = 4 * np.pi * 1e-7
F0 = 58_000.0
W0 = 2 * np.pi * F0

# ── your hardware ────────────────────────────────────────────────────────────────────
LOOP_SIDE = 0.30          # receive loop, square side, m
WIRE_R    = 0.0006        # wire radius, m
C_SELF    = 20e-12        # loop interwinding capacitance, F
N_LOOP    = np.arange(1, 41)
D_TEST    = 0.30          # separation for the turn sweep, m
Q_UNLOADED = 50.0         # what the loop could do if nothing loaded it
R_LOW     = 2000.0        # laptop mic input load, ohms
N_TX      = 30            # transmit coil turns
R_TX      = 0.018         # transmit coil radius, m
I_TX      = 0.020         # transmit coil current, A

R_EQ = np.sqrt(LOOP_SIDE ** 2 / np.pi)


def loop_L(n, r=R_EQ, a=WIRE_R):
    return MU0 * r * n ** 2 * (np.log(8 * r / a) - 2)


def tune_C(n):
    return 1.0 / (W0 ** 2 * loop_L(n))


def self_res(n):
    return 1.0 / (2 * np.pi * np.sqrt(loop_L(n) * C_SELF))


def H_on_axis(d, n_t=N_TX, r=R_TX, i=I_TX):
    return n_t * i * r ** 2 / (2 * (r ** 2 + d ** 2) ** 1.5)


def emf(n, d=D_TEST):
    return W0 * MU0 * H_on_axis(d) * n * LOOP_SIDE ** 2


def v_untuned_into(n, rl=R_LOW, d=D_TEST):
    """Untuned, straight into a resistive input: nearly a voltage source, so it creeps up."""
    return emf(n, d) * rl / np.hypot(rl, W0 * loop_L(n))


def v_tuned_into(n, rl=R_LOW, d=D_TEST):
    """Tuned, loaded by rl: Q is capped by rl/wL, which is what creates the optimum."""
    q = min(Q_UNLOADED, rl / (W0 * loop_L(n)))
    return emf(n, d) * q


def main():
    print(f"receive loop {LOOP_SIDE*100:.0f} cm square, wire r {WIRE_R*1e3:.2f} mm "
          f"→ equal-area circle r = {R_EQ*100:.1f} cm")
    print(f"source {N_TX} turns r {R_TX*1000:.0f} mm at {I_TX*1000:.0f} mA → "
          f"field {H_on_axis(D_TEST)*1e3:.2f} mA/m at {D_TEST*100:.0f} cm\n")
    print("  N   L(µH)  wL(Ω)  C for 58k    EMF    untuned/2k   tuned/2k   tuned/hi-Z  self-res")
    rows = []
    for n in N_LOOP:
        L = loop_L(n); wl = W0 * L
        vu = v_untuned_into(n) * 1e3
        vl = v_tuned_into(n) * 1e3
        vh = emf(n) * min(Q_UNLOADED, 1e9) * 1e3
        rows.append((n, L * 1e6, wl, tune_C(n) * 1e9, emf(n) * 1e3, vu, vl, vh,
                     self_res(n) / 1e6))
        if n in (1, 2, 4, 8, 10, 12, 16, 20, 24, 32, 40):
            print(f"{n:3d} {rows[-1][1]:7.1f} {wl:6.0f}  {rows[-1][3]:8.1f} nF  "
                  f"{rows[-1][4]:6.2f}  {vu:8.2f} mV  {vl:8.2f} mV  {vh:8.1f} mV  "
                  f"{rows[-1][8]:7.2f} MHz")

    best = max(rows, key=lambda r: r[6])
    print(f"\nBEST tuned into the laptop input:  N = {best[0]} turns at {best[6]:.0f} mV, "
          f"tuning C = {best[3]:.0f} nF")
    print("  below that the induced EMF is small; above it the loop's own wL shorts the tank")
    print(f"into a high-Z buffer (stage 2), more turns keep helping — {rows[-1][7]:.0f} mV at N = {N_LOOP[-1]}")
    print("the self-resonance never comes near 58 kHz, so the coil is not the limit — the input is")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.2), dpi=160)
    ns = [r[0] for r in rows]
    ax1.plot(ns, [r[4] for r in rows], "o-", color="#0b5fa5", ms=3, label="EMF induced (∝ N)")
    ax1.plot(ns, [r[5] for r in rows], "v-", color="#5a6b7a", ms=3, label="untuned into 2 kΩ")
    ax1.plot(ns, [r[6] for r in rows], "s-", color="#1b6b2f", ms=3, label="tuned into 2 kΩ (mic input)")
    ax1.plot(ns, [r[7] for r in rows], "d--", color="#b3261e", ms=3, label="tuned into a high-Z buffer")
    ax1.axvline(best[0], color="#1b6b2f", lw=1, ls=":")
    ax1.annotate(f"optimum ≈ {best[0]} turns", xy=(best[0], best[6]), xytext=(best[0] + 4, best[6]),
                 fontsize=9, color="#1b6b2f",
                 arrowprops=dict(arrowstyle="->", color="#1b6b2f", lw=1))
    ax1.set_xlabel("receive loop turns"); ax1.set_ylabel("level at 58 kHz (mV)")
    ax1.set_title(f"level vs turns at {D_TEST*100:.0f} cm"); ax1.grid(alpha=.3)
    ax1.legend(fontsize=8.2)
    ax1b = ax1.twinx()
    ax1b.plot(ns, [r[8] for r in rows], ":", color="#c9b8e8", lw=1.4)
    ax1b.set_ylabel("self-resonance (MHz)", color="#7a4bbb")
    ax1b.axhline(0.058, color="#7a4bbb", ls="--", lw=1)
    ax1b.text(ns[-1], 0.09, "58 kHz — the coil is never the limit", color="#7a4bbb",
              fontsize=8.5, ha="right")

    ds = np.linspace(0.03, 0.6, 60)
    for n in (4, 10, 20, 40):
        ax2.semilogy(ds * 100, [v_tuned_into(n, d=d) * 1e3 for d in ds], label=f"{n} turns, tuned")
    ax2.axhline(0.05, color="#1b6b2f", ls="--", lw=1.2)
    ax2.text(45, 0.058, "typical mic-input floor ≈ 50 µV", color="#1b6b2f", fontsize=8.6)
    ax2.set_xlabel("separation (cm)"); ax2.set_ylabel("tuned level (mV, log)")
    ax2.set_title("level vs distance — field falls as ~1/d³"); ax2.grid(alpha=.3, which="both")
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    out = pathlib.Path(__file__).parent / "loop_sweep.png"
    fig.savefig(out, facecolor="white")
    print("wrote", out)


if __name__ == "__main__":
    main()
