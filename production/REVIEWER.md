# What the reviewer always checks

This is the `reel-reviewer` agent's list. Each line is something the person saw and the reviewer didn't flag, turned into a concrete check. `review.py --stage N` copies it into every report, under "### Reviewer checks". The reviewer marks each line on the video it's reviewing:
- `[x]`: it checked it and it's fine, with its proof (the second and the image);
- `[!]`: it checked it and it fails, with its proof. That leaves the version at "Fix".

Montage won't publish a version with a line left unmarked or with one at `[!]`, unless the person decides to see it like that or it's the 2nd round in a row with "Fix" (`--round-cap`): then it reaches the person with the `[!]` lines written as pending. All of them still have to be marked.

**How it grows (the creator, Nov 30, 2026: "make the reviewer actually work and learn… so we don't repeat mistakes").** When the person finds something the reviewer let through, its check is added in the same turn:

```
python3 production/tools/lessons.py add <stage> "what happened" --said "their words" --reviewer "the check that would have caught it"
```

It's one line, in the imperative and verifiable in the video, with the stretch of video where it's looked at. The stages in brackets say where it applies; without brackets, it always applies. A check is never deleted: if it stops being useful, the person says so and it's marked "(no longer applies: …)".

## Checks

- [7, 10] Look in the **detail** sheets (not in the walkthrough) at everything that appears or is added: it's solid and opaque, it rests on something and doesn't float. Nothing stays half-transparent ("ghosts"). (blocks at 42–46 s, v9 of a personal-account reel: the person saw it, not three reviewers)
- [7, 10] Every card, label or text next to the person: measure in every frame of the block where the chin sits (with the hard jump the face moves down) and check that nothing covers the beard, the mouth or the eyes. (a journal card at 13.5–15.3 s, v10 of a personal-account reel)
- [7, 10] Every fade or cut to or from the person: the neighboring scene doesn't pass over their face, not even for one frame. (60, 64 and 71 s, v7 of a personal-account reel)
- [7, 10] Every giant word and every headline: the top edge (accent marks included) sits below y = 270 and above 76 % of the height, with a 40 px margin on the sides. (three giant words, v6–v7 of a personal-account reel)
- [7, 10] Each block of the person has a single camera jump. A change of take inside the block counts as a jump. None of their shots lasts under 0.6 s. (71–74 s, v6 of a personal-account reel: "you're moving me side to side")
- [7, 10] No stretch longer than 1.2 s where only the subtitle changes: something in the scene moves or appears on its word. (a calendar at 66–70 s, v7 of a personal-account reel)
- [7, 10] Everything that comes in lands on the word that names it (±0.15 s, per `voice.json`): neither before nor after. (one item 1.5 s early and another 1.2 s late, v7 of a personal-account reel)
- [all] Every claim in "What I saw" ("it sits under the chin", "it can be read", "it doesn't float"): check it in a crop with its second. A false claim goes at `[!]`, saying which one it was. ("the card sits under the chin", false, v7–v10 of a personal-account reel)
- [all] Every problem in "What the reviewer flagged in the previous version" is fixed in this video. One that's still the same goes at `[!]` and is a repeat.
- [9] Each effect matches something seen moving, coming in, falling or being revealed in that frame, and hits go only on the reveals. No sounds "picked at random". (effects v4 of a personal-account reel)
- [7] On every wipe or color band that enters or leaves a take of the person, check frame by frame that its edge doesn't cross their face, and count the flat-color frames: no more than 2, with no subtitle on top. (Nov 30, 2026)
- [7] The big word in a close selfie reads whole: measure that the head doesn't cover it; if it doesn't fit, make it smaller or move it. (Nov 30, 2026)
- [7] On every cut to the person, the first 3 frames have the same framing and no layer from the previous scene. (Nov 30, 2026)
- [7] A tap or button that "What I saw" says is visible: check it cropped against the previous frame (something visible has to change). (Nov 30, 2026)
- [7] Measure that no phone, card or button goes past x 980 between y 900 and 1500 (Instagram's buttons). (Nov 30, 2026)
- [7] Every label coming out of a phone is looked at whole in every frame: no edge covers a letter. (Nov 30, 2026)
