# The quality floor of a reel

The creator, Nov 17, 2026, closing the picture of the first approved piece (v27): "that's the closest to perfection of the style I'm after… if tomorrow I give you a 3-minute video, or 2 videos because I made a mistake… you'll know what to do… and in the public repository, if someone brings you something, you deliver something of this quality… don't focus on it having to be exactly the details, but on how to capture all of that".

This document captures that quality, for any video and any identity. It has six parts:

1. **The floor:** what never goes down.
2. **The knobs:** what changes from piece to piece.
3. **The method:** from the raw videos to the reel.
4. **The recipes:** what to show for what is said.
5. **The first-version traps:** what the creator corrected from v17 to v27, so it comes out right the first time.
6. **Animating an approved image:** how to bring it to life without changing it, coherently and reviewed up close.

`/creator-reel` reads it in stages 5 and 7. `review.py` leaves its list in every review ("## Visual floor"), and Montage won't publish an AI's video while that list is unresolved: each line ticked `[x]` after looking, or marked "n/a" with why.

## 1 · The floor (it holds for any identity)

Each brand or each person picks their identity: colors, type, the shape of the panels (`production/styles/<style>/STYLE.md`; "glass" is the approved example, and its generic kit is in `brands/example/reel/src/glass/`, with its README and its `Logo` piece for the logos in `public/logos/`). But every identity meets this:

1. **Real and specific, never invented.** What's on screen comes from the person and their work:
   - their takes, their `stock/` (photos and timelapses of them working) and captures of the tools they really use;
   - their numbers (from the repo or said by them), their notes, their files, their old versions and their team.
   - Fake screens (windows with lines instead of text, sparkles, clocks) look "generic AI". Something generic only goes in on purpose, when the script talks about the generic.
2. **The thing itself, not a symbol.** Nothing abstract: boxes with a play button, bars, waveforms or little squares that "stand for" something don't hook. Show what is named: a phone with reels swiped by a finger, a film strip of their takes being cut, their old versions with their mistake. The creator: "people's brains are fried and they need visual stimuli all the time".
3. **Visual before text.**
   - An app, an AI or a network goes with its real logo (`simple-icons`, CC0, and `@lobehub/icons-static-svg`, MIT, copied to `public/logos/`).
   - A number goes with its icon: scissors for cuts, an eye for views, a book for lessons, "$0" for free.
   - Higgsfield comes last, for an image that doesn't exist, and with an approved quote.
   - Text is left for what has no image: one word per scene, big, in a type that hooks (wide or heavy, never joined cursive or tightly tracked letters).
   - A phrase already written big on screen gets no caption.
4. **Understood by someone who has never seen it.** An action is shown the way anyone would do it: the playhead moves, it pauses, a pen circles the frame and the note appears. A loose box is only understood by someone who has already used the tool.
5. **Constant stimulus.** Something happens in the picture every 0.5 to 1 s, on the word that names it: a finger swiping, a heart, something falling, being cut or flipping over.
   - The camera is never still, but **each scene moves differently** and two in a row never repeat: the same push with beats everywhere is boring too (§7).
   - With the person on camera, soft push-in beats on the key words.
   - On a capture (an editor, a page), the camera moves in to the part that matters and travels along it.
   - Pieces come from somewhere (from behind the person, from their gesture) and the previous one leaves.
6. **Each thing the size of what it shows,** filling the screen, never half an empty frame.
   - A big window with a little piece inside looks empty.
   - A wide word is measured so it fits in 1,080.
   - Everything stays inside the safe zone: below y ≈ 270 and above 76 % of the height, with x < 980.
7. **The person rules, but isn't everything.**
   - They appear where they look at the lens (`gaze.py`). Nothing covers their face or blurs it.
   - If they point, the animation is born there; they're never cut in the middle of a gesture.
   - Supporting material (example reels, photos, the sound) uses material from the brand or from their work **without their face**. The face appears only when it adds something, for example one second of one of their reels ("very me-centric… not everything has to be my photo").
8. **One world.**
   - Full-screen scenes go over their own footage, blurred, not over a background from somewhere else.
   - Nothing that looks like home unless the brand wants it: check it frame by frame.
   - The color is even from take to take, and archive material gets fine grain.
9. **The voice says what it has to say.** A word said wrong is fixed in the voice without moving it (`LESSONS.md`, stage 7), and the person approves it by ear.
10. **Reviewed in full** with `review.py`, looking at every image, with "## Visual floor" resolved and "## What I saw" written.
11. **Sounds like the niche:** about 7 real effects every 10 s, a full hook, no synthesized interface sounds or dings, and each effect at the voice's level measured in the final mix with the music in (`effects.py`, recipe in `production/SOUNDS.md`). With fewer or quieter ones it was "bland"; with many interface sounds, "laser beams".

## 2 · The knobs (they change from piece to piece without lowering the floor)

| Knob | Where it's set | Examples |
|---|---|---|
| How much the person appears | `person_target` in `scenes.json` and in the brand's `BRAND.md` | 20 % (almost all animation), 45 % (the first approved piece), 80 % ("show me most of the time") |
| The identity | "Identities" in the brand's `BRAND.md` | glass, or another one created scene by scene |
| The pace | `cut.json` (air between sentences, `pace`) | YouTube (0.12 s) or slower (0.45 s) |
| How much custom animation | stage 0, in the brief | sober, medium, high |
| What may be shown | the brand's `BRAND.md` | team or not, home or not, numbers or not |
| Type and color | the identity's `STYLE.md` | Unbounded and ice blue in glass |

**When the person is on screen most of the video** (a high knob), the floor is met on top of their take:
- zoom punches on the key words;
- logos and objects that come out from behind their head, or in a panel under the chin;
- cutaways of 1 to 2 s of real material, full screen, on the phrases where they don't look at the lens or where something is named that can be shown.

The person is never left just talking for more than 3 or 4 s without something happening.

## 3 · The method: from the raw videos to the reel

It works for 30 s or for 3 minutes, with one video or with several: if they made a mistake and recorded again, everything goes in `source/`, and the cut picks the best version of each phrase by the voice and by the picture (stage 3).

1. **Cut by the voice and by the picture** (stage 3): `prepare.py`, `cut.py`, `gaze.py` and `review.py --cut`. Out comes the list of phrases where the person can't be on camera.
2. **The visual plan, phrase by phrase** (stage 5, `scenes.json`). For each phrase:
   - Does the person appear? Yes, if the piece is fit and the knob asks for it.
   - What kind of phrase is it? Look it up in the recipes below and write it in `recipe`.
   - What real material tells it? Write it in `material`: a file, a fact from the repo, a capture or a logo. If there is none, ask the person (their `stock/`) before inventing anything.
   - What is the key word? It goes in `accent`, and the zoom punch lands there.

   `visual_script.py` warns about every scene without the person that has no `material`.
3. **Gather the material** before animating:
   - Stock: look at all of it and set aside whatever looks like home.
   - Real captures: Montage with Playwright, pages with headless Chrome.
   - Logos from the libraries.
   - Frames from old versions.
   - The brand's reels: find the stretches without the person's face with a face detector.
4. **Build in sections**, each one approved:
   - the hook (the first 3 to 5 s) in the identity;
   - the first stretch of full-screen scenes;
   - the rest, with the components of the identity's kit.

   In a 3-minute video, one section every 30 to 40 s, and a new visual hook every 20 to 30 s: a big change of shot, of world or of scale.
5. **Self-critique before showing.** Go through the video with the "## Visual floor" list and with the traps below, scene by scene. Whatever fails is fixed before the creator sees it.
6. **Mandatory review** (`review.py`) and Montage, with "## Visual floor" and "## What I saw".

## 4 · The recipes: what to show for what is said

| What is said | What is seen (real material) | Example in the first approved piece |
|---|---|---|
| A number of effort (weeks, versions, mistakes) | The big number with its object: a calendar that fills up, real versions with ✕ and ✓, warnings that stack up | the hook |
| Something that used to be done by hand / the work | Photos and timelapses of the person and their team working; the icons of the programs they used | "I edited by hand", "the hours" |
| An amount of time | A big counter over their take or their desk, against the small measure (a 0:30 reel) | "4–5 hours" |
| "Everything is the same / generic" | A wall or feed of identical reels beating at once (the generic, on purpose) | "it all came out the same" |
| Research / what people share | A phone with real reels swiped by a finger, hearts, share, a magnifying glass | "what your people share" |
| Writing / a script | The AI's logo and the real text being written, big | "it writes the script" |
| Cutting / editing audio | A film strip with frames of their take; scissors that cut the silences | "it cuts your voice" |
| Retouching / before and after | The raw take and the retouched one with a wipe; a push-in on "framing" | "it retouches you" |
| Animating / layers | The real layers of a frame (take, cutout, result) separating in 3D | "it animates the scenes" |
| Sound | Their microphone or their headphones (the object, not their photo) with waves | "it adds the sound" |
| Reviewing in a tool | The real capture, which comes in whole and then moves in to what matters and travels along it | "its own editor" |
| Marking / correcting | Timeline, pause, a red pen that circles, a pin and the real note | "you mark it" |
| Learning from mistakes | Real frames of old versions with their ✕ falling into the book with the total | "it saves every mistake" |
| Free / price | "$0" or the price, big, in a panel under the chin | "free" |
| Naming the product | Its icon and its name in the identity's type, under the chin | the product's name |
| Asking an AI / installing | A chat with the AI's logo that changes; the logos of what gets installed, with ✓ | "ask your AI" |
| Several tools or brands | Their logos, big, one per word | "Claude, Codex…" |
| The call to action (comments, link) | They point, the icon appears where they point, and the comments sheet with the real link | "in the comments" |
| A strong idea said to camera | The person, with the word behind their head (cutout) or in a panel under the chin, and a zoom punch | "mine", "like you" |

If a phrase fits no recipe, look for its real object. What thing, file, person or place really exists and shows it? That new recipe is added here once the creator approves it.

## 5 · The first-version traps (v17 to v27 of the first approved piece)

Each one cost a round of changes. The first version already avoids them:

| Trap | What the creator said | What goes instead |
|---|---|---|
| Small type and an empty background | "it's almost all background" | Big type, a full screen |
| White emoji-like cards | "too emoji" | The identity (in glass: glass with video inside) |
| Blurring the person, or a grade that changes them | "I look red" | Their natural skin, even color |
| Cutting away when they point | "flow with me when I point" | The animation is born from the gesture |
| A huge window with a little piece inside | "just to show a little piece" | Panels the size of what they show |
| Pieces that appear and stay still | "more dynamism" | They come from behind, the previous one leaves |
| Invented screens | "generic, AI-made" | Real material |
| Names written instead of logos | "you're afraid of using logos" | Real logos and icons |
| Joined cursive | "more attractive, something that hooks" | Wide, heavy type |
| Abstract boxes | "specific visual things" | The thing itself |
| Their face on everything | "very me-centric" | Brand material without their face |
| A box only someone who has used the tool understands | "it's not understandable" | Pause, pen, note |
| Few zooms | "play more with the zooms" | Punches on the key words, moving in to what matters |
| A word said wrong in the voice | "by hands" (instead of "by hand") | Fix the voice without moving it |

## 6 · Animating an approved image (any brand, any style)

It comes from a street scene in a personal-account reel (Dec 8, 2026). The creator went through warping, fake layers, AI video ("disgusting"), over-the-top effects and incoherence, until: "Excellent… it's what I want… coherent, the review you gave it, what you had to do, it was perfect".

**Who it's for:** it's the recommended method for animating images in any brand. On the creator's personal account it's almost a rule for every module (in that brand's `BRAND.md`): it isn't skipped silently, and if a scene goes another way, say so first and why. Any other brand can adopt it the same way from its `BRAND.md`.

**The three rules**
1. **The same, not similar.** The approved image is never generated again or warped: in every frame, whatever the scene isn't about is its very same pixels.
2. **Coherent with what's said.** Before animating, one sentence: what happens in this scene and why? ("On the street nobody pays": people walk past and leave, and he's left alone with the card and lowers his head.) A single movement that tells that, not animation for its own sake.
3. **Subtle.** A breathing halo, faint dust, a slow camera push. No rays, showers of sparks, shakes or strong flashes.

**The efficient order** (Dec 8, 2026). At first half the time was lost guessing edges. Later, redoing three scenes took seven full renders: each mistake was found late, in a full video, and everything was reviewed again.
1. **The table first:** per scene, what's said and what happens, with a single movement. It's shown before generating anything.
2. **A single batch to Codex per scene**, in parallel and together with the approved image: the image "without it" and **the mold** (the same image with each object that moves or appears painted a flat color: #FF0000, #00FF00, #0000FF…).
3. **`states.py mold`** cuts out each object exactly, and what's behind it, even when they touch or one covers another. It leaves `sheet.png` to look at once.
4. **The motion card** (`production/templates/motion-card.md`, copied to `<piece>/work/motion-card-<scene>.md`), before writing a single line of animation. For each thing that moves it says:
   - where it rests;
   - which face hides when it touches;
   - its path;
   - what covers what;
   - whether its light travels with it;
   - the moments that will be looked at up close.

   Everything is measured with `states.py grid <image> --point x,y --zone …`, the image with numbered lines. What's decided here isn't discovered later in a render.
5. **`states.py check … --out <piece>/work/check-<scene>.png`** before animating: it puts all the pieces together over what's behind them and compares them with the approved image (`--layer piece.png`, `--layer glow.png:screen`). It marks where they don't match:
   - a hole or a bite in a cutout;
   - a dark edge;
   - a stray glow.

   What's marked is fixed in the mask, not in the video. It only looks at the edge of each piece: the overall light of an AI plate is never identical, and that isn't an error. Tested on the card: it found a hole and a bite made on purpose and marked nothing on the good one.
6. **The recipes** (`brands/<brand>/reel/src/styles/animate.tsx`; if the brand doesn't have them, copy them from `brands/example/reel/src/styles/animate.tsx`) already solve the physics:
   - `rest`: the object that comes to rest, without its underside and with a contact shadow. The cut piece comes from `states.py rest`.
   - `path`: it follows a surface through the measured points.
   - `opening`: it comes out of the fog, with a fixed edge.
   - `lightUp`: figures that light up from near to far.
   - `arrive`: something that reacts when the other thing passes.

   The three scenes of that reel, moved to recipes, give the same video frame by frame.
7. **Stray frames before the full video:** `node production/tools/frames.mjs brands/<brand>/reel <Composition> --at 0.6,1.0,1.5 --out <folder> [--zone x0,y0,x1,y1]`. It renders only the moments on the card, at full size, in about 2 s each. A fix is tested this way. The full video is rendered once the frames are right.
8. **Render and review** as always: `review.py`, every image and "What I saw". From the second version on, it compares **only** with the previous version of the same video (or with `--from <video>`; `--no-from` turns it off):
   - it compares frame by frame;
   - every close-up whose picture stayed identical (measured) inherits what was seen and arrives ticked;
   - "## Frame by frame" says which seconds to look at.

   If one scene out of three changed, only that scene's close-ups are looked at. The walkthrough and the cuts are still looked at in full.

When the image is made with the animation in mind, ask for it with the objects apart and with space between them: that way the cutout comes out clean the first time.

**How it's done** (`production/tools/states.py`)
- **Making something move or appear, with a mold** (the first thing to try): `states.py mold <approved> --mold <mold> --piece name=#color … --behind <without-it>`. It leaves the cut-out object and its cover (what's behind, with edge and shadow). If the object gives off light (a stamp, a glowing card) and moves, it goes over `behind.png` with its `glow-<name>.png` in screen mode: otherwise the glow stays still where it was. Lighting something up (a pair of eyes, a figure turning blue) is a layer that appears, never the whole object painted: eyes light up with a streak of light, not with the whole visor in color.
- **Making something leave** (people, objects): ask for **a single** image without it, with `image.py --from` the approved one ("remove ONLY… and their shadows; DON'T change anything else"). Then `states.py remove` leaves the exact cutout of each one, by silhouette and with the light matched, to blend it over the approved image. If one covers another that leaves later, that one gets its own image without it (the full one behind).
- **Making something move** (lowering the head, a hand): `states.py rotate` cuts that part out of the same image and rotates it from its natural point (the base of the neck). Behind it, the background is filled with the same grain. The movement is continuous, not in jumps, and nothing is invented.
- **Making something appear or change** (a new gesture, a hand closing): states of the same image with `image.py --from`, one change per state, and only the area that changed is blended.
- **Never** chain new poses, each one asked for from the previous one: the errors add up (heads on backwards, the body turning toward the camera, a trash can that disappears). If the AI moves more than what was asked, the whole image isn't used: take only the part that changed, or do it with `rotate`.

**How it's reviewed (before assembling and after the render)**
- Before assembling: `masks-color.png` (what each cutout takes), each `step-N` up close and `test.png` at each angle. Look for shadows left behind, trails, bands, chins or shoulders cut off, and that what's protected stays the same.
- **Each state is compared with the approved image, not only with what was asked for.** Checking that they walk to the left isn't enough: everything else has to still be there.
- **What moves follows a measured path, not one by eye.** The path is measured on the image before animating, with `states.py grid`: the edges of the surface (the belt, the table, the floor), and its center and its width on each side. By eye, the agents' card ended up on the back edge of the belt (Dec 8, 2026).
- **After the render, the close-ups.** `review.py` leaves `closeup-NN.jpg` at full size, the way the person would see it paused: every time something arrives, touches or stops, the one with the most movement and the end of each shot. Each one is looked at with these questions and ticked [x] with what was seen. Montage won't publish without that, not even a working version without the reviewer.
  - Does it rest where it should? It doesn't float or sink?
  - Is a face showing that wouldn't be seen from there? A stamp resting on something doesn't show its underside: it's revealed according to its height.
  - Does something peek out at the sides of what covers it? The ink appears when the stamp lifts, not while it's on top.
  - Does it follow the surface without leaving it?
  - Is there an edge, a stain, a bite in a cutout, a spike in a corner, or a glow traveling with something it shouldn't?
  - What appears when something opens (a fog, a fade): does it come out whole, with no floating heads or straight cuts? An opening's edge is measured in fixed pixels, not in proportion to its size.
- **A fix is checked on the exact frame** (`frames.mjs --at <second>`, or `npx remotion still … --frame=N`), at full size, before assembling everything again.
- In "## What I saw", write what the scene tells, what was checked at each moment and what was fixed.

**What didn't work** (not proposed again for this)

| Attempt | What the creator said |
|---|---|
| Depth parallax (warps the whole image) | "they came out warped… several sheets" |
| New PNG elements pasted on top | "they look very different from the ones already there" |
| 2D layers that slide (an arm behind the logo, the coin going into the jar) | "not an arm you can see from behind" |
| AI video from the image | "Disgusting" |
| Strong effects (rays, sparks, flashes) | "I don't want anything over the top" |
| New poses in a chain (people "walking" in place) | "incoherent… the head on backwards" |

## 7 · Retention from start to finish (any brand, from the first version)

It comes from a personal-account reel (Dec 8, 2026). The creator, on v26: "attention has to hold through the whole video, like in the hook". On v27, after everything got the same push with beats: "the zooms are very repetitive… it gets monotonous". On v28, each scene with its own move: "Perfect… let's follow this pattern".

**1 · Each scene with its own camera, drawn from what it tells.** Before animating, each scene's card says which camera it gets and why (`production/templates/motion-card.md`). Two scenes in a row never repeat a move. The guide:

| What the scene tells | Camera | Recipe (`src/styles/animate.tsx`) |
|---|---|---|
| A screen (a chat, an app) | Slow zoom toward the screen (from 1 to ~1.4) with a soft beat on each message | `pushWithBeats(L, dur, beats, 0.38)`, origin at the screen's measured center |
| People or things passing by | Slow sideways pan, with them | `framing({ x: from→to, y, z: 1.12 })` |
| Something that hits, stamps or falls | Still, with a dry shake when it lands | `shake(t, at)` |
| Something that travels (a card along a band) | The camera follows it, at the same pace | `framing` with x tied to the same progress |
| "Many", "100", a crowd | The other way round: it starts close on one and pulls back to reveal, right on the word | `glide(t, [[t0, close], [t1, wide]])` |
| A list (salary, habits, excuses) | No zoom: a hard framing cut per word, closing wide on everything | `cuts(t, [[at, shot]…])` |
| A cause and its effect (the CFO's face → the scale) | A slow move down from one to the other, landing when what is said happens | `glide` with the same `z` |

- `framing` limits only the pan so the image edge never shows.
- Cards that don't move with the camera go where no framing leaves them over a face.
- The same `z` on a move down keeps the drawing's head from growing toward the card.

**2 · Something happens every 0.5 to 1 s, on the word that names it** (floor, point 5). The camera is only one part; the rest comes from the scene's animation (what appears, lights up or leaves), the cards on their word and the scene changes.

**3 · The person in their own time.**
- The animation starts on the word that names it, not before. Until then, the person stays on camera a little longer.
- If in the first take the person moves their whole body (feet, torso), the framing stays wide until they settle.

**4 · What not everyone knows is explained on screen.** An acronym or a term (CFO) gets a short card on its word: "CFO = chief financial officer · the one who looks after the money". It sits beside the drawing, without covering it.

**5 · Screens, for real.** A screen inside a photo gets:
- its corners measured (not by eye);
- the content looking like the real app;
- the glow coming off the glass and a reflection.

A pasted-on square shows.

**6 · Measured and shown.**
- `review.py` flags on its own every stretch of 2 s or more where the picture barely changes ("the picture barely changes from … to …"). Each flag gets looked at: does something happen? does this scene move differently from the previous one?
- The person is shown the change in a short before-and-after video (side by side, with the voice), not in sheets of frames.

## History

- **Nov 17, 2026:** created when the picture of the first approved piece was closed (v27). The floor came from the standard in `REELS-WORKFLOW.md`, which now points here.
- **Nov 17, 2026:** point 11, the sound, when that piece's sound was closed (v33, "exactly that").
- **Dec 8, 2026:** point 6, animating an approved image, when the street scene of a personal-account reel was closed (v3 and v4: "it's what I want"), with `states.py`.
- **Dec 8, 2026:** §6, "How it's reviewed": the measured path, the full-size close-ups with their questions, and the exact frame to check a fix (the creator saw the stamp and the card paused).
- **Dec 8, 2026:** §6, what moves and gives off light carries its glow (`behind.png` + `glow-<name>.png`), tested with the stamp, the agents' belt and the panel that turns blue.
- **Dec 8, 2026:** §6, the efficient order: the table first, one batch per scene (the image "without it" and the color mold) and `states.py mold`.
- **Dec 8, 2026:** §6, the efficient order with five things, all free. The creator, after redoing three scenes: "you took a long time… is there a way to reach that perfection more efficiently?". The five: the motion card, `states.py check` / `grid` / `rest`, the `animate.tsx` recipes, `frames.mjs` (stray frames) and `review.py --from` (review only what changed). Each one was tested with the stamp, belt and panel scenes.
- **Dec 8, 2026:** the efficient order is mandatory: the stage 7 lock requires the motion cards and the checks when the piece animates an approved image, and `review.py` compares only with the previous version (the creator: "make this repo always use those ways of optimizing").
- **Dec 8, 2026:** §7, retention from start to finish (a personal-account reel, v26 to v28): a camera of its own per scene, never the same two in a row, with the recipes `framing`, `glide`, `cuts`, `shake` and `pushWithBeats`; acronyms explained on screen; and the still-stretch flag in `review.py`. Point 5 of the floor: "the camera is never still" no longer means the same zoom everywhere.
