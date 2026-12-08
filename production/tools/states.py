#!/usr/bin/env python3
"""Animate an approved image WITHOUT changing it: only what the scene tells moves or gets erased; the rest is its own pixels.

What the creator approved (a street scene, Dec 8, 2026: "that's what I want"). New poses asked of the AI, chained or
not, pile up errors (heads upside down, objects that vanish, the body that turns); this invents nothing.

  python3 production/tools/states.py remove <approved.png> --empty <without-them.png> --out <folder>
        --person name:x0,y0,x1,y1[:source.png]  (one per person or object, in the order they leave)
        [--zone name:x0,y0,x1,y1 …] [--protect x0,y0,x1,y1 …] [--threshold 8]
    Leaves, per person, <folder>/<name>.png: the empty image (with its light matched to the approved one) only in the
    exact place of that person and their shadow; over the approved one it fades from 0 to 1 and the person leaves. Also
    step-N-<name>.png (how it looks after each one) and masks-color.png (what each one takes), to check them BEFORE
    building the video.
    - Each person's box is a SEED: a small rectangle inside their body. From there it grows along the silhouette, so
      two people who touch don't get mixed.
    - If one person covers another who leaves later, give them their own source: the approved image without only that
      person (the one behind complete). Otherwise the one behind loses the covered bit too early.
    - --zone: how far that person's cutout may reach (their body and their shadow). Use it when masks-color.png shows
      their cutout leaking over the floor or the street (the AI image changes what's around a little).
    - --protect: what is never touched (the main figure, the card).
    - The empty image is asked for ONCE with image.py --from the approved one: "remove ONLY … and their shadows; DON'T
      change anything else".

  python3 production/tools/states.py mold <approved.png> --mold <mold.png> --out <folder>
        --piece name=#RRGGBB (one per object)  [--behind <without-them.png>] [--tolerance 90]
    THE MOST EFFICIENT (Dec 8, 2026): the exact cutout of each object, even if they touch or one covers another, without
    guessing edges. The mold is asked of Codex together with the image "without that", in the same batch: image.py
    --from the approved one, "paint ONLY <object> in flat <color>, no shadows or highlights, like a mask; DON'T change
    anything else" (one color per object: #FF0000, #00FF00, #0000FF, #FFFF00, #FF00FF, #00FFFF).
    Leaves <name>.png (the object from the approved image, to move it or make it appear) and, with --behind,
    cover-<name>.png (what is behind it, with the light matched, which also covers its edge and its shadow) and
    background.png (behind all of them). sheet.png shows each cutout in its color: look at it before building.
    - Appear: the approved image, over it each one's cover-<name>, and they fade out at their moment.
    - Move: behind.png (everything behind, with the light matched) and over it <name>.png with translate/rotate, plus
      glow-<name>.png with the same movement and mix-blend-mode: screen (its glow; --glow is how far it reaches, in
      pixels). If the object casts light, background.png leaves that glow still in its place: to move it, behind.png.

  python3 production/tools/states.py rotate <image.png> --piece x0,y0,x1,y1 --pivot x,y --out <folder>
        [--threshold 52] [--neck x0,x1] [--angles 0,5,10,14]
    Cuts out a part of the image (a head with its neck, a hand) to rotate it from a point (the base of the neck):
    <folder>/piece.png (the part, with its base blended) and without-piece.png (the background filled in behind, with
    the same grain). In the video: without-piece over the image and the piece rotated with transform-origin at the
    pivot (CSS: negative degrees = counterclockwise). test.png shows it at each angle: look at it up close before
    building.
    - --threshold: brightness that separates the piece from the background (measure it: the part in shadow must get in too).
    - --neck: columns allowed below the pivot, so bits of the shoulder don't rotate.
  python3 production/tools/states.py grid <image.png> --out <grid.png> [--step 20]
        [--point x,y …] [--zone x0,y0,x1,y1 --zoom 2]
    The image with numbered lines (in its pixels) to MEASURE before animating: where something rests, the edge and the
    center of the surface it travels along, its width on each side. What you measure goes into the motion card. Never by
    eye (the agents' card, measured by eye, ended up outside the band).

  python3 production/tools/states.py check <approved.png> --base <behind.png> --layer <piece.png>[@dx,dy][:screen] …
        --out <sheet.png> [--threshold 16] [--min 40] [--near 24] [--all] [--strict]
    Builds all the pieces over the base (the :screen ones are added as light) and compares it with the approved image,
    which is how the frame must look at rest. It marks every spot where they don't match: a hole or a bite in the cutout,
    a dark edge, a stray highlight. It only looks at the edge of each piece (--near px on each side; --all, the whole
    image) and without the overall light, which in an AI plate is never identical. sheet.png: approved | built |
    difference, and the 6 biggest at double size. Run it before animating; what it marks is fixed in the mask.
    --strict exits with an error if there are spots.

  python3 production/tools/states.py rest <piece.png> --edge x,y --edge x,y --edge x,y [--corner 26] --out <x.png>
    A resting object (a stamp, a glass) doesn't show its underside: leaves the piece cut at the measured edge (three
    points or more make a curve; --corner rounds the tips). In the video it goes under the whole piece, with the rest()
    recipe of animate.tsx.
"""
import system

system.prepare(venv=True, args=2)

import argparse, os, sys
import cv2
import numpy as np
from scipy import ndimage as nd


def load(p, alpha=False):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im is None:
        sys.exit(f"Couldn't read {p}.")
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if alpha:
        if im.shape[2] == 3:
            im = np.dstack([im, np.full(im.shape[:2], 255, im.dtype)])
        return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA).astype(float)
    return cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB).astype(float)


def save(p, rgb, alpha=None):
    im = np.asarray(rgb, float).clip(0, 255).astype(np.uint8)
    if alpha is None:
        cv2.imwrite(p, cv2.cvtColor(im, cv2.COLOR_RGB2BGR))
    else:
        a = (np.asarray(alpha, float) * 255).clip(0, 255).astype(np.uint8)
        cv2.imwrite(p, cv2.cvtColor(np.dstack([im, a]), cv2.COLOR_RGBA2BGRA))


def over(base, layer):
    """Puts an RGBA layer (0-255) over an RGB image."""
    a = layer[..., 3:4] / 255
    return base * (1 - a) + layer[..., :3] * a


def box(t):
    return tuple(int(v) for v in t.split(","))


def silhouette(a, b, zone, th):
    m = (np.abs(a - b).mean(2) > th) & zone
    m = nd.binary_closing(nd.binary_opening(m, iterations=1), iterations=3)
    lab, n = nd.label(m)
    if n:
        sz = nd.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, [i + 1 for i, s in enumerate(sz) if s >= 200])
    return nd.binary_fill_holes(m)


def grow(M, seeds):
    """Splits the silhouette M among the seeds by growing inside it (the closest one through the body wins)."""
    lab = np.zeros(M.shape, np.int16)
    for i, s in enumerate(seeds, 1):
        lab[s & M] = i
    for _ in range(600):
        changed = False
        for i in range(1, len(seeds) + 1):
            g = nd.binary_dilation(lab == i) & M & (lab == 0)
            if g.any():
                lab[g] = i
                changed = True
        if not changed:
            break
    return lab


def match_light(src, ref, away):
    """Brings the background light (low frequency) of src to that of ref, measured far from what changes."""
    w = (~nd.binary_dilation(away, iterations=25)).astype(float)
    d = ref - src
    den = nd.gaussian_filter(w, 22)[..., None] + 1e-3
    num = np.dstack([nd.gaussian_filter(d[..., c] * w, 22) for c in range(3)])
    return (src + num / den).clip(0, 255)


def remove(a):
    os.makedirs(a.out, exist_ok=True)
    A = load(a.approved)
    V = load(a.empty)
    H, W, _ = A.shape
    yy, xx = np.mgrid[0:H, 0:W]
    prot = np.zeros((H, W), bool)
    for p in a.protect:
        x0, y0, x1, y1 = box(p)
        prot |= (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    zone = ~prot
    zones = {}
    for z in a.zone:
        name, c = z.split(":")
        x0, y0, x1, y1 = box(c)
        zones[name] = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    people = []
    for p in a.person:
        parts = p.split(":")
        x0, y0, x1, y1 = box(parts[1])
        seed = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        people.append((parts[0], seed, parts[2] if len(parts) > 2 else None))
    cur = A.copy()
    vis = A.copy()
    colors = [(255, 60, 60), (60, 255, 60), (60, 120, 255), (255, 220, 40), (230, 80, 230), (60, 230, 230)]
    everything = silhouette(A, V, zone, a.threshold)
    Vc = match_light(V, A, everything)
    for j, (name, seed, source) in enumerate(people):
        left = people[j:]
        lab = grow(silhouette(cur, V, zone, a.threshold), [s for _, s, _ in left])
        if source:
            S = load(source)
            own = silhouette(cur, S, zone, a.threshold)
            sil = grow(own, [seed]) == 1
            src = match_light(S, A, sil)
            after = np.zeros((H, W), bool)  # the source already brings the ones that follow complete
        else:
            sil = lab == 1
            src = Vc
            after = np.zeros((H, W), bool)
            for i in range(2, len(left) + 1):
                after |= nd.binary_dilation(lab == i, iterations=2)
        if name in zones:
            sil &= zones[name]
        if not sil.any():
            sys.exit(f"\"{name}\": its seed doesn't fall on anything that changes between the approved and the empty image. Check the box.")
        m = nd.binary_fill_holes(nd.binary_dilation(sil, iterations=10)) & ~after & zone & zones.get(name, True)
        alpha = nd.gaussian_filter(m.astype(float), 5) * ~after * zone
        save(os.path.join(a.out, f"{name}.png"), src, alpha)
        cur = cur * (1 - alpha[..., None]) + src * alpha[..., None]
        save(os.path.join(a.out, f"step-{j + 1}-{name}.png"), cur)
        vis[m] = vis[m] * 0.5 + np.array(colors[j % len(colors)]) * 0.5
        print(f"{name}: {int(m.sum())} px")
    save(os.path.join(a.out, "masks-color.png"), vis)
    print(f"Look at {a.out}/masks-color.png and each step-N up close (shadows, traces, the protected part unchanged) before building.")


def mold(a):
    os.makedirs(a.out, exist_ok=True)
    A = load(a.approved)
    Mo = load(a.mold)
    if Mo.shape != A.shape:
        Mo = cv2.resize(Mo, (A.shape[1], A.shape[0]), interpolation=cv2.INTER_NEAREST)
    H, W, _ = A.shape
    pieces = {}
    for p in a.piece:
        name, color = p.split("=")
        c = np.array([int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], float)
        m = (np.sqrt(((Mo - c) ** 2).sum(2)) < a.tolerance) & (np.abs(Mo - A).mean(2) > 20)
        m = nd.binary_closing(nd.binary_opening(m, iterations=1), iterations=2)
        lab, n = nd.label(m)
        if n:
            sz = nd.sum(m, lab, range(1, n + 1))
            m = np.isin(lab, [i + 1 for i, v in enumerate(sz) if v >= 80])
        m = nd.binary_fill_holes(m)
        if not m.any():
            sys.exit(f"\"{name}\": I didn't find the color {color} in the mold. Check the color or raise --tolerance.")
        pieces[name] = m
        save(os.path.join(a.out, f"{name}.png"), A, nd.gaussian_filter(nd.binary_dilation(m, iterations=1).astype(float), 0.7))
        ys, xs = np.nonzero(m)
        print(f"{name}: {int(m.sum())} px, box {xs.min()},{ys.min()},{xs.max()},{ys.max()}, center {int(xs.mean())},{int(ys.mean())}")
    all_pieces = np.zeros((H, W), bool)
    for m in pieces.values():
        all_pieces |= m
    if a.behind:
        Dt = match_light(load(a.behind), A, nd.binary_dilation(all_pieces, iterations=a.glow))  # without its glow: otherwise a light stain stays where it was
        save(os.path.join(a.out, "background.png"), Dt, nd.gaussian_filter(nd.binary_dilation(all_pieces, iterations=16).astype(float), 7))
        for name, m in pieces.items():
            others = all_pieces & ~m
            al = nd.gaussian_filter(nd.binary_dilation(m, iterations=14).astype(float), 7) * (1 - nd.gaussian_filter(others.astype(float), 1))
            save(os.path.join(a.out, f"cover-{name}.png"), Dt, al)
            # Its glow (the light the object casts around it): what the approved image has on top of what's behind, near it.
            # It goes on top with mix-blend-mode: screen and travels with the object; without it, the glow stays stuck to the background.
            near = nd.gaussian_filter(nd.binary_dilation(m, iterations=a.glow).astype(float), a.glow / 3)
            light = np.clip(A - Dt, 0, 255)
            light = light * (near * (1 - nd.gaussian_filter(m.astype(float), 1)))[..., None]
            light[light.max(2) < 4] = 0
            save(os.path.join(a.out, f"glow-{name}.png"), light)
        save(os.path.join(a.out, "behind.png"), Dt)
    colors = [(255, 60, 60), (60, 255, 60), (60, 120, 255), (255, 220, 40), (230, 80, 230), (60, 230, 230)]
    vis = A * 0.45
    for i, m in enumerate(pieces.values()):
        vis[m] = vis[m] * 0.4 + np.array(colors[i % len(colors)]) * 0.6
    sheet = [vis]
    if a.behind:
        sheet.append(over(A, load(os.path.join(a.out, "background.png"), alpha=True)))
    save(os.path.join(a.out, "sheet.png"), np.hstack(sheet))
    print(f"Look at {a.out}/sheet.png: each object whole in its color and, with --behind, the background without traces.")


def rotate(a):
    os.makedirs(a.out, exist_ok=True)
    im = load(a.image)
    H, W, _ = im.shape
    yy, xx = np.mgrid[0:H, 0:W]
    g = im.mean(2)
    x0, y0, x1, y1 = box(a.piece)
    px, py = box(a.pivot)
    inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    fig = nd.binary_opening((g > a.threshold) & inside, iterations=1)
    lab, n = nd.label(fig)
    if not n:
        sys.exit("I didn't find the piece: lower --threshold or check the box.")
    fig = lab == (1 + int(np.argmax(nd.sum(fig, lab, range(1, n + 1)))))
    fig = nd.binary_fill_holes(nd.binary_closing(fig, iterations=2))
    base = py + 8
    piece = fig & (yy < base)
    if a.neck:
        c0, c1 = box(a.neck)
        piece &= ~((yy >= py - 9) & ((xx < c0) | (xx > c1)))
    alpha = nd.gaussian_filter(nd.binary_dilation(piece, iterations=1).astype(float), 0.7) * np.clip((base - yy) / 14, 0, 1)
    save(os.path.join(a.out, "piece.png"), im, alpha)
    hole = nd.binary_dilation(fig & (yy < py - 16), iterations=4) & (yy < py - 10)
    if a.neck:
        c0, c1 = box(a.neck)
        hole |= fig & (xx >= c1 - 10) & (xx <= c1) & (yy >= py - 17) & (yy < py - 6)
    known = ~nd.binary_dilation(fig, iterations=2)
    out = im.copy()
    for c in range(3):
        num = nd.gaussian_filter(im[..., c] * known, 6)
        den = nd.gaussian_filter(known.astype(float), 6) + 1e-6
        out[..., c] = np.where(hole, num / den, im[..., c])
    ref = g[y0:y1, max(0, x1):min(W, x1 + 40)]
    noise = float(np.std(ref - nd.gaussian_filter(ref, 2))) if ref.size else 0.7
    out += np.where(hole, np.random.default_rng(3).normal(0, noise, (H, W)), 0)[..., None]
    ah = nd.gaussian_filter(hole.astype(float), 1.2)
    save(os.path.join(a.out, "without-piece.png"), out, ah)
    b = over(im, load(os.path.join(a.out, "without-piece.png"), alpha=True))
    p = load(os.path.join(a.out, "piece.png"), alpha=True)
    m = 40
    r0, r1, c0_, c1_ = max(0, y0 - m), min(H, y1 + m), max(0, x0 - m), min(W, x1 + m)
    frames = []
    for ang in [float(v) for v in a.angles.split(",")]:
        M = cv2.getRotationMatrix2D((float(px), float(py)), ang, 1.0)  # positive = counterclockwise
        rot = cv2.warpAffine(p, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        c = over(b, rot.clip(0, 255))[r0:r1, c0_:c1_]
        frames.append(cv2.resize(c, (c.shape[1] * 3, c.shape[0] * 3), interpolation=cv2.INTER_LANCZOS4))
    save(os.path.join(a.out, "test.png"), np.hstack(frames))
    print(f"Look at {a.out}/test.png (the piece at each angle, up close): no stripes, no cuts, no bits that rotate too far.")


def check(a):
    """Builds all the pieces over the base and compares them with the target image: whatever doesn't match is a cutout error."""
    T = load(a.target)
    C = load(a.base)
    if C.shape != T.shape:
        C = cv2.resize(C, (T.shape[1], T.shape[0]), interpolation=cv2.INTER_AREA)
    edge = np.zeros(T.shape[:2], bool)
    for c in a.layer:
        mode = "over"
        if c.endswith(":screen"):
            c, mode = c[: -len(":screen")], "screen"
        dx = dy = 0
        if "@" in c:
            c, d = c.rsplit("@", 1)
            dx, dy = (int(v) for v in d.split(","))
        L = load(c, alpha=True)
        if L.shape[:2] != T.shape[:2]:
            L = cv2.resize(L, (T.shape[1], T.shape[0]), interpolation=cv2.INTER_AREA)
        if dx or dy:
            L = nd.shift(L, (dy, dx, 0), order=0)
        al = L[..., 3] > 25
        if mode == "over":
            edge |= nd.binary_dilation(al, iterations=a.near) & ~nd.binary_erosion(al, iterations=a.near)
        if mode == "screen":
            light = L[..., :3] * (L[..., 3:4] / 255)
            C = 255 - (255 - C) * (255 - light) / 255
        else:
            C = over(C, L)
    # The overall light (low frequency) of a plate made by the AI is never identical: that's not a cutout error.
    # A hole, a bite, a dark edge or a stray highlight is: they are sudden, local changes.
    D = C - T
    D = D - np.dstack([nd.gaussian_filter(D[..., k], 18) for k in range(3)])
    d = np.abs(D).mean(2)
    signed = D.mean(2)
    zone = edge if (a.near and edge.any() and not a.all) else np.ones(d.shape, bool)
    bad = nd.binary_opening((nd.gaussian_filter(d, 1.5) > a.threshold) & zone, iterations=1)
    lab, n = nd.label(bad)
    spots = []
    for i in range(1, n + 1):
        m = lab == i
        area = int(m.sum())
        if area < a.min:
            continue
        ys, xs = np.nonzero(m)
        s = float(signed[m].mean())
        spots.append((area, int(xs.mean()), int(ys.mean()), xs.min(), ys.min(), xs.max(), ys.max(),
                      "lighter (stain or stray highlight)" if s > 0 else "darker (hole, bite or edge)", float(d[m].mean())))
    spots.sort(key=lambda m: -m[0])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    marked = C.copy()
    for k, m in enumerate(spots[:20], 1):
        x0, y0, x1, y1 = (int(v) for v in m[3:7])
        cv2.rectangle(marked, (x0 - 6, y0 - 6), (x1 + 6, y1 + 6), (255, 40, 40), 3)
        cv2.putText(marked, str(k), (x0 - 6, max(20, y0 - 12)), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 40, 40), 3)
    heat = np.dstack([np.clip(d * 6, 0, 255)] * 3)
    sheet = [np.hstack([T, marked, heat])]
    for m in spots[:6]:
        cx, cy = m[1], m[2]
        r = 110
        y0, y1 = max(0, cy - r), min(T.shape[0], cy + r)
        x0, x1 = max(0, cx - r), min(T.shape[1], cx + r)
        pair = np.hstack([T[y0:y1, x0:x1], C[y0:y1, x0:x1]])
        pair = cv2.resize(pair, (pair.shape[1] * 2, pair.shape[0] * 2), interpolation=cv2.INTER_NEAREST)
        row = np.zeros((pair.shape[0], sheet[0].shape[1], 3))
        row[:, : pair.shape[1]] = pair
        sheet.append(row)
    save(a.out, np.vstack(sheet))
    print(f"Compared {len(a.layer)} layer(s) over the base against {a.target}"
          f"{'' if a.all else f' (on the edge of each piece, {a.near} px on each side)'}: mean difference {d[zone].mean():.2f}.")
    if not spots:
        print(f"No spots over {a.min} px. Still, look at {a.out} (target | built | difference).")
        return
    print(f"{len(spots)} spot(s) where the build doesn't match the target (the ones marked in {a.out}):")
    for k, m in enumerate(spots[:20], 1):
        print(f"  {k}. at ({m[1]},{m[2]}), {m[0]} px, {m[7]}, difference {m[8]:.0f}")
    print("At the bottom of the sheet: target | built, at double size, for the 6 biggest. Fix the mask and check again.")
    if a.strict:
        sys.exit(1)


def grid(a):
    """Draws a grid with coordinates over the image to MEASURE paths and edges (never by eye)."""
    I = load(a.image)
    h, w = I.shape[:2]
    x0, y0, x1, y1 = box(a.zone) if a.zone else (0, 0, w, h)
    z = a.zoom if a.zone else 1
    out = cv2.resize(I[y0:y1, x0:x1], ((x1 - x0) * z, (y1 - y0) * z), interpolation=cv2.INTER_NEAREST)
    step = a.step
    for x in range((x0 // step + 1) * step, x1, step):
        strong = x % (step * 5) == 0
        c = int((x - x0) * z)
        out[:, c] = out[:, c] * 0.4 + np.array([255, 60, 60] if strong else [255, 200, 0]) * 0.6
        if strong:
            cv2.putText(out, str(x), (c + 3, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 60, 60), 2)
    for y in range((y0 // step + 1) * step, y1, step):
        strong = y % (step * 5) == 0
        r = int((y - y0) * z)
        out[r, :] = out[r, :] * 0.4 + np.array([255, 60, 60] if strong else [255, 200, 0]) * 0.6
        if strong:
            cv2.putText(out, str(y), (3, r - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 60, 60), 2)
    for p in a.point:
        x, y = box(p)
        c, r = int((x - x0) * z), int((y - y0) * z)
        cv2.circle(out, (c, r), 7, (0, 255, 120), 2)
        cv2.putText(out, f"{x},{y}", (c + 9, r - 9), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 120), 2)
    save(a.out, out)
    print(f"Look at {a.out}: lines every {step} px (red every {step * 5}, with their number, in pixels of the original image)."
          " Write the points of the path in the motion card.")


def rest(a):
    """Cuts off the bottom of an object that rests on something (a stamp, a glass): resting, its underside doesn't show."""
    L = load(a.piece, alpha=True)
    h, w = L.shape[:2]
    pts = sorted(box(p) for p in a.edge)
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    xx = np.arange(w, dtype=float)
    edge = np.interp(xx, xs, ys)
    if len(pts) >= 3:
        coef = np.polyfit(xs, ys, 2)
        inside = (xx >= xs.min()) & (xx <= xs.max())
        edge[inside] = np.polyval(coef, xx[inside])
    if a.corner:
        x0, x1 = xs.min(), xs.max()
        dl = np.clip(np.minimum(xx - x0, x1 - xx), 0, None)
        r = float(a.corner)
        edge -= np.where(dl < r, r - np.sqrt(np.clip(r * r - (r - dl) ** 2, 0, None)), 0)
    yy = np.arange(h, dtype=float)[:, None]
    cut = np.clip(edge[None, :] + 0.5 - yy, 0, 1)
    out = L.copy()
    out[..., 3] = L[..., 3] * cut
    save(a.out, out[..., :3], out[..., 3] / 255)
    print(f"Done {a.out}: the piece without what lies below the edge ({len(pts)} measured points"
          f"{', corners rounded by ' + str(a.corner) + ' px' if a.corner else ''}). Verify it with \"check\".")


def main():
    ap = argparse.ArgumentParser(description="Animate an approved image without changing it.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("remove")
    q.add_argument("approved")
    q.add_argument("--empty", required=True)
    q.add_argument("--out", required=True)
    q.add_argument("--person", action="append", required=True)
    q.add_argument("--zone", action="append", default=[])
    q.add_argument("--protect", action="append", default=[])
    q.add_argument("--threshold", type=float, default=8)
    mo = sub.add_parser("mold")
    mo.add_argument("approved")
    mo.add_argument("--mold", required=True)
    mo.add_argument("--out", required=True)
    mo.add_argument("--piece", action="append", required=True)
    mo.add_argument("--behind")
    mo.add_argument("--tolerance", type=float, default=90)
    mo.add_argument("--glow", type=int, default=40)
    ro = sub.add_parser("rotate")
    ro.add_argument("image")
    ro.add_argument("--piece", required=True)
    ro.add_argument("--pivot", required=True)
    ro.add_argument("--out", required=True)
    ro.add_argument("--threshold", type=float, default=52)
    ro.add_argument("--neck")
    ro.add_argument("--angles", default="0,5,10,14")
    ch = sub.add_parser("check")
    ch.add_argument("target")
    ch.add_argument("--base", required=True)
    ch.add_argument("--layer", action="append", default=[])
    ch.add_argument("--out", required=True)
    ch.add_argument("--threshold", type=float, default=16)
    ch.add_argument("--min", type=int, default=40)
    ch.add_argument("--strict", action="store_true")
    ch.add_argument("--near", type=int, default=24)
    ch.add_argument("--all", action="store_true")
    gr = sub.add_parser("grid")
    gr.add_argument("image")
    gr.add_argument("--out", required=True)
    gr.add_argument("--step", type=int, default=20)
    gr.add_argument("--point", action="append", default=[])
    gr.add_argument("--zone")
    gr.add_argument("--zoom", type=int, default=2)
    re_ = sub.add_parser("rest")
    re_.add_argument("piece")
    re_.add_argument("--edge", action="append", required=True)
    re_.add_argument("--corner", type=float, default=0)
    re_.add_argument("--out", required=True)
    a = ap.parse_args()
    {"remove": remove, "mold": mold, "rotate": rotate, "check": check, "grid": grid,
     "rest": rest}[a.cmd](a)


if __name__ == "__main__":
    main()
