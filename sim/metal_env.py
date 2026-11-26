"""Metal environment proxy for the RF EAS gate model.

Metal near a gate matters in three ways, and all three fall out of *one* coupled-network solve:

  1. it absorbs field energy (eddy currents dissipate),
  2. it detunes the pedestal coil (reflected reactance),
  3. it drives/shifts a nearby label through its re-radiated field — the term that moves a label
     off the frequency the gate is listening on.

A metal object is a set of SHORTED loops, no capacitance: R from resistivity and conductor
cross-section, L from the loop geometry, every mutual inductance from Neumann integration rather
than a typed coefficient.

Why a sheet is meshed into parallel strips: a single perimeter loop of a 1.0 x 1.8 m panel has far
too much inductance to carry the eddy currents a sheet actually carries, where the return path runs
close to the outgoing path. Long thin loops have small enclosed area, hence small L, hence large
current. The mesh-convergence table shows where the answer settles; the effective conductor width
(`chan`) is the one assumption the calibration pins down — a label's Q and resonance measured
against real metal, which is a NanoVNA measurement.

Coupling matrices are frequency-independent, so they are computed ONCE per scenario and reused
across the sweep (computing them per frequency cost billions of operations and had to be killed).

Run:  .venv/bin/python sim/metal_env.py
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from rf_gate import (MU0, F0, W0, TX, RX, I_TX, A_LABEL, L_LABEL, Q_LABEL, R_LABEL, C_LABEL,
                     N_HAT, PED_HALF_Y, GATE_W, B_segments, B_dipole)

RHO_STEEL = 1.4e-7      # ohm.m
RHO_ALU = 2.65e-8       # ohm.m


def seg_elements(segs, n=120):
    """Midpoint elements of a segment list, for numerical Neumann integration."""
    P, D = [], []
    for A, B in segs:
        A, B = np.asarray(A, float), np.asarray(B, float)
        ts = (np.arange(n) + 0.5) / n
        P.append(A[None, :] + ts[:, None] * (B - A)[None, :])
        D.append(np.tile((B - A) / n, (n, 1)))
    return np.vstack(P), np.vstack(D)


def neumann_M(segs_a, segs_b, n=120):
    """Mutual inductance (H) between two wire loops: mu0/4pi * sum dl.dl'/r."""
    Pa, Da = seg_elements(segs_a, n)
    Pb, Db = seg_elements(segs_b, n)
    R = Pa[:, None, :] - Pb[None, :, :]
    r = np.linalg.norm(R, axis=2)
    return MU0 / (4 * np.pi) * np.sum((Da @ Db.T) / np.maximum(r, 1e-9))


def loop_self_L(w, h, b=0.001):
    """Self-inductance of a rectangular loop via the equal-area circle, wire radius b."""
    a = np.sqrt(w * h / np.pi)
    return MU0 * a * (np.log(8 * a / b) - 2)


def corners_loop(c):
    return [(np.asarray(c[i], float), np.asarray(c[(i + 1) % 4], float)) for i in range(4)]


def metal_panel_strips(x, y0, z0, height, width, strips, rho, thick, b_wire=0.001, chan=8.0):
    """A flat metal panel as `strips` parallel long-thin shorted loops at plane x.

    ASSUMPTION: effective conductor cross-section = thick * (perimeter / chan).  A real sheet
    distributes current over its full width; `chan` stands in for that and is what calibration fixes.
    """
    w = width / strips
    out = []
    for i in range(strips):
        yy = y0 + (i + 0.5) * w
        segs = corners_loop([(x, yy - w / 2, z0), (x, yy + w / 2, z0),
                             (x, yy + w / 2, z0 + height), (x, yy - w / 2, z0 + height)])
        per = 2 * (height + w)
        out.append(dict(segs=segs, L=loop_self_L(w, height, b_wire),
                        R=rho * per / (thick * per / chan), label=f"strip {i+1}/{strips}"))
    return out


def metal_square(center, side, plane, rho, thick, b_wire=0.0005, chan=8.0):
    """A small metal object (foil, can wall) as one shorted loop."""
    x, y, z = center
    h = side / 2
    if plane == "yz":
        c = [(x, y - h, z - h), (x, y + h, z - h), (x, y + h, z + h), (x, y - h, z + h)]
    else:
        c = [(x - h, y, z - h), (x + h, y, z - h), (x + h, y, z + h), (x - h, y, z + h)]
    segs = corners_loop(c)
    per = 4 * side
    return [dict(segs=segs, L=loop_self_L(side, side, b_wire),
                 R=rho * per / (thick * per / chan), label="small metal object")]


# ------------------------------------------------------------------ couplings (frequency-free)
def couplings(pos, metals):
    """Every coupling this scenario needs, computed once: (M_tx, M_rx, full M matrix)."""
    pos = np.asarray(pos, float)
    nl, nm = len(pos), len(metals)
    n = nl + nm
    Mt = np.zeros(n, complex)
    Mt[:nl] = [(B_segments(p[None, :], TX, I_TX)[0] @ N_HAT) * A_LABEL / I_TX for p in pos]
    if nm:
        Mt[nl:] = [neumann_M(TX, m["segs"]) for m in metals]
    Mr = np.array([(B_segments(p[None, :], RX, I_TX)[0] @ N_HAT) * A_LABEL / I_TX for p in pos])
    Mc = np.zeros((n, n))
    if nm:
        Mlm = np.zeros((nl, nm))
        for j, m in enumerate(metals):
            B = B_segments(pos, m["segs"], 1.0)               # the metal's field per amp
            Mlm[:, j] = (B @ N_HAT) * A_LABEL
        Mc[:nl, nl:] = Mlm
        Mc[nl:, :nl] = Mlm.T
        for i in range(nm):
            for j in range(i + 1, nm):
                Mc[nl + i, nl + j] = Mc[nl + j, nl + i] = neumann_M(metals[i]["segs"],
                                                                    metals[j]["segs"])
    return Mt, Mr, Mc


def solve_from(Mt, Mc, metals, nl, f):
    """One frequency: build the branch impedances and solve for every current."""
    w = 2 * np.pi * f
    n = len(Mt)
    Z = np.zeros((n, n), complex)
    for i in range(nl):
        Z[i, i] = R_LABEL + 1j * (w * L_LABEL - 1 / (w * C_LABEL))
    for k, m in enumerate(metals):
        Z[nl + k, nl + k] = m["R"] + 1j * w * m["L"]
    Z = Z + 1j * w * Mc
    I = np.linalg.solve(Z, -1j * w * Mt * I_TX)
    return I[:nl], I[nl:]


def rx_parts(pos, metals, f):
    """What the RX coil actually sees, separated: the labels' contribution and the metal's.

    A gate rejects a static baseline; what it needs is the *label's* contribution to stand out
    against the metal's.  So both terms belong in the answer, not just the label's.
    """
    pos = np.asarray(pos, float)
    Mt, Mrx, Mc = couplings(pos, metals)
    nl = len(pos)
    Il, Im = solve_from(Mt, Mc, metals, nl, f)
    w = 2 * np.pi * f
    V_lab = np.sum(1j * w * Mrx * Il)
    V_met = complex(0)
    if len(metals):
        Mrm = np.array([neumann_M(RX, m["segs"]) for m in metals])
        V_met = np.sum(1j * w * Mrm * Im)
    return V_lab, V_met


def solve(pos, metals, f):
    Mt, Mr, Mc = couplings(pos, metals)
    return solve_from(Mt, Mc, metals, len(np.asarray(pos, float)), f)


def rx_signal(pos, metals, freqs):
    Mt, Mr, Mc = couplings(pos, metals)
    nl = len(np.asarray(pos, float))
    out = []
    for f in freqs:
        Il, _ = solve_from(Mt, Mc, metals, nl, f)
        out.append(abs(np.sum(1j * 2 * np.pi * f * Mr * Il)))
    return np.array(out)


def label_loading(pos, metals, f):
    """Reflected resistance and inductance the metals impose on a label (analytic cross-check)."""
    w = 2 * np.pi * f
    pos = np.asarray(pos, float)
    dR = dL = 0.0
    for m in metals:
        M = (B_segments(pos, m["segs"], 1.0)[0] @ N_HAT) * A_LABEL
        den = m["R"]**2 + (w * m["L"])**2
        dR += (w * M)**2 * m["R"] / den
        dL += -(w * M)**2 * m["L"] / den
    return dR, dL


def field_map(pos, metals, currents, lab_currents, xs, ys, z=0.5, mask_r=0.01):
    X, Y = np.meshgrid(xs, ys)
    pts = np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, z)])
    B = B_segments(pts, TX, I_TX).astype(complex)
    for p, I in zip(np.asarray(pos, float), lab_currents):
        B = B + B_dipole(pts, p, N_HAT * A_LABEL * I)
    for m, I in zip(metals, currents):
        if abs(I):
            B = B + B_segments(pts, m["segs"], I)
    near = np.zeros(len(pts), bool)
    for p in np.asarray(pos, float):
        near |= np.linalg.norm(pts - p, axis=1) < mask_r
    for m in metals:                                   # never evaluate on top of a wire
        for A, Bp in m["segs"]:
            AB = Bp - A
            t = np.clip(((pts - A) @ AB) / (AB @ AB), 0, 1)
            near |= np.linalg.norm(pts - (A + t[:, None] * AB), axis=1) < 0.006
    mag = np.linalg.norm(B, axis=1)
    mag[near] = np.nan
    return X, Y, mag.reshape(X.shape)


# ------------------------------------------------------------------ scenarios and output
def main():
    lab = [[0.0, 0.0, 0.5]]
    shelf = metal_panel_strips(x=+1.30, y0=-0.50, z0=0.0, height=1.80, width=1.00,
                               strips=6, rho=RHO_STEEL, thick=0.001)
    foil = metal_square(center=(0.03, 0.0, 0.5), side=0.06, plane="yz", rho=RHO_ALU, thick=1e-4)

    V0, _ = rx_parts(lab, [], F0)

    print("\n=== does the sheet answer settle with mesh density? (metal background at the RX) ===")
    print(f"  {'strips':>7s} {'metal L/strip':>14s} {'metal background':>17s}")
    for ns in (2, 4, 8, 16, 32):
        sh = metal_panel_strips(x=+1.05, y0=-0.50, z0=0.0, height=1.80, width=1.00,
                                strips=ns, rho=RHO_STEEL, thick=0.001)
        _, vm = rx_parts(lab, sh, F0)
        print(f"  {ns:7d} {sh[0]['L']*1e6:11.2f} uH {20*np.log10(abs(vm)/abs(V0)):14.2f} dB")

    scenarios = [("no metal", []),
                 ("steel shelf, 30 cm outboard",
                  metal_panel_strips(x=+1.05, y0=-0.50, z0=0.0, height=1.80, width=1.00,
                                     strips=8, rho=RHO_STEEL, thick=0.001)),
                 ("alu sheet 5 mm behind the label",
                  metal_square(center=(0.005, 0.0, 0.5), side=0.15, plane="yz",
                               rho=RHO_ALU, thick=2e-5)),
                 ("alu foil 3 cm from the label", foil)]

    freqs = np.linspace(7.9e6, 8.5e6, 600)
    base_curve = rx_signal(lab, [], freqs)
    V0, _ = rx_parts(lab, [], F0)

    print("\n=== scenarios: the label's own signal against the metal's background ===")
    print(f"  {'scenario':32s} {'peak f':>10s} {'label':>9s} {'metal bg':>10s} {'margin':>9s}")
    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    rows = []
    for name, metals in scenarios:
        curve = rx_signal(lab, metals, freqs)
        V_lab, V_met = rx_parts(lab, metals, F0)
        lab_db = 20 * np.log10(abs(V_lab) / abs(V0))
        met_db = 20 * np.log10(abs(V_met) / abs(V0)) if abs(V_met) else float("-inf")
        margin = 20 * np.log10(abs(V_lab) / abs(V_met)) if abs(V_met) else float("inf")
        print(f"  {name:32s} {freqs[np.argmax(curve)]/1e6:7.3f} MHz {lab_db:6.2f} dB "
              f"{met_db:7.2f} dB {margin:6.2f} dB")
        rows.append((name, lab_db, met_db))
        ax.plot(freqs / 1e6, 20 * np.log10(curve / base_curve.max()), lw=1.7, label=name)
    ax.axvline(F0 / 1e6, color="k", ls=":", lw=0.9, label="8.200 MHz")
    ax.set_xlabel("frequency (MHz)")
    ax.set_ylabel("label signal at the RX coil (dB, no-metal peak = 0)")
    ax.set_title("Metal near an RF EAS gate: the label's own signal\n"
                 "metal as shorted loops, couplings by Neumann integration, sheet meshed into strips")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig("renders/fig3_metal.png", dpi=130)

    figb, axb = plt.subplots(figsize=(8.4, 4.0))
    idx = np.arange(len(rows))
    axb.bar(idx - 0.2, [r[1] for r in rows], 0.4, label="label's signal")
    axb.bar(idx + 0.2, [r[2] for r in rows], 0.4, label="metal's background")
    axb.set_xticks(idx)
    axb.set_xticklabels([r[0].replace(", ", "\n") for r in rows], fontsize=8)
    axb.axhline(0, color="k", lw=0.8)
    axb.set_ylabel("dB, relative to the label with no metal")
    axb.set_title("what the gate has to see through: the label's signal vs the metal's")
    axb.grid(alpha=0.3, axis="y")
    axb.legend(fontsize=8)
    figb.tight_layout()
    figb.savefig("renders/fig5_margin.png", dpi=130)

    Il, Im = solve(lab, shelf, F0)
    xs, ys = np.linspace(-1.6, 1.6, 170), np.linspace(-0.7, 0.7, 90)
    X, Y, Bmag = field_map(lab, shelf, Im, Il, xs, ys)
    print(f"\npeak |B| in the plane: {np.nanmax(Bmag)*1e6:.1f} uT "
          f"(holes: labels within 1 cm, metal wires within 6 mm)")
    fig2, ax2 = plt.subplots(figsize=(8.4, 4.4))
    cs = ax2.contourf(X, Y, Bmag * 1e6, levels=24, cmap="inferno")
    for x0, nm in ((-GATE_W, "TX"), (GATE_W, "RX")):
        ax2.plot([x0, x0], [-PED_HALF_Y, PED_HALF_Y], color="cyan", lw=4, alpha=0.9)
        ax2.annotate(nm, (x0, 0.60), color="cyan", fontsize=8, ha="center")
    ax2.plot(+1.30, 0.0, "s", ms=11, mfc="none", mec="deepskyblue", mew=1.6)
    ax2.annotate("steel shelf (6 strips)", (1.30, -0.42), color="deepskyblue", fontsize=8, ha="center")
    ax2.plot(0.0, 0.0, "o", ms=9, mfc="none", mec="lime", mew=1.6)
    ax2.annotate("label", (0.0, 0.14), color="lime", fontsize=8, ha="center")
    fig2.colorbar(cs, ax=ax2, label="|B| (uT) at mid-height (z = 0.5 m)")
    ax2.set_xlabel("x - across the gate (m)")
    ax2.set_ylabel("y - travel direction (m)")
    ax2.set_title("the cloud with metal present: field absorbed and pushed by the shelf")
    fig2.tight_layout()
    fig2.savefig("renders/fig4_metal_cloud.png", dpi=130)
    print("wrote renders/fig3_metal.png, renders/fig4_metal_cloud.png")


if __name__ == "__main__":
    main()
