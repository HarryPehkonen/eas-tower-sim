#!/usr/bin/env python3
"""
lf-analyse.py — turn a recording from lf-record.sh into something you can look at.

    python lf-analyse.py out.wav                 # spectrum + waterfall PNG, peak table
    python lf-analyse.py out.wav --if 1000       # stage 2: measure the 1 kHz IF and its width
    python lf-analyse.py out.wav --csv log.csv   # append one row per peak, for logging over hours

The point of the tool is that a sound card is a *receiver with a log*: the numbers it
prints are relative field strength, which is what "was it worse on Tuesday" needs.
"""
import argparse, wave, pathlib, sys
import numpy as np

def load(path):
    w = wave.open(path)
    fs, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
    dt = {1: np.int8, 2: np.int16, 4: np.int32}[sw]
    a = np.frombuffer(w.readframes(n), dtype=dt).astype(np.float64)
    a = a.reshape(-1, ch).mean(axis=1)              # mono-sum the channels
    a -= a.mean()
    return a / (2 ** (sw * 8 - 1)), fs

def spectrum(a, fs, avg=8):
    """Averaged magnitude spectrum in dBFS."""
    n = 1 << int(np.log2(min(len(a), fs * 2)))       # up to 2 s, power of two
    seg = a[:n]
    parts = np.array_split(seg, avg)
    S = np.mean([np.abs(np.fft.rfft(p * np.hanning(len(p)))) / (len(p) / 2) for p in parts], axis=0)
    return np.fft.rfftfreq(len(parts[0]), 1 / fs), 20 * np.log10(S + 1e-15)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wav")
    ap.add_argument("--if", dest="if_hz", type=float, default=None,
                    help="stage 2: the expected intermediate frequency")
    ap.add_argument("--csv")
    ap.add_argument("--png")
    args = ap.parse_args()

    a, fs = load(args.wav)
    f, db = spectrum(a, fs)
    nyq = fs / 2
    print(f"{pathlib.Path(args.wav).name}: {fs} Hz, {len(a)/fs:.2f} s, "
          f"rms {20*np.log10(a.std()+1e-15):.1f} dBFS, usable band to {nyq:.0f} Hz")

    bands = ([(20, 200), (200, 2e3), (2e3, 2e4), (2e4, 5e4), (5e4, 5.6e4), (5.6e4, 6.2e4),
              (6.2e4, 9e4), (9e4, nyq)] if args.if_hz is None else
             [(0, 20), (20, 300), (800, 1200), (1200, 3000), (3000, 10000), (10000, nyq)])
    rows = []
    print("\n  band (Hz)        peak dBFS   at Hz")
    for lo, hi in bands:
        if hi > nyq:
            continue
        m = (f >= lo) & (f < hi)
        if not m.any():
            continue
        pk = db[m].max(); pf = f[m][db[m].argmax()]
        print(f"  {lo:>7.0f}-{hi:<8.0f} {pk:9.1f} {pf:9.0f}")
        rows.append((lo, hi, pk, pf))

    if args.if_hz:
        m = (f > args.if_hz - 300) & (f < args.if_hz + 300)
        pf = f[m][db[m].argmax()]
        pk = db[m].max()
        floor = np.median(db[(f > 2500) & (f < 8000)])
        print(f"\nIF {args.if_hz:.0f} Hz: peak {pk:.1f} dBFS @ {pf:.1f} Hz "
              f"(error {pf-args.if_hz:+.1f} Hz), SNR {pk-floor:.1f} dB above the 2.5-8 kHz floor")

    if args.csv:
        p = pathlib.Path(args.csv)
        new = not p.exists()
        with p.open("a") as fh:
            if new:
                fh.write("timestamp,band_lo,band_hi,peak_dbfs,peak_hz\n")
            import datetime
            ts = datetime.datetime.now().isoformat(timespec="seconds")
            for lo, hi, pk, pf in rows:
                fh.write(f"{ts},{lo:.0f},{hi:.0f},{pk:.1f},{pf:.0f}\n")
        print(f"\nappended {len(rows)} rows to {p}")

    png = args.png or str(pathlib.Path(args.wav).with_suffix(".png"))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6.4), dpi=140)
        ax1.semilogx(f[1:], db[1:], lw=0.8, color="#0b5fa5")
        ax1.set_xlabel("Hz"); ax1.set_ylabel("dBFS"); ax1.grid(alpha=.3, which="both")
        ax1.set_title("spectrum — 58 kHz AM EAS lives in the 56-62 kHz window")
        for lo, hi in ((5.6e4, 6.2e4),):
            ax1.axvspan(lo, hi, color="#b3261e", alpha=.12)
        # waterfall
        n = 1 << int(np.log2(min(len(a), fs * 2)))
        hop = n // 8
        frames = [a[i:i + n] for i in range(0, max(1, len(a) - n), hop)][:200]
        W = np.array([20 * np.log10(np.abs(np.fft.rfft(fr * np.hanning(len(fr)))) + 1e-12)
                      for fr in frames])
        ff = np.fft.rfftfreq(n, 1 / fs)
        keep = ff <= (nyq * 0.98)
        im = ax2.imshow(W[:, keep].T, aspect="auto", origin="lower", cmap="inferno",
                        extent=[0, len(frames), ff[keep][0], ff[keep][-1]])
        ax2.set_xlabel("time (frames)"); ax2.set_ylabel("Hz")
        ax2.set_title("waterfall — a pulsing tower shows as vertical stripes")
        fig.colorbar(im, ax=ax2, label="dBFS")
        fig.tight_layout(); fig.savefig(png, facecolor="white")
        print(f"wrote {png}")
    except ImportError:
        print("(no matplotlib here — skipping the plot)")

if __name__ == "__main__":
    main()
