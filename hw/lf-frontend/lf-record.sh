#!/usr/bin/env bash
# lf-record.sh — capture the 58 kHz EAS field with the laptop sound card.
#
#   ./lf-record.sh out.wav 10              # stage 1: direct capture, look at 58 kHz
#   ./lf-record.sh out.wav 10 59000        # stage 2: play a 59 kHz LO while recording
#
# Stage 2's LO comes from the headphone jack: the chopper mixes loop × LO and the
# difference lands at ~1 kHz, where every sound card is accurate.
set -euo pipefail

OUT="${1:?usage: lf-record.sh OUT.wav SECONDS [LO_HZ]}"
SECS="${2:-10}"
LO="${3:-}"

CARD="${CARD:-0}"            # hw:CARD,0 — 'arecord -l' prints the right one
DEV="hw:${CARD},0"
RATE="${RATE:-192000}"

# The input is pinned at +60 dB out of the box; that is why a quiet room reads as hash.
amixer -c "${CARD}" sset 'Capture' 20        >/dev/null 2>&1 || true
amixer -c "${CARD}" sset 'Internal Mic Boost' 0 >/dev/null 2>&1 || true
amixer -c "${CARD}" sset 'Headset Mic Boost' 0  >/dev/null 2>&1 || true

echo "recording ${SECS}s at ${RATE} Hz from ${DEV} -> ${OUT}"
if [ -n "${LO}" ]; then
    python3 - "$LO" "${SECS}" /tmp/lo.wav <<'PY'
import sys, wave, struct, math
f, secs, path = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
rate = 192000
n = int(rate * secs)
amp = 0.8 * 32767
with wave.open(path, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes(b"".join(struct.pack("<h", int(amp * math.sin(2 * math.pi * f * i / rate)))
                           for i in range(n)))
print(f"LO {f:.0f} Hz written to {path}")
PY
    # play it on the headphone jack while we record: full duplex, same clock
    aplay -D default /tmp/lo.wav &
    APLAY=$!
    sleep 0.4                                  # let the LO start before the capture
    arecord -D "${DEV}" -f S32_LE -r "${RATE}" -c 2 -d "${SECS}" "${OUT}"
    kill "${APLAY}" 2>/dev/null || true
    wait "${APLAY}" 2>/dev/null || true
else
    arecord -D "${DEV}" -f S32_LE -r "${RATE}" -c 2 -d "${SECS}" "${OUT}"
fi
ls -l "${OUT}"
