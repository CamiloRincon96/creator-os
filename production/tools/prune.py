"""Pruning old versions: of each kind of version only the 2 newest stay (the creator's strict rule, Dec 2, 2026:
"if it's going to be version 8, delete 6 and below"). The big cleanup (`clean.py`) waits for the FINAL; this one doesn't:
it runs on its own at every `stage.py close` and at the end of every turn (guard.py), without asking.

    python3 production/tools/prune.py <piece>           # only shows what it would delete and how much it frees
    python3 production/tools/prune.py <piece> --yes     # deletes
    python3 production/tools/prune.py --all [--yes]     # every piece of every brand

What "a kind of version" is: the files and folders in the same folder named `<name>-v<N>…`
(`output/cut-v14.mp4`, `output/cut-v14-review/`, `voice/cut-v14-local-voice.wav`, `work/effects/effects-v8/`).
For each `<name>` in each folder the two highest N stay, with everything carrying that N; of the rest the media is deleted.

Never deleted:
  - text (.md .json .py .txt .csv .aep…): the "What I saw" sections, the notes and the cuts stay as history;
  - `source/` (what the person recorded);
  - a file the piece still uses (named by one of the piece's .json files, like the approved voice or the cut in
    visual-script.json, or by the brand's Remotion code);
  - the FINAL and what was delivered (`brands/<brand>/finals/` is outside the piece).
It also prunes the Remotion copy (`brands/<brand>/reel/public/pieces/<piece>/`) and, if Montage is running, leaves files
only on the project's last 2 versions and the FINAL (notes and history stay).
"""
import system

system.prepare()

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
KEEP = 2
TEXT = {".md", ".json", ".jsonl", ".py", ".txt", ".csv", ".aep", ".tsv", ".srt", ".html", ".css", ".js", ".ts", ".tsx"}
MEDIA = re.compile(r"[\w./ -]+\.(?:mp4|mov|m4v|webm|wav|mp3|m4a|aac|flac|png|jpe?g|webp|gif|exr|tiff?)", re.I)
VERSION = re.compile(r"^(?P<fam>.+?)-v(?P<n>\d+)(?:[-_.].*)?$")
CODE = re.compile(r"[\w${}./-]*-v\d+[\w.-]*\.(?:mp4|mov|webm|wav|mp3|m4a|png|jpe?g|webp|gif)", re.I)


class InUse:
    """What the piece still uses: the files named by one of the piece's .json files and the ones named by the brand's
    Remotion code (`cut-v12.mp4`, or `${block}-v1.mp4`, which protects everything ending in `-v1.mp4`)."""

    def __init__(self, P):
        self.names, self.tails = set(), set()
        for j in [*P.glob("*.json"), *P.glob("image/*.json"), *P.glob("work/*.json")]:
            try:
                self.names.update(Path(m).name for m in MEDIA.findall(j.read_text(encoding="utf-8", errors="ignore")))
            except OSError:
                pass
        for t in (P.parent.parent / "reel/src").rglob("*.ts*"):
            try:
                text = t.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for m in CODE.findall(text):
                name = m.rsplit("/", 1)[-1]
                if "}" in name:
                    tail = name.rsplit("}", 1)[1]
                    if tail.startswith("-v"):
                        self.tails.add(tail)
                else:
                    self.names.add(name)

    def __contains__(self, name):
        return name in self.names or any(name.endswith(t) for t in self.tails)


def media(x):
    """The media files of a file or folder (text stays)."""
    fs = [x] if x.is_file() else [f for f in x.rglob("*") if f.is_file()]
    return [f for f in fs if f.suffix.lower() not in TEXT and not f.name.startswith(".")]


def plan(root, used):
    """Walks `root` and returns the media files of the versions left over."""
    leftover = []
    pending = [root]
    while pending:
        d = pending.pop()
        families, others = {}, []
        for x in sorted(d.iterdir()):
            if x.name.startswith(".") or x.is_symlink():
                continue
            name = x.name if x.is_dir() else x.stem
            m = VERSION.match(name)
            if m:
                families.setdefault(m["fam"], {}).setdefault(int(m["n"]), []).append(x)
            elif x.is_dir():
                others.append(x)
        pending += [o for o in others if o.name != "source"]
        for vs in families.values():
            for n in sorted(vs)[:-KEEP]:
                for x in vs[n]:
                    leftover += [f for f in media(x) if f.name not in used]
    return leftover


def project_of(P):
    name = P.name.split("-", 3)[-1] if P.name[:4].isdigit() else P.name
    return f"{P.parent.parent.name}-reel-{name}"


def montage(P, yes):
    """Leaves files only on the project's last 2 versions and the FINAL. If Montage is off, it does nothing."""
    pj = REPO / "montage/projects" / project_of(P) / "project.json"
    if not pj.exists() or not shutil.which("node"):
        return ""
    d = json.loads(pj.read_text(encoding="utf-8"))
    ids = [v["id"] for v in d.get("versions", [])]
    if len(ids) <= KEEP:
        return ""
    keep = ",".join(dict.fromkeys(ids[-KEEP:] + ([d["final"]] if d.get("final") else [])))
    cmd = ["node", str(REPO / "montage/cli.mjs"), "archive", project_of(P), "--keep", keep] + (["--yes"] if yes else [])
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def prune(P, yes=False, quiet=False, with_montage=True):
    """Prunes a piece. Returns (files, bytes) deleted (or that would be deleted)."""
    P = Path(P).resolve()
    used = InUse(P)
    leftover = plan(P, used)
    copy = P.parent.parent / "reel/public/pieces" / P.name
    if copy.exists():
        leftover += plan(copy, used)
    total = sum(f.lstat().st_size for f in leftover)
    if not quiet:
        print(f"{P.relative_to(REPO)}: {'deletes' if yes else 'would delete'} {len(leftover)} files of old versions, {total / 1e6:.0f} MB")
        groups = {}
        for f in leftover:
            k = str(f.relative_to(P).parts[0]) if P in f.parents else "reel/public (Remotion copy)"
            groups.setdefault(k, [0, 0])
            groups[k][0] += 1
            groups[k][1] += f.lstat().st_size
        for k, (n, b) in sorted(groups.items(), key=lambda kv: -kv[1][1]):
            print(f"  {k}/  {n} files, {b / 1e6:.0f} MB")
    if yes:
        for f in leftover:
            f.unlink(missing_ok=True)
        for d in sorted({f.parent for f in leftover}, key=lambda d: -len(d.parts)):
            while d not in (P, copy) and d.exists() and not any(d.iterdir()):
                d.rmdir()
                d = d.parent
    m = montage(P, yes) if with_montage else ""
    if m and not quiet:
        print("  Montage: " + m.splitlines()[0])
    return len(leftover), total


def pieces():
    return sorted(p.parent for p in REPO.glob("brands/*/pieces/*/STATUS.md"))


if __name__ == "__main__":
    a = sys.argv[1:]
    yes = "--yes" in a
    paths = pieces() if "--all" in a else [Path(x) for x in a if not x.startswith("--")]
    if not paths:
        sys.exit(__doc__)
    n = b = 0
    for P in paths:
        if not (Path(P) / "STATUS.md").exists():
            sys.exit(f"{P} is not a piece (it has no STATUS.md)")
        x, y = prune(P, yes)
        n, b = n + x, b + y
    if len(paths) > 1:
        print(f"\nIn total: {n} files, {b / 1e9:.1f} GB {'freed' if yes else 'to free'}.")
    if not yes:
        print("Nothing was deleted. To delete: --yes")
