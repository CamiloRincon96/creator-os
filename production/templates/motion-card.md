# Motion card: <piece>, scene <N> ("<what is said>")

Filled in BEFORE animating (REELS-QUALITY §6, "The efficient order"), with measurements taken on the image with `states.py grid`, never by eye. Five minutes here save render rounds: the errors the creator saw on pause (the stamp that showed its underside, the card outside the band, heads floating in the fog) were all in something that hadn't been decided beforehand.

**What happens and why (one sentence):** …

**Recipe** (`brands/<brand>/reel/src/styles/animate.tsx`): rest · path · opening · lightUp · arrive · other (which one and why?)

**This scene's camera** (REELS-QUALITY §7, the table): slow zoom to a screen · sideways pan · still with a shake · follow what travels · pull back to reveal · hard cuts per word · move down from cause to effect · other (which one and why?). **The previous scene's was:** … (not repeated). Shots measured on the frame (x, y, z) and at which second: …

## Each thing that moves, appears or lights up

| Object | Where it rests (image px) | Which side hides when it touches | Measured path (x,y points and scale) | What covers what | Its light (does it travel with it?) |
|---|---|---|---|---|---|
| … | … | … | … | … | … |

## Moments to check up close

The frames taken with `frames.mjs --at …` before the full render, each with its question:

| Second | What happens | What to look at |
|---|---|---|
| … | arrives / touches | does it rest without floating or sinking? does a side show that wouldn't be seen? |
| … | the one with the most movement | does it follow the surface? does anything peek out at the sides? |
| … | end | does it look the same as the approved image? |

## Checked

- [ ] `states.py check <approved> --base … --layer …`: no spots, or each one explained.
- [ ] The frames above, at full size, one by one.
- [ ] Only then, the full render and `review.py` (with `--from <previous version>` if there was one).
