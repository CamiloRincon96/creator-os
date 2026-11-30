"""Stage 4: versions of the voice so the creator can choose by ear.
Usage:
  python3 production/tools/voice.py <piece> [--cut N]
      "local" version: cleans each take (peaks, bass, noise), matches the tone between takes and levels phrase by phrase.
      Also leaves voice/cut-vN-to-enhance.wav, which is what gets uploaded to an external enhancer.
  python3 production/tools/voice.py <piece> --external <name> <file.wav> [--cut N]
      Brings in what an external enhancer returned (ElevenLabs, Adobe Podcast, CapCut), levels it the same way and builds its video.

Each version is saved as voice/cut-vN-voice-<name>.wav and .mp4 (the same picture as the cut) and is measured with listen.py.
Leveling phrase by phrase is what corrects the mic having been closer or farther."""
import system

system.prepare(venv=True, args=1)

import os, sys
import numpy as np
import soundfile as sf
from common import FPS, RNNOISE, bands, ff, load, loudness, piece, read
from listen import latest_cut, listen, report

if len(sys.argv) < 2:
    sys.exit(__doc__)
P = piece(sys.argv[1])
n = int(sys.argv[sys.argv.index("--cut") + 1]) if "--cut" in sys.argv else None
cut_map = latest_cut(P, n)
N = cut_map["version"]
data = load(f"{P}/work/phrases.json")
TARGET, MAXIMUM = -16.0, 8.0  # LUFS per phrase; how far a phrase may move relative to its take
os.makedirs(f"{P}/voice/takes", exist_ok=True)


# How much of each phrase's difference from the median gets corrected. 1.0 left every phrase at exactly the same volume
# (0.17 LU between phrases against 1.37 in the raw take), and that is the "monotone" voice the creator already rejected
# ("Don't flatten the voice", LESSONS stage 4); with 0.5 half of its natural variation stays and the big jumps get fixed.
# Nov 29, 2026. Change it in cut.json with "level": 0.5.
PARTIAL = 0.5


def level_phrases(x, sr, phrases, t0=lambda f: f["voice_start"], t1=lambda f: f["voice_end"]):
    """Brings each phrase toward the same loudness (only part of the difference, PARTIAL), with the change spread over
    the silences."""
    # a phrase with no length (end before start in the map) gave NaN and muted the whole track (Nov 29, 2026): it is
    # measured over at least 0.2 s and an invalid measurement takes the median of the others
    g = [TARGET - loudness(x[int(t0(f) * sr):max(int(t1(f) * sr), int(t0(f) * sr) + int(0.2 * sr))], sr) for f in phrases]
    valid = [v for v in g if np.isfinite(v)]
    med = float(np.median(valid)) if valid else 0.0
    g = [v if np.isfinite(v) else med for v in g]
    g = [float(np.clip(v, med - MAXIMUM, med + MAXIMUM)) for v in g]
    partial = load(f"{P}/cut.json").get("level", PARTIAL) if os.path.exists(f"{P}/cut.json") else PARTIAL
    g = [med + (v - med) * partial for v in g]
    curve = np.full(len(x), med)
    edges = [0] + [int((t1(a) + t0(b)) / 2 * sr) for a, b in zip(phrases, phrases[1:])] + [len(x)]
    for v, a, b in zip(g, edges, edges[1:]):
        curve[a:b] = v
    k = int(0.08 * sr)
    curve = np.convolve(np.pad(curve, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    return x * 10 ** (curve / 20), [round(v, 1) for v in g]


def even_gaps(x, sr, phrases, margin=0.04, excess=6.0):
    """Lowers the noise between phrases that sounds louder than the others' (one take's wind, another place) down to
    the median, with 15 ms fades: so it sounds like a single conversation. Nov 27, 2026: the gaps of a windy take sat at
    −32 dB against −45 for the other takes and the creator heard "really weird jumps". "even_gaps": false turns it off."""
    if os.path.exists(f"{P}/cut.json") and not load(f"{P}/cut.json").get("even_gaps", True):
        return x, 0
    gaps = []
    for a, b in zip(phrases, phrases[1:]):
        i, j = int((a["end"] + margin) * sr), int((b["start"] - margin) * sr)
        if j - i > int(0.06 * sr):
            gaps.append((i, j, 20 * np.log10(np.sqrt(np.mean(x[i:j] ** 2)) + 1e-9)))
    if len(gaps) < 3:
        return x, 0
    med = float(np.median([h[2] for h in gaps]))
    y, n, fd = x.copy(), 0, int(0.015 * sr)
    for i, j, gap_level in gaps:
        if gap_level > med + excess:
            g = np.ones(j - i) * 10 ** ((med - gap_level) / 20)
            k = min(fd, (j - i) // 2)
            g[:k] = np.linspace(1, g[k], k); g[-k:] = np.linspace(g[-k - 1], 1, k)
            y[i:j] *= g
            n += 1
    return y, n


def build(name, x, sr):
    """Saves the version, limits it and builds its video with the cut's picture."""
    x, n = even_gaps(x, sr, cut_map["phrases"])
    if n:
        print(f"{name}: {n} gaps between phrases lowered to the noise of the other takes")
    tmp, wav, mp4 = f"{P}/voice/_tmp.wav", f"{P}/voice/cut-v{N}-voice-{name}.wav", f"{P}/voice/cut-v{N}-voice-{name}.mp4"
    sf.write(tmp, x, sr, subtype="PCM_24")
    ff("-i", tmp, "-af", "alimiter=limit=-1.5dB:level=false:attack=3:release=60", "-c:a", "pcm_s24le", wav)
    os.remove(tmp)
    ff("-i", f"{P}/voice/cut-v{N}.mp4", "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", mp4)
    y, _ = read(wav)
    report(name, listen(y, sr, cut_map))


def stretch(seg, sr, v):
    """Speeds a piece up v times without changing the timbre (ffmpeg's atempo, the same one cut.py uses)."""
    a, b = f"{P}/voice/_str_a.wav", f"{P}/voice/_str_b.wav"
    sf.write(a, seg, sr, subtype="PCM_24")
    ff("-i", a, "-af", f"atempo={v}", "-c:a", "pcm_s24le", b)
    y, _ = read(b)
    os.remove(a); os.remove(b)
    return y


def splice(track_of):
    """Joins the cut taking the audio of each take, the same way cut.py does: the silence before each segment, its
    pieces (what Silero heard as voice) and the speed of each piece (even pace), with short fades at every join.
    If the audio didn't follow the same map as the video, the voice would drift (16 Nov 2026: the cut lasted 54 s and
    this track came out at 93 s, because it only knew the whole segments)."""
    parts = []
    for s in cut_map["segments"]:
        x, sr = track_of[s["take"]]
        if s.get("pause_before", 0):
            parts.append(np.zeros(int(round(s["pause_before"] / FPS * sr))))
        pieces = s.get("pieces") or [[s["in"], s["out"]]]
        spd = s.get("speeds") or [1.0] * len(pieces)
        for (q0, q1), v in zip(pieces, spd):
            seg = x[int(q0 / FPS * sr):int(q1 / FPS * sr)].copy()
            if v != 1.0:
                seg = stretch(seg, sr, v)
            length = int(round(int(round((q1 - q0) / v)) / FPS * sr))  # the same frames as the video
            seg = np.pad(seg, (0, max(0, length - len(seg))))[:length]
            f = int((0.012 if len(pieces) == 1 else 0.006) * sr)
            seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
            parts.append(seg)
    x = np.concatenate(parts)
    # the cut's filled tail (cut.py completes the air at the end with the last frame held): the voice too
    length = int(round(cut_map["duration"] / FPS * sr))
    return np.pad(x, (0, max(0, length - len(x))))[:length], sr


if "--external" in sys.argv:
    i = sys.argv.index("--external")
    name, file = sys.argv[i + 1], sys.argv[i + 2]
    tmp = f"{P}/voice/_ext.wav"
    ff("-i", file, "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s24le", tmp)
    x, sr = read(tmp); os.remove(tmp)
    # some services return the audio shifted by a few milliseconds: align it against what was uploaded
    ref_path = f"{P}/voice/cut-v{N}-to-enhance.wav"
    if os.path.exists(ref_path):
        from scipy import signal as _sig
        ref, _ = read(ref_path)
        seg = slice(int(1 * sr), int(min(len(ref), len(x)) / sr * 0.5 * sr))
        lag = int(np.argmax(_sig.correlate(x[seg], ref[seg], mode="full", method="fft")) - (len(ref[seg]) - 1))
        print(f"{name}: offset against the cut {lag / sr * 1000:.1f} ms" + (" (corrected)" if abs(lag) > sr * 0.002 else ""))
        if lag > sr * 0.002:
            x = x[lag:]
        elif lag < -sr * 0.002:
            x = np.concatenate([np.zeros(-lag), x])
    length = int(cut_map["duration"] / FPS * sr)
    x = np.pad(x, (0, max(0, length - len(x))))[:length]
    x, _ = level_phrases(x, sr, cut_map["phrases"], lambda f: f["start"], lambda f: f["end"])
    build(name, x, sr)
    sys.exit()

used = sorted({s["take"] for s in cut_map["segments"]})
in_cut = {fid for s in cut_map["segments"] for fid in s["phrases"]}
phrases_of = {t: [f for f in data["phrases"] if f["take"] == t and f["id"] in in_cut] for t in used}
noise = {t["id"]: t["noise_dB"] for t in data["takes"]}
WIND = set(load(f"{P}/cut.json").get("wind", [])) if os.path.exists(f"{P}/cut.json") else set()

# 1. clean each take: clipped peaks, bass, noise (more of the clean signal mixed in if the take is noisy)
clean, balance = {}, {}
for t in used:
    src, out = f"{P}/work/audio/{t}.wav", f"{P}/voice/takes/{t}-clean.wav"
    mix = 0.8 if noise[t] > -32 else 0.65
    # "wind" in cut.json: lows cut at 140 Hz and the full cleanup (on one reel a windy take went from −27 to −53 dB
    # between phrases without lowering the voice)
    high_pass = "highpass=f=140:p=2,highpass=f=140:p=2" if t in WIND else "highpass=f=75:p=2"
    if t in WIND:
        mix = 1.0
    # the model goes by name and ffmpeg runs in its folder: a Windows path (C:\…) would split the filter at the ":"
    ff("-i", src, "-af", f"adeclip=threshold=8,volume=-6dB,{high_pass},arnndn=m={os.path.basename(RNNOISE)}:mix={mix}",
       "-c:a", "pcm_s24le", out, cwd=os.path.dirname(RNNOISE))
    x, sr = read(out)
    clean[t] = out
    balance[t] = bands(np.concatenate([x[int(f["voice_start"] * sr):int(f["voice_end"] * sr)] for f in phrases_of[t]]), sr)

# 2. match the tone between takes: each one moves toward the median, capped at 5 dB
goal = {k: float(np.median([balance[t][k] for t in used])) for k in ("bass", "presence", "air")}
track = {}
print("tone per take (dB against 300-600 Hz) and correction:")
for t in used:
    c = {k: float(np.clip(goal[k] - balance[t][k], -5, 5)) if len(used) > 1 else 0.0 for k in goal}
    c = {k: (v if abs(v) >= 1 else 0.0) for k, v in c.items()}
    print(f"  {t}: " + ", ".join(f"{k} {balance[t][k]:+.0f} ({c[k]:+.1f})" for k in goal))
    eq = (f"equalizer=f=260:t=q:w=1:g=-2,lowshelf=f=200:g={c['bass']:.1f},equalizer=f=3500:t=q:w=0.9:g={c['presence']:.1f},"
          f"highshelf=f=7000:g={c['air']:.1f},deesser=i=0.35:m=0.5:f=0.5:s=o,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=140:knee=6:makeup=1")
    out = f"{P}/voice/takes/{t}-local.wav"
    ff("-i", clean[t], "-af", eq, "-c:a", "pcm_s24le", out)
    x, sr = read(out)
    sf.write(out, x, sr, subtype="PCM_24")
    track[t] = (x, sr)

# 3. level phrase by phrase over the assembled cut: a take's phrases carry bits that are not in the cut (repetitions,
#    false starts) and measuring there gave jumps of up to 4.3 LU on one reel (Nov 29, 2026)
x, sr = splice(track)
x, g = level_phrases(x, sr, cut_map["phrases"], lambda f: f["start"], lambda f: f["end"])
print(f"      gain per phrase (dB): {g}")
build("local", x, sr)

# the track to upload to an external enhancer: the original cut, with only the peaks repaired
raw = {}
for t in used:
    out = f"{P}/voice/takes/{t}-raw.wav"
    ff("-i", f"{P}/work/audio/{t}.wav", "-af", "adeclip=threshold=8,volume=-3dB", "-c:a", "pcm_s24le", out)
    raw[t] = read(out)
x0, sr = splice(raw)
sf.write(f"{P}/voice/cut-v{N}-to-enhance.wav", x0, sr, subtype="PCM_24")
y, _ = level_phrases(x0, sr, cut_map["phrases"], lambda f: f["start"], lambda f: f["end"])
build("original", y, sr)
print(f"\nFor an external enhancer, upload voice/cut-v{N}-to-enhance.wav and bring the result in with --external <name> <file>.")
