"""How what the person says sounds, phrase by phrase: where it goes flat, where it is rushed and where a pause is missing.

    python3 production/tools/intonation.py <piece> [--version N] [--voice <wav>]

Claude can't hear: this measures it. Per phrase of the cut (voice/cut-vN.json), on the cut's original voice:
  - the pitch (F0) and how much it moves, in semitones (from 10 to 90 %): below 3 it sounds flat, "too straight";
  - the speed in words per second, not counting silences: above 4.2 it is rushed;
  - the pause at each comma and each period (what is heard after the word), and the pause before a fact or a turn;
  - which word stands out (the highest and loudest) and whether it is the one that matters;
  - the flat stretches: 7 or more words in a row at almost the same pitch.

Leaves voice/intonation-vN.md (table and suggested fixes) and voice/intonation-vN.json. The fixes are editing ones, free:
a pause in the cut (`breathers` in cut.json), slowing a phrase down a little (`pace`), a sound hit under the fact; or,
if that isn't enough, a phrase to record again with its direction (which word to lift, where to stop).

Born on Nov 29, 2026: the creator noticed parts spoken "too straight", where extra punctuation was missing, and asked
for better intonation to make it more intriguing and keep people watching.
"""
import system

system.prepare(venv=True)

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

SR = 16000
HOP = 160  # 10 ms
WINDOW = 640  # 40 ms
FLAT_ST = 3.0
RUSHED = 4.2
PAUSE_PERIOD = 0.30
PAUSE_COMMA = 0.14
# words that open a turn or a fact: a breath before them helps (add the ones of the language you speak)
TURNS = {"but", "however", "without", "literally", "nobody", "never", "only", "zero", "free", "most", "because", "truth",
         "actually", "until", "nothing", "failure", "unexplainable", "awkward"}


def read_audio(wav):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def pitch(x):
    """F0 per frame (10 ms) with FFT-normalized autocorrelation; 0 where there is no voice."""
    n = 1 + max(0, (len(x) - WINDOW) // HOP)
    idx = np.arange(WINDOW)[None, :] + HOP * np.arange(n)[:, None]
    frames = x[idx] * np.hanning(WINDOW)[None, :]
    energy = np.sqrt((frames ** 2).mean(1))
    spectrum = np.fft.rfft(frames, 2 * WINDOW)
    ac = np.fft.irfft(np.abs(spectrum) ** 2)[:, :WINDOW]
    ac = ac / np.maximum(ac[:, :1], 1e-9)
    lo, hi = SR // 350, SR // 70
    k = lo + np.argmax(ac[:, lo:hi], axis=1)
    clarity = ac[np.arange(n), k]
    f0 = SR / k
    threshold = max(1e-4, np.percentile(energy, 35))
    f0[(clarity < 0.45) | (energy < threshold)] = 0
    return f0, energy


def st(f):
    return 12 * np.log2(f / 100.0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("piece"); ap.add_argument("--version", type=int); ap.add_argument("--voice")
    a = ap.parse_args()
    P = Path(a.piece).resolve()
    cuts = sorted((P / "voice").glob("cut-v*.json"), key=lambda p: int(re.search(r"v(\d+)", p.name).group(1)))
    cut = P / "voice" / f"cut-v{a.version}.json" if a.version else (cuts[-1] if cuts else None)
    if not cut or not cut.exists():
        sys.exit("There is no voice/cut-vN.json: run cut.py first")
    v = re.search(r"v(\d+)", cut.name).group(1)
    wav = Path(a.voice) if a.voice else next((p for p in (P / "voice" / f"cut-v{v}-voice-original.wav", P / "voice" / f"cut-v{v}.mp4") if p.exists()), None)
    if not wav:
        sys.exit(f"Couldn't find the voice of cut v{v} (voice/cut-v{v}-voice-original.wav or voice/cut-v{v}.mp4)")
    data = json.loads(cut.read_text(encoding="utf-8"))
    x = read_audio(wav)
    f0, en = pitch(x)
    t_frame = (np.arange(len(f0)) * HOP + WINDOW / 2) / SR
    endb = 20 * np.log10(np.maximum(en, 1e-6))

    def span(a_, b_):
        m = (t_frame >= a_) & (t_frame < b_)
        return f0[m], endb[m]

    words = [w for ph in data["phrases"] for w in ph.get("words", [])]
    for w in words:
        f, e = span(w["start"], w["end"])
        vf = f[f > 0]
        w["st"] = float(np.median(st(vf))) if len(vf) >= 3 else None
        w["db"] = float(np.percentile(e, 90)) if len(e) else -120.0
    rows, fixes = [], []
    for i, ph in enumerate(data["phrases"]):
        ws = ph.get("words", [])
        if not ws:
            continue
        f, _ = span(ph["start"], ph["end"])
        vf = st(f[f > 0])
        pitch_range = float(np.percentile(vf, 90) - np.percentile(vf, 10)) if len(vf) > 10 else 0.0
        speaking = sum(w["end"] - w["start"] for w in ws)
        speed = len(ws) / max(speaking, 0.1)
        following = data["phrases"][i + 1]["start"] if i + 1 < len(data["phrases"]) else None
        end_pause = (following - ph["end"]) if following is not None else None
        warnings = []
        if pitch_range < FLAT_ST:
            warnings.append(f"flat ({pitch_range:.1f} semitones)")
        if speed > RUSHED:
            warnings.append(f"rushed ({speed:.1f} words/s)")
        # pauses at the punctuation (inside the phrase and at its end)
        for j, w in enumerate(ws):
            gap = (ws[j + 1]["start"] - w["end"]) if j + 1 < len(ws) else end_pause
            if gap is None:
                continue
            if w["t"].endswith((".", "?", "!")) and gap < PAUSE_PERIOD:
                warnings.append(f"no pause after \"{w['t']}\" ({gap:.2f} s)")
                fixes.append({"phrase": ph["id"], "type": "pause", "after": w["t"], "at": round(w["end"], 2), "add_s": round(PAUSE_PERIOD + 0.1 - max(gap, 0), 2)})
            elif w["t"].endswith(",") and gap < PAUSE_COMMA:
                warnings.append(f"no pause at the comma of \"{w['t']}\" ({gap:.2f} s)")
                fixes.append({"phrase": ph["id"], "type": "pause", "after": w["t"], "at": round(w["end"], 2), "add_s": round(PAUSE_COMMA + 0.06 - max(gap, 0), 2)})
            if j + 1 < len(ws) and ws[j + 1]["t"].lower().strip(".,¿?¡!") in TURNS and gap < 0.12:
                warnings.append(f"no breath before \"{ws[j + 1]['t']}\"")
                fixes.append({"phrase": ph["id"], "type": "pause", "before": ws[j + 1]["t"], "at": round(ws[j + 1]["start"], 2), "add_s": 0.18})
        # the word that stands out
        pitched = [w for w in ws if w["st"] is not None]
        stands_out = max(pitched, key=lambda w: w["st"] + 0.35 * w["db"])["t"] if pitched else ""
        # flat stretches of 7+ words
        run = []
        for w in ws:
            if w["st"] is not None and run and abs(w["st"] - np.median([q["st"] for q in run])) < 1.0:
                run.append(w)
            else:
                if len(run) >= 7:
                    warnings.append(f"flat stretch: \"{' '.join(q['t'] for q in run)}\"")
                run = [w] if w["st"] is not None else []
        if len(run) >= 7:
            warnings.append(f"flat stretch: \"{' '.join(q['t'] for q in run)}\"")
        if pitch_range < FLAT_ST or speed > RUSHED:
            fixes.append({"phrase": ph["id"], "type": "slow down" if speed > RUSHED else "re-record or support", "text": ph["text"],
                          "how": ("slow it to 0.92 with \"pace\" and a pause before the fact" if speed > RUSHED else
                                  "lift the pitch on the key word and drop it at the end; if not, a sound hit and the word on screen carry it")})
        rows.append({"id": ph["id"], "start": round(ph["start"], 2), "text": ph["text"], "range_st": round(pitch_range, 1), "words_s": round(speed, 1),
                     "pause_after": None if end_pause is None else round(end_pause, 2), "stands_out": stands_out, "warnings": warnings})
    total = len(rows)
    flat = sum(1 for r in rows if r["range_st"] < FLAT_ST)
    rushed = sum(1 for r in rows if r["words_s"] > RUSHED)
    no_pause = sum(1 for x_ in fixes if x_["type"] == "pause")
    md = [f"# Intonation of cut v{v}", "", f"Voice measured: `{wav.name}`. {total} phrases: {flat} flat (under {FLAT_ST:g} semitones), "
          f"{rushed} rushed (over {RUSHED:g} words/s), {no_pause} missing pauses (periods, commas and before a turn).", "",
          "Claude can't hear: this is measured. The editing fixes are free; whatever isn't enough is marked to re-record with its direction.", "",
          "| s | phrase | range (st) | words/s | pause after | stands out | warnings |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['start']} | {r['text'][:70]} | {r['range_st']} | {r['words_s']} | {r['pause_after']} | {r['stands_out']} | {'; '.join(r['warnings']) or '—'} |")
    md += ["", "## Suggested fixes", ""]
    for x_ in fixes:
        if x_["type"] == "pause":
            where = f"after \"{x_['after']}\"" if "after" in x_ else f"before \"{x_['before']}\""
            md.append(f"- {x_['phrase']} · {x_['at']} s · pause of +{x_['add_s']} s {where} (cut.json → `breathers`)")
        else:
            md.append(f"- {x_['phrase']} · {x_['type']}: \"{x_['text'][:80]}\" → {x_['how']}")
    (P / "voice" / f"intonation-v{v}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (P / "voice" / f"intonation-v{v}.json").write_text(json.dumps({"voice": wav.name, "phrases": rows, "fixes": fixes}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"intonation: {total} phrases · {flat} flat · {rushed} rushed · {no_pause} missing pauses → voice/intonation-v{v}.md")


if __name__ == "__main__":
    main()
