# Mote redesign: build spec for the 9 Dec showcase

Repo: `there-fore/n810-project`, branch `feat/mote-step6`. Code: `mote/mote.py` (N810, Python 2.5 + pygame 1.7), `mote/mote-mind` (onode, Gemma 4 E2B via llamatalk).
`CREATURE.md` stays the record of sensors, thresholds and the mind connection. **This spec replaces its demo script, its look and the clap step.**

**The experience:** a visitor picks up the N810 with no instructions. A title screen invites them in. They say hello to an egg; Mote hatches with a personality shaped by their voice and tells them so. Mote shows what it needs with a small picture; the visitor meets each need by tapping a thing in the room. After 2 sleeps it is grown and asks to go outside. It says a goodbye made from its own life, an ending screen thanks the visitor, and it resets for the next person.

**The AI's job:** fixed rules (needs, growth, naps, ending) keep the demo reliable. The mind makes everything Mote *says* depend on this visitor: their hello, this Mote's personality and its memories. Every line has a fixed fallback on the device, so the demo works with the mind offline.

---

## Ground rules for the build (efficiency)

1. **One table of events.** Every event (tap bowl, need low, too much, woke early, …) is one row: animation, chirp, memory text, mind trigger, fallback line. New events are a row, not new code paths.
2. **One need, four times.** Hunger, play, sleep and affection share one small class: value, run-down rate, refill amount, low/empty/too-much checks. Only the numbers differ.
3. **Draw each picture once, reuse it.** The berry, ball, moon and heart are each one function, used both in the room and in the thought bubble (at a smaller size).
4. **Still things are drawn once.** The paper background and the room furniture go onto a background surface at start (and when the light level changes). Each frame redraws only Mote, bubbles and moving bits. Target: about 20 frames a second, as now.
5. **All numbers are named settings at the top of `mote.py`**, so rehearsal tuning is a one-line change.
6. **A fast test mode** (`mote fast`): needs run down 4× faster, naps take 2 s, the ending comes after 1 sleep. Saves a lot of rehearsal time. Also a log line for every event, as now.
7. **Reuse what works:** touch (poke, pet, hold), the light sensor, the keyboard door and outside room, the mind connection and fallbacks, hearts, the annoyed look. The voice recording code from step 6 is used only for the hello at the egg.
8. **Off for the showcase (settings, not deleted):** clap startle, and voice listening after hatching. Room chatter can then never set Mote off.
9. Ask Rose before installing anything on the N810 or onode.

---

## Part 1: the look (inspired by The School of Life's watercolour blobs)

Simple, soft and minimal: a flat colour blob with a wobbly edge, tiny dot eyes, a single line for a mouth, no outlines, on warm paper. Mote should be its own character within that style (its own colour, shape and movements), not a copy of any one character.

| Element | How to draw it (pygame 1.7, shapes only) |
|---|---|
| **Paper background** | Warm off-white (about `(238, 232, 220)`). Drawn once: scatter a few hundred 1–2 px specks a shade darker and lighter, for a paper grain. At night/nap, the whole room is drawn darker by mixing with a dusk blue (reuse the existing darkness mixing). |
| **Mote's body** | A filled polygon of about 24 points around a circle. Each point's radius wobbles slowly with two or three sine waves at different speeds, so the edge looks hand-painted and gently alive. That wobble doubles as breathing. Watercolour feel: draw a second polygon, slightly smaller and a shade lighter, offset a few px up-left (a soft wash), and a few small darker blots near the edge. No outline. |
| **Colour** | Pale, muted watercolour tones. Each Mote's colour comes from its personality (Part 3): shy = pale blue-grey, quiet = soft aqua, playful = warm ochre-yellow, chatty = dusty pink. Mood shifts it slightly: timid is paler, fond a touch warmer and stronger. |
| **Eyes** | Two small dark vertical ovals (about 6×10 px at full size), set close together and high on the body. Blink = squash to a short line. No highlights, no pupils. Looking around = the eyes slide a few px. |
| **Mouth** | One short dark line (2–3 px thick). Expressions come from the line alone: flat (calm), slight curve up (happy), curve down (sad), small open oval (surprised, eating), wavy (groggy). |
| **Expressions reused** | Happy `^ ^` eyes for petting, `u u` for holding, `> <` for poke, existing annoyed shake (but the blob turns a dustier red, no thick frown), hearts as small flat pink shapes. |
| **Size** | Growth sets size (Part 2): small at hatching, full size (about 220 px wide) when grown. |
| **Room furniture** | Same flat style, muted colours, no outlines: a peach floor band, a window (top-left) with sky, a food bowl (bottom-left, terracotta), a ball (bottom-right, mustard with a white stripe), a floor lamp (right side, thin line + soft yellow shade). |
| **Thought bubble** | A soft white round shape with two small trailing circles, holding one picture: berry, ball, moon or heart. |
| **Text** | Speech bubble text in a dark warm grey, pygame's default font, as now. |

---

## Part 2: what the visitor does, step by step

| # | Visitor does | Mote does or says |
|---|---|---|
| 0 | Picks up the device; sees the **title screen** (Part 5) | Title, two lines of premise, pulsing "tap to begin". A small egg rocks above the title. Tap → fades into the room |
| 1 | Sees an **egg** in the middle of the room, with a prompt underneath: *"Say hello so it knows your voice."* and a small pulsing ring | Egg rocks now and then. For up to 8 s the mic listens for a hello. Taps on the egg also work, for anyone who won't speak |
| 2 | Says hello (or taps 3 times, or stays silent for 8 s) | Egg cracks (one crack per tap or per second of speech) and hatches with a chirp. Mote is tiny and sits low in the bottom half-shell, only its eyes showing |
| 3 | Hears Mote's **first line**, about their voice (Part 3) | e.g. *"You sound quiet. I'm quiet too."* or *"I couldn't hear you. I'm curious!"* Mote's colour and personality are set from that moment |
| 4 | Notices the **thought bubble** picture and the matching thing in the room | Bubble shows the lowest need. Line from the mind, e.g. *"Something round over there. Can I?"* |
| 5 | Taps the **food bowl** | Bowl bounces, a berry rolls to Mote, mouth opens, crunch chirp. Hunger refills. Line |
| 6 | Taps the **ball** | Ball bounces across the floor, Mote hops after it and bats it back. Play refills. Line |
| 7 | (Shy phase) keeps meeting needs | After 2 needs met, Mote climbs out of the shell onto the floor. While still in the shell, petting makes it duck down |
| 8 | Pets and holds Mote once it's out | Existing pet/hold reactions in the new look. Affection refills |
| 9 | Taps the **lamp** when the moon shows in the bubble | Lamp switches off, the room dims. A hint by the light sensor: a small hand shape and an arrow pointing at it (check where the sensor is on the device) |
| 10 | Covers the sensor and keeps it covered | Mote sleeps: small "z" shapes float up and fade. In the window, the **moon moves across the sky**; when the nap is done, the **sun rises** and the room brightens. Mote wakes, stretches, and is a size bigger. A new day begins |
| 10a | Lifts the thumb too early | Mote wakes **groggy**: eyes half-shut, wavy mouth, slow movement, grumble chirp. *"Why is it so dark in here?"* Growth −1 |
| 10b | Wakes it too early a 3rd time | Mote gets **angry** (annoyed shake, dusty red), trust −2, won't nap for 20 s |
| 11 | Repeats the needs; sleeps a 2nd time (shorter nap) | As above |
| 12 | After the 2nd sleep | Mote is grown. It keeps glancing at the bottom edge; a small arrow appears where the keyboard slides out. *"What's out there? I think I'm ready."* |
| 13 | Slides the keyboard out | **Well cared for:** Mote hops out into the outside room (existing door scene, restyled), looks around, turns back and waves, and says its **life-story goodbye** (Part 3). **Not well cared for:** it peeks out and shrinks back: *"Not yet. Can I stay a little longer?"* One more day; after the next sleep it asks again and goes out regardless |
| 14 | Watches Mote leave | Fades to the **ending screen** (Part 5) with the running count |
| 15 | Taps, or walks away | Tap → title screen. No tap for 20 s on the ending screen, or 60 s with nobody touching it anywhere → title screen |

---

## Part 3: the AI parts

### 3a. The hello sets the personality (the voice imprint)

**On the device (always works, no network):** while the egg listens, measure from the recording:
- **loudness:** average level against the room's baseline → *quiet* / *normal* / *loud*
- **length:** how long the speech lasted → *short* (under 0.8 s) / *long*
- **heard anything at all:** yes / no

These map to a personality:

| Voice | Personality | Colour | Effect on the rules |
|---|---|---|---|
| quiet | **shy** | pale blue-grey | Affection refills more; stays in the shell longer (needs 3 met to come out) |
| loud | **playful** | ochre-yellow | Play runs down faster and refills more |
| long (any loudness) | **chatty** | dusty pink | Talks more: unprompted lines 3 s apart instead of 4 |
| short, normal | **quiet** | soft aqua | Sleep runs down faster; naps 2 s longer |
| nothing heard (or taps only) | **random** of the four | its colour | — |

**Through the mind (adds the words; skip if it fails):** the recording goes to speech recognition as in step 6. Mote's **first word** is the hello itself, or a hatchling's attempt at it ("Hel… lo?"), and the transcript goes into Mote's memories (*"first heard: hello little one"*) so later lines can refer back. If recognition returns nothing within 4 s, or the text is not a short friendly word or phrase, skip it and keep the device-only personality.

**Telling the visitor (step 3):** the first line always says how their voice shaped Mote. The mind gets the measurements, the transcript (if any) and the personality, and writes one line. Fallback lines on the device, one per case:
- quiet → *"You sound quiet. I'm quiet too."*
- loud → *"You're loud! I'm loud too!"*
- long → *"You talk a lot. I want to talk too."*
- short, normal → *"Just a little hello. I like little."*
- nothing heard → *"I couldn't hear you. I'm curious!"*

### 3b. Mote responds to everything you do
Every event in the event table has a mind trigger: hatched (3a), need low, need met, too much, came out of the shell, groggy, angry, sunrise, ready to go out, not yet, goodbye. Each request sends: the trigger, the four needs, growth, day, trust, mood, personality, first word, and the memory list. Lines can refer back ("Berries again!"). Unprompted lines at least 4 s apart (3 s if chatty); only the newest waiting trigger is sent. Keep the existing voice: at most 12 words, first person, describes things by feel, no real names or facts.

### 3c. A goodbye made from its whole life
At the good ending, the mind gets the full memory list (every event since hatching, not just the last 8) and writes a farewell from it, e.g. *"You said hello softly. The ball was my favourite. Bye."* Fallback: *"Thank you for the warm things. Bye."*

---

## Part 4: the rules underneath

**Four needs**, each 0–10, starting at 5. **Low** at 3 or below (its picture shows in the bubble; the lowest wins). **Empty** at 0.

| Need | Refilled by | Each refill | Runs down |
|---|---|---|---|
| Hunger | Tap food bowl | +4 | −1 every 10 s |
| Play | Tap ball | +4 | −1 every 10 s; each play also costs Sleep −1 |
| Sleep | A full nap | to 10 | −1 every 10 s |
| Affection | Pet session or hold | +1 | −1 every 20 s |

**Too much (all four):** refilling a need that is already 9 or more doesn't refill. Mote turns away with an "ugh" chirp, that need drops by 2, growth −1. Too much petting = smothering. Keeping the sensor covered more than 4 s after sunrise = oversleeping, and it wakes groggy (as 10a).

**Growth** 0–10, from 0 at hatching: +1 per low need refilled, +2 per completed nap; −1 when a need hits empty, plus −1 per 10 s it stays empty; −1 per early wake and per "too much". Size follows growth.

**Naps:** need the lamp off first. 1st nap 8 s covered, later naps 5 s (quiet Mote: +2 s). The moon's place in the window shows how long is left. Without the lamp, covering the sensor does what it does now (drowsy, then sleep) but doesn't count as a nap.

**Days and ending:** a completed nap ends a day. After 2 naps → grown → step 12. **Assessment** is one flag, set the first time any need hits empty: not set → good ending; set → "not yet" ending.

**Shy stages:** in the shell until 2 needs are met (3 for shy). Petting only counts once out.

**Running count:** the number of Motes sent out, stored in `/home/user/mote/count` on the N810 so it survives restarts. Add the reset command to `CHEATSHEET.md`.

---

## Part 5: title and ending screens

One shared text-screen function: centred lines on the paper background, a pulsing prompt, tap to continue. Draft text for Rose to edit.

**Title**
> **MOTE**
> Something is about to hatch.
> Look after it until it's ready to go outside.
>
> *tap to begin*
>
> (small) Rose Chan · Small Linux Devices, Large Language Models · Parsons, Fall 2026

**Ending** (after a good ending)
> Thank you for looking after Mote.
> **Mote no. 7 has gone out into the world.**
> The end.
>
> (small credits)
> Designed by Rose Chan
> Code co-written with Claude Opus 5.5 (Anthropic)
> Mote's voice: Gemma 4 E2B, running on Rose's own Oracle Cloud server
> Nokia N810 (2007) · Maemo · Python + pygame
> PSAM 5600 Small Linux Devices, Large Language Models
> Instructor: David Carroll · Parsons School of Design · Fall 2026
>
> *tap to hatch a new Mote*

---

## Part 6: build order

Each item works without the ones after it. Leave time for **two full rehearsals on the N810**, using fast mode for the first checks and normal mode for the real run-throughs.

| # | Change | Size |
|---|---|---|
| 1 | **Groundwork:** event table, need class, named settings, fast mode, clap and post-hatch voice switched off | medium |
| 2 | **New look:** paper background, wobbly watercolour blob, dot eyes, line mouth, expressions, colour from personality (use a fixed colour until item 7) | medium |
| 3 | **Room and needs:** furniture, the four need pictures, thought bubble, tap animations, eating and ball play, too-much | medium |
| 4 | **Mind lines for every event** (3b), with fallbacks | small |
| 5 | **Title and ending screens, count, reset timeouts** | small |
| 6 | **Nap:** lamp, sensor hint, z's, moon and sunrise, groggy and angry | medium |
| 7 | **Egg, hello and personality (3a):** egg and shell, the listening window, device-only personality and colour, the first line | medium |
| 8 | **Growth, days and the ending:** size, 2 naps, door arrow, good / not-yet ending, life-story goodbye (3c) | medium |
| 9 | **Hello through the mind:** transcript as first word and memory | small, only if the voice path is reliable in rehearsal |

**If time runs short:** items 1–5 are the minimum worth showing (Mote starts already hatched with a random personality, needs and talking work, screens and reset work). Then 6, 7, 8. Item 9 is the extra.

**Rehearsal checks:** about 20 frames a second with the room drawn; every tap reacts at once; the bubble picture reads at arm's length; someone who isn't Rose can hatch, feed and put it to sleep without being told; a full normal-mode run takes about 3–4 minutes; with the mind switched off, every step still works on fallback lines; it returns to the title screen on its own.
