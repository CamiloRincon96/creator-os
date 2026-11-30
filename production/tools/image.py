"""Generates or edits ONE image with Codex ($imagegen), using the creator's ChatGPT subscription: 0 credits.

    python3 production/tools/image.py <folder> <name.png> "<description>" [--from <image>] [--vertical]

  --from <image>  edits that image instead of creating a new one: same camera, light and objects, with a single change.
                  That's how a scene's states are made (tilted roof → flat roof) without anything else changing.
  --vertical      asks for 1024 × 1536 (2:3), the most vertical it gives; in Remotion it goes with objectFit: cover.

Born on Nov 29, 2026: the creator pays for ChatGPT Plus and asked whether it could be "squeezed" for the images. Codex
generates it in ~1 min and saves it in <folder>; this tool checks it's there and prints it.
What it receives (the description and the --from image) goes out to OpenAI under the creator's account: if it's a photo
of them, tell them first. Higgsfield stays for video, always with a quote.
"""
import system

system.prepare()

import argparse  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

from codex import codex  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder"); ap.add_argument("name"); ap.add_argument("description")
    ap.add_argument("--from", dest="source"); ap.add_argument("--vertical", action="store_true")
    a = ap.parse_args()
    folder = Path(a.folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / a.name
    size = "1024x1536" if a.vertical else "whatever size works best"
    if a.source:
        source = Path(a.source).resolve()
        if not source.exists():
            sys.exit(f"{source} doesn't exist")
        task = (f"$imagegen Edit the attached image ({source.name}) and save the result in this directory as {a.name} ({size}). "
                f"It must be EXACTLY the same image (same camera, framing, light, background and objects), with this one change: {a.description} "
                "Don't add anything else. No text.")
        command = [codex(), "exec", "--skip-git-repo-check", "--sandbox", "workspace-write", "-C", str(folder), task, "-i", str(source)]
    else:
        task = f"$imagegen Generate ONE image ({size}) and save it in this directory as {a.name}. {a.description}"
        command = [codex(), "exec", "--skip-git-repo-check", "--sandbox", "workspace-write", "-C", str(folder), task]
    # the text goes BEFORE -i: -i takes several images and would swallow the text (Nov 29, 2026)
    # stdin closed: if it stays open, codex exec keeps waiting for more input (Nov 29, 2026, hung for 15 min)
    r = subprocess.run(command, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    if not output.exists():
        sys.exit(f"Codex didn't leave {output}.\n{(r.stdout + r.stderr)[-1500:]}")
    print(f"image: {output}")


if __name__ == "__main__":
    main()
