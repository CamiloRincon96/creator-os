"""Stage 3: hears the cut piece by piece to catch what the transcriber "cleans up" (repetitions and false starts).
Usage: python3 production/tools/hear_pieces.py <piece> [vN]

With long phrases, Whisper merges repetitions: "A single… a single block" or "However… however" come out written
only once, and cut.py's word-by-word check doesn't see them. On one reel (Nov 28, 2026) the creator caught them by ear,
not Claude. Here every piece of the cut (what plays continuously from a take) is split at its 0.1 s silences and each
bit is transcribed on its own, with no context: if something was said twice, it comes out twice.

Prints, per piece, at which second of the cut it plays, where it comes from in the take and what is heard in each bit,
and leaves it in voice/hearing-vN.txt (the stage 3 lock requires it). Whatever repeats, is left over or comes out empty
(a mumble) is fixed in cut.json (voice_start with fixed, remove, new_segment, out_max), then cut and hear again.
"""
import system

system.prepare(venv=True, args=1)

import glob, json, os, re, sys
import numpy as np
import soundfile as sf
from scipy import signal as ss
from common import FPS, MODELS, load, piece

if len(sys.argv) < 2:
    sys.exit(__doc__)
P = piece(sys.argv[1])
if len(sys.argv) > 2:
    version = sys.argv[2]
else:
    vs = sorted(glob.glob(f"{P}/voice/cut-v*.json"), key=lambda f: int(re.search(r"v(\d+)\.json$", f).group(1)))
    if not vs:
        sys.exit(f"There is no voice/cut-vN.json yet: python3 production/tools/cut.py {sys.argv[1]}")
    version = re.search(r"(v\d+)\.json$", vs[-1]).group(1)
cut_map = json.load(open(f"{P}/voice/cut-{version}.json", encoding="utf-8"))
# the piece's language, as cut.py's word check uses it ("language" in cut.json; without it, Whisper detects it)
language = load(f"{P}/cut.json").get("language") if os.path.exists(f"{P}/cut.json") else None

from faster_whisper import WhisperModel
from faster_whisper.vad import VadOptions, get_speech_timestamps

model = WhisperModel("large-v3", device="cpu", compute_type="int8", download_root=MODELS)
audios = {}
out = open(f"{P}/voice/hearing-{version}.txt", "w", encoding="utf-8")


def say(text):
    print(text, flush=True)
    out.write(text + "\n")


say(f"Hearing of cut {version}, piece by piece (\"|\" separates bits; whatever repeats or comes out empty gets checked):")
for s in cut_map["segments"]:
    take = s["take"]
    if take not in audios:
        audios[take] = sf.read(f"{P}/work/audio/{take}.wav", dtype="float32")
    x, sr = audios[take]
    if x.ndim > 1:
        x = x.mean(1)
    cursor = (s["start"] + s.get("pause_before", 0)) / FPS
    for (q0, q1), speed in zip(s["pieces"], s["speeds"]):
        a, b = q0 / FPS, q1 / FPS
        y = ss.resample_poly(x[int(a * sr):int(b * sr)], 16000, sr).astype(np.float32)
        parts = get_speech_timestamps(y, VadOptions(threshold=0.35, min_silence_duration_ms=100, speech_pad_ms=50, min_speech_duration_ms=60))
        texts = []
        for t in parts:
            segs, _ = model.transcribe(y[t["start"]:t["end"]], language=language, vad_filter=False,
                                       condition_on_previous_text=False, without_timestamps=True)
            texts.append(f"[{a + t['start'] / 16000:.2f}] " + " ".join(g.text.strip() for g in segs))
        say(f"  cut {cursor:6.2f} s · {take} {a:7.2f}-{b:7.2f}: " + (" | ".join(texts) or "(no voice: a mumble?)"))
        cursor += (q1 - q0) / FPS / speed
out.close()
print(f"Saved in {P}/voice/hearing-{version}.txt")
