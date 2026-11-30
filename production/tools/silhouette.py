#!/usr/bin/env python3
"""The person's silhouette frame by frame (to put text BEHIND them or separate them from the background).

On macOS it uses Apple Vision (VNGeneratePersonSegmentationRequest, "accurate" quality, Neural Engine): ~0.06 s per
frame. Outside macOS it falls back to rembg with birefnet-portrait (~8-20 s per frame). The creator, Nov 29, 2026: "the
silhouette part is going really slow"; birefnet took ~40 min for 155 frames and Vision 9 s, with the same edge.

    python3 production/tools/silhouette.py <video> <output_dir> --from 0 --to 98 [--fps 30]

It leaves, with NNNN = the video's frame number:
  <output_dir>/NNNN.webp             the frame with its silhouette in alpha (the person, to put IN FRONT of a text);
  <output_dir>/background/NNNN.jpg   the same full frame, to use as the background instead of the video: that way the
                                     silhouette and the background are always the same frame. With <Video> as the
                                     background, every change of take left one frame out of sync and two faces showed
                                     (the creator, Nov 29, 2026: "other images of me overlapping");
  <output_dir>/silhouettes.json      the frames done (to know which ones have a silhouette);
  <output_dir>/head.json             where the head starts in each frame (in px of 1080 × 1920), to place the word
                                     behind it without it being covered.
"""
import system

system.prepare()

import argparse, json, shutil, subprocess, sys, tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
SWIFT = HERE / "silhouette" / "mask.swift"
BIN = Path.home() / ".cache" / "creator-os" / "silhouette-mask"


def compile_mask() -> Path:
    if BIN.exists() and BIN.stat().st_mtime >= SWIFT.stat().st_mtime:
        return BIN
    BIN.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["swiftc", "-O", str(SWIFT), "-o", str(BIN)], check=True)
    return BIN


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("output")
    ap.add_argument("--from", dest="start", type=int, required=True); ap.add_argument("--to", dest="end", type=int, required=True)
    ap.add_argument("--fps", type=float, default=30)
    a = ap.parse_args()
    from PIL import Image, ImageFilter
    out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        frames, masks = Path(tmp, "f"), Path(tmp, "m")
        frames.mkdir(); masks.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a.start / a.fps:.4f}", "-i", a.video, "-frames:v", str(a.end - a.start + 1),
                        "-start_number", str(a.start), str(frames / "%04d.png")], check=True)
        if system.MAC and shutil.which("swiftc"):
            subprocess.run([str(compile_mask()), str(frames), str(masks), str(a.start), str(a.end), "person"], check=True)
        else:
            from rembg import new_session, remove
            session = new_session("birefnet-portrait")
            for f in sorted(frames.iterdir()):
                remove(Image.open(f).convert("RGB"), session=session, only_mask=True).save(masks / f.name)
        done, head = [], {}
        (out / "background").mkdir(exist_ok=True)
        for f in sorted(masks.iterdir()):
            im = Image.open(frames / f.name).convert("RGB")
            im.save(out / "background" / f.name.replace(".png", ".jpg"), "JPEG", quality=90)
            m = Image.open(f).convert("L").resize(im.size).filter(ImageFilter.GaussianBlur(0.8))
            rows = [y for y in range(0, m.size[1], 4) if sum(1 for x in range(0, m.size[0], 8) if m.getpixel((x, y)) > 128) > 2]
            if rows:
                head[int(f.stem)] = round(rows[0] * 1920 / m.size[1])
            im.putalpha(m)
            im.save(out / f.name.replace(".png", ".webp"), "WEBP", quality=92, method=4)
            done.append(int(f.stem))
    previous = json.loads((out / "silhouettes.json").read_text()) if (out / "silhouettes.json").exists() else []
    (out / "silhouettes.json").write_text(json.dumps(sorted(set(previous) | set(done))))
    previous_head = json.loads((out / "head.json").read_text()) if (out / "head.json").exists() else {}
    previous_head.update({str(k): v for k, v in head.items()})
    (out / "head.json").write_text(json.dumps(previous_head))
    print(f"silhouettes: {len(done)} frames in {out}")


if __name__ == "__main__":
    sys.exit(main())
