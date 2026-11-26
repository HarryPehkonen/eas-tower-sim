"""RF EAS gate model - v0.

Two pedestal loops, N labels as resonant LC tanks, all coupling computed from the field
(Biot-Savart for the pedestal, magnetic dipoles for the labels).  Quasistatic: at 8.2 MHz
lambda/2pi = 5.8 m against a 1.5 m gate, so this is a coupled-coil problem, not a wave problem.

What is modelled:  whether the receiver sees a label, and how that changes with the number of
                   labels, their spacing and their Q.
What is NOT:       the gate's own detection algorithm (AGC, thresholds, alarm logic) and the
                   store environment (shelving, floor steel, doors).  See docs/PHYSICS.md.

Run:  .venv/bin/python sim/rf_gate.py     (writes renders/*.png and prints a summary)
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MU0 = 4 * np.pi * 1e-7
F0 = 8.2e6                                  # RF EAS carrier (labels 1.75-9.5 MHz, 8.2 standard)
W0 = 2 * np.pi * F0


def B_segments(P, segments, I=1.0, n=120):
    """B (T) at points P (Np,3) from straight wire segments carrying current I.

    Numerical Biot-Savart over n sub-elements per segment, midpoints:
    dB = mu0*I/4pi * (dl x R)/R^3, R measured from the element to the field point.
    """
    P = np.atleast_2d(np.asarray(P, float))
    out = np.zeros_like(P)
    for A, B in segments:
        A, B = np.asarray(A, float), np.asarray(B, float)
        ts = (np.arange(n) + 0.5) / n
        Q = A[None, :] + ts[:, None] * (B - A)[None, :]
        dl = (B - A) / n
        for i0 in range(0, len(P), 400):
            R = P[i0:i0 + 400, None, :] - Q[None, :, :]            # (np,n,3)
            r = np.linalg.norm(R, axis=2)                          # (np,n)
            out[i0:i0 + 400] += (np.cross(dl[None, None, :], R) / (r**3)[:, :, None]).sum(axis=1)
    return MU0 * I / (4 * np.pi) * out


def B_dipole(P, pos, m):
    """B from a magnetic dipole moment m at pos.  Complex-safe: a phasor moment gives a phasor B."""
    P = np.atleast_2d(np.asarray(P, float))
    R = P - np.asarray(pos, float)
    r = np.linalg.norm(R, axis=1)
    good = r > 1e-9                                   # a dipole cannot describe its own source region
    rh = np.zeros_like(R)
    rh[good] = R[good] / r[good, None]
    m = np.asarray(m)
    B = MU0 / (4 * np.pi) * (3 * rh * (rh @ m)[:, None] - m) / np.where(good, r, 1.0)[:, None]**3
    B[~good] = np.nan
    return B


def rect_loop(x, half_y, z0, z1):
    """A rectangular pedestal loop in the y-z plane at distance x (4 straight segments)."""
    c = [(x, -half_y, z0), (x, half_y, z0), (x, half_y, z1), (x, -half_y, z1)]
    return [(np.array(c[i], float), np.array(c[(i + 1) % 4], float)) for i in range(4)]


# ----------------------------------------------------------------- geometry and tag model
GATE_W = 0.75          # pedestals at x = -0.75 and +0.75 -> 1.5 m gate
PED_HALF_Y = 0.05      # mirror of the label spacing along the travel direction
PED_H = 0.90
TX = rect_loop(-GATE_W, PED_HALF_Y, 0.0, PED_H)
RX = rect_loop(+GATE_W, PED_HALF_Y, 0.0, PED_H)

I_TX = 2.0             # ASSUMED coil current; scales the answer linearly
A_LABEL = 0.03 ** 2    # a 3 cm square label
L_LABEL = 1.0e-6       # printed-label tank inductance; C follows from F0
Q_LABEL = 60.0         # label Q - a NanoVNA measurement on a real label replaces this
R_LABEL = W0 * L_LABEL / Q_LABEL
C_LABEL = 1.0 / (W0**2 * L_LABEL)
N_HAT = np.array([1.0, 0.0, 0.0])   # label normal: facing across the gate


def Mt_of(pos):
    """TX -> label mutual inductance: flux through the label per amp of coil current."""
    return np.array([(B_segments(p[None, :], TX, I_TX)[0] @ N_HAT) * A_LABEL / I_TX for p in pos])


def Mr_of(pos):
    """label -> RX, by reciprocity."""
    return np.array([(B_segments(p[None, :], RX, I_TX)[0] @ N_HAT) * A_LABEL / I_TX for p in pos])


def Mll_of(pos):
    """label <-> label: each label's field is a dipole of moment A*n_hat per amp."""
    n = len(pos)
    M = np.zeros((n, n), dtype=complex)
    for i in range(n):
        B = B_dipole(pos, pos[i], N_HAT * A_LABEL)
        M[i] = np.array([(B[j] @ N_HAT) * A_LABEL for j in range(n)])
    M[~np.isfinite(M)] = 0.0
    np.fill_diagonal(M, 0.0)
    return M


def label_currents(pos, f):
    """Solve the coupled network: each tank, plus jw*M between tanks, driven by the TX coil."""
    pos = np.asarray(pos, float)
    w = 2 * np.pi * f
    Z = np.diag(np.full(len(pos), R_LABEL + 1j * (w * L_LABEL - 1 / (w * C_LABEL))))
    Z = Z + 1j * w * Mll_of(pos)
    return np.linalg.solve(Z, -1j * w * Mt_of(pos) * I_TX)


def rx_response(pos, freqs):
    """Voltage induced in the RX coil by the labels, across a sweep."""
    pos = np.asarray(pos, float)
    Mr = Mr_of(pos)
    return np.array([abs(np.sum(1j * 2 * np.pi * f * Mr * label_currents(pos, f))) for f in freqs])


def field_map(pos, currents, xs, ys, z=0.5, mask_r=0.01):
    """|B| over a plane: pedestal field plus every label's induced moment (masked inside a label)."""
    X, Y = np.meshgrid(xs, ys)
    pts = np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, z)])
    B = B_segments(pts, TX, I_TX).astype(complex)
    for p, I in zip(np.asarray(pos, float), currents):
        if abs(I) > 0:                                   # a dead label need not be drawn
            B = B + B_dipole(pts, p, N_HAT * A_LABEL * I)
    near = np.zeros(len(pts), bool)
    for p in np.asarray(pos, float):
        near |= np.linalg.norm(pts - p, axis=1) < mask_r
    mag = np.linalg.norm(B, axis=1)
    mag[near] = np.nan                                   # a hole, not a fake spike
    return X, Y, mag.reshape(X.shape)


def k_table():
    """Label-label coupling vs separation, for the model's tank and for a bare 30 mm loop."""
    a, b = 0.030, 0.0005
    L_bare = MU0 * a * (np.log(8 * a / b) - 2)
    print("label-label coupling k, aligned face to face along the gate axis:")
    print(f"  {'separation':>10s}  {'k (printed label, L=1 uH)':>26s}  {'k (bare 30 mm loop)':>20s}"
          f"  {'1/Q at Q=60':>12s}")
    for d in (0.01, 0.02, 0.03, 0.05, 0.10, 0.20):
        pos = np.array([[0.0, 0.0, 0.5], [d, 0.0, 0.5]])
        k_model = Mll_of(pos)[0, 1].real / L_LABEL
        B = B_dipole(np.array([[d, 0.0, 0.5]]), np.array([0.0, 0.0, 0.5]), N_HAT * a**2)[0]
        k_bare = (B @ N_HAT).real * a**2 / L_bare
        print(f"  {d*100:7.1f} cm  {k_model:26.4f}  {k_bare:20.4f}  {1/Q_LABEL:12.4f}")


def main():
    k_table()

    freqs = np.linspace(7.9e6, 8.5e6, 700)
    cases = [("1 label", [[0.0, 0.0, 0.5]]),
             ("3 labels, 20 cm apart", [[-0.20, 0.0, 0.5], [0.0, 0.0, 0.5], [0.20, 0.0, 0.5]]),
             ("3 labels, 2 cm apart", [[-0.02, 0.0, 0.5], [0.0, 0.0, 0.5], [0.02, 0.0, 0.5]])]

    print(f"\nlabel tank: L = {L_LABEL*1e6:.2f} uH, C = {C_LABEL*1e12:.0f} pF, Q = {Q_LABEL:.0f}"
          f"  -> R = {R_LABEL:.2f} ohm ; 1/Q = {1/Q_LABEL:.4f}")
    print(f"{'case':24s} {'peak f':>9s} {'local maxima':>13s} {'k neighbours':>13s}")

    fig, ax = plt.subplots(figsize=(8, 4.6))
    for label, pos in cases:
        r = rx_response(pos, freqs)
        rn = r / r.max()
        k = (Mll_of(np.asarray(pos, float))[0, 1].real / L_LABEL) if len(pos) > 1 else float("nan")
        # a resonance split shows up as two local maxima
        peaks = [i for i in range(1, len(r) - 1) if r[i] > r[i-1] and r[i] >= r[i+1]]
        print(f"{label:24s} {freqs[np.argmax(r)]/1e6:6.3f} MHz {len(peaks):13d} {k:13.4f}")
        ax.plot(freqs / 1e6, rn, lw=1.7, label=f"{label}  (k = {k:.3f})")

    ax.axvline(F0 / 1e6, color="k", ls=":", lw=0.9, label="8.200 MHz")
    ax.set_xlabel("frequency (MHz)")
    ax.set_ylabel("label signal at the RX coil (normalised)")
    ax.set_title("RF EAS at 8.2 MHz: one label vs three, spread vs crowded\n"
                 "labels as LC tanks (Q = 60, L = 1 uH); every coupling computed from the field")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig("renders/fig1_dips.png", dpi=130)

    pos = np.asarray(cases[2][1], float)
    cur = label_currents(pos, F0)
    print("\nlabel currents at 8.2 MHz: " + ", ".join(f"{abs(i)*1e3:.2f} mA" for i in cur))
    xs, ys = np.linspace(-1.05, 1.05, 150), np.linspace(-0.7, 0.7, 100)
    X, Y, Bmag = field_map(pos, cur, xs, ys)
    print(f"peak |B| in the plane: {np.nanmax(Bmag)*1e6:.1f} uT "
          f"(labels masked within 1 cm - a dipole cannot describe its own source region)")

    fig2, ax2 = plt.subplots(figsize=(8, 5.2))
    cs = ax2.contourf(X, Y, Bmag * 1e6, levels=24, cmap="inferno")
    ax2.contour(X, Y, Bmag * 1e6, levels=12, colors="w", linewidths=0.3, alpha=0.5)
    for x0, nm in ((-GATE_W, "TX pedestal"), (GATE_W, "RX pedestal")):
        ax2.plot([x0, x0], [-PED_HALF_Y, PED_HALF_Y], color="cyan", lw=4, alpha=0.9)
        ax2.annotate(nm, (x0, 0.60), color="cyan", fontsize=8, ha="center")
    ax2.plot(pos[:, 0], pos[:, 1], "o", ms=10, mfc="none", mec="lime", mew=1.7)
    ax2.annotate("3 labels (2 cm apart)", (0, -0.63), color="lime", fontsize=8, ha="center")
    fig2.colorbar(cs, ax=ax2, label="|B| (uT) at mid-height (z = 0.5 m)")
    ax2.set_xlabel("x - across the gate (m)")
    ax2.set_ylabel("y - travel direction (m)")
    ax2.set_title("the 'cloud': pedestal field + the labels' own induced moments")
    fig2.tight_layout()
    fig2.savefig("renders/fig2_cloud.png", dpi=130)
    print("wrote renders/fig1_dips.png, renders/fig2_cloud.png")


if __name__ == "__main__":
    main()
