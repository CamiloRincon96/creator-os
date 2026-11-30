"""Adds suspense pauses to a voice that is ALREADY cut, without ever splitting a word.

    python3 production/tools/pauses.py <voice.wav> <output.wav> --at 5.6 7.6:0.1 14.9 [--length 0.15] [--json pauses.json]

("7.6:0.1" = at 7.6 s, a 0.1 s pause; without ":", the one from --length.)

For each second in --at it looks, within ±0.25 s, for a REAL silence of 0.12 s or more (everything below the voice's
floor + 6 dB) and puts the pause at its center, repeating that same silence (same background noise). If there is none,
it does NOT add the pause and says so: there the person speaks continuously and any pause sounds like a cut.

Leaves the voice with its pauses and the list [[second, length], …] (in --json and on screen) for the animation's pause
map (`PAUSES` in the piece): everything that comes after shifts by that length.

Rules that come from two mistakes on Nov 29, 2026:
  - v10: the pauses went at the transcriber's timings and split three words in the middle (the creator heard "a lot
    of cuts, even while I was saying something");
  - v11: a pause in a 60 ms gap between two words said in one breath left a "mini cut". That is why the minimum is
    0.12 s of real silence.
  - Short (0.1 to 0.22 s): the creator asked for short suspense, because people get bored too.
"""
import system

system.prepare(venv=True)

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

MINIMUM = 0.12  # s of real silence needed to stretch it
SEARCH = 0.25
MAX_LENGTH = 0.22


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("voice"); ap.add_argument("output")
    ap.add_argument("--at", nargs="+", required=True)
    ap.add_argument("--length", type=float, default=0.15)
    ap.add_argument("--json")
    a = ap.parse_args()
    x, sr = sf.read(a.voice)
    mono = x if x.ndim == 1 else x.mean(1)
    step = int(0.01 * sr)
    rms = np.array([np.sqrt((mono[i:i + step] ** 2).mean()) for i in range(0, len(mono) - step, step)])
    db = 20 * np.log10(rms + 1e-9)
    threshold = np.percentile(db, 20) + 6
    quiet = db < threshold
    length = min(a.length, MAX_LENGTH)
    pauses, warnings = [], []
    asked = sorted((float(e.split(":")[0]), min(float(e.split(":")[1]) if ":" in e else length, MAX_LENGTH)) for e in a.at)
    for t, d_t in asked:
        i0, i1 = max(0, int((t - SEARCH) * 100)), min(len(quiet), int((t + SEARCH) * 100))
        best = None
        k = i0
        while k < i1:
            if quiet[k]:
                j = k
                while j < len(quiet) and quiet[j]:
                    j += 1
                start = k
                while start > 0 and quiet[start - 1]:
                    start -= 1
                size = (j - start) / 100
                center = (start + j) / 200
                if size >= MINIMUM and (best is None or abs(center - t) < abs(best[0] - t)):
                    best = (center, size)
                k = j
            else:
                k += 1
        if best is None:
            warnings.append(f"{t:.2f} s: no real silence of {MINIMUM:g} s nearby (continuous speech): NO pause here")
            continue
        pauses.append([round(best[0], 2), d_t])
    parts, prev = [], 0
    for p, d in pauses:
        k = int(round(p * sr))
        parts.append(x[prev:k])
        parts.append(np.resize(x[k - int(0.02 * sr):k + int(0.02 * sr)], (int(round(d * sr)),) + x.shape[1:]))
        prev = k
    parts.append(x[prev:])
    sf.write(a.output, np.concatenate(parts), sr)
    for w in warnings:
        print("warning:", w)
    print(json.dumps(pauses))
    print(f"{len(pauses)} pauses, +{sum(d for _, d in pauses):.2f} s → {a.output}")
    if a.json:
        Path(a.json).write_text(json.dumps(pauses), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
