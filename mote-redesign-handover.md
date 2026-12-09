# Mote redesign: handover

Build of [MOTE-REDESIGN.md](MOTE-REDESIGN.md) for the 9 Dec showcase, on branch `feat/mote-step6`. Code: [mote/mote.py](mote/mote.py) (N810), [mote/mote-mind](mote/mote-mind) (onode).

**Run it on the N810:** `mote fast` in X Terminal (rehearsal speed) or `mote` (normal). Quit: tap **exit**, top right. Logs: `/home/user/mote/logs`.
**Update the N810 from the laptop:** copy `mote.py mote-launch.sh mote.desktop install-mote.sh icons/mote-*.png` to `n810:/tmp/mote-install/`, then `ssh n810 sh /tmp/mote-install/install-mote.sh`. The previous `mote.py` is kept as `/home/user/mote/mote.py.bak`.
**Rose's OKs (2026-12-08):** install each item's build on the N810; install a new `mote-mind` on onode once at item 4 (old one kept as `mote-mind.bak`).

## Status

| # | Item | State |
|---|---|---|
| 1 | Groundwork | **Done** 2026-12-08 |
| 2 | New look | **Done** 2026-12-08 |
| 3 | Room and needs | **Done** 2026-12-08 |
| 4 | Mind lines for every event | **Done** 2026-12-08 |
| 5 | Title and ending screens | **Done** 2026-12-08 |
| 6 | Nap | **Done** 2026-12-08 |
| 7 | Egg, hello, personality | **Done** 2026-12-08 (voice path needs Rose's test) |
| 8 | Growth, days, ending | **Done** 2026-12-08 |
| 9 | Hello through the mind | **Done** 2026-12-09 (switch: `HELLO_MIND`) |

## Item 1: groundwork (done)

- Settings block at the top of `mote.py`: needs, naps, growth, personalities, switches (`CLAP_ON`, `VOICE_AFTER_HATCH`, `MOOD_LINES`, `SHOW_DEBUG`).
- `EVENT_TABLE`: one row per event (expression, chirp, memory, say?, what happened, fallback line). `Mote.event(name)` runs a row.
- `Need` class, four instances. Run down while awake; low/empty fire `low-*` / `empty-*` events; `feed_need()` handles met and too-much. Petting (first gain of a session) and holding refill affection.
- Personality: random for now (item 7 sets it from the hello). Sets colour (used from item 2) and the rule tweaks.
- `mote fast`: needs x4, naps 2 s, grown after 1 sleep.
- Clap startle and listening are off; the mic isn't started at all (saves ~17% CPU). It comes back only for the hello at the egg (item 7).
- Mood-change lines are off (`MOOD_LINES`); Part 3b doesn't list them.
- Tested on the N810 (`fast 40`): 20 fps, 21-22% CPU. Needs ran down, low lines fell back to the device lines (the old mote-mind doesn't know the new triggers yet: item 4).

## Item 2: new look (done)

- Warm paper with grain, drawn once per darkness level (`draw_inside`); Mote is a wobbly 24-point watercolour blob with a lighter wash and soft blots, dot eyes (small capsules: pygame's tiny ellipses come out as diamonds), a one-line mouth. Colour from the personality, paler when timid, warmer when fond, dusty red when annoyed.
- Expressions: `^ ^` happy/eating/playing, `u u` held, `> <` poked, chewing mouth, wavy mouth (groggy, ugh), frown (sad, annoyed). Eyes glance around now and then.
- Bubbles: soft white, faint shadow, no outlines.
- **Speed:** the first version drew Mote in 22 ms a frame (96% CPU). The wobble is now worked out once at start (100 shapes over a 20 s loop, about 2 s at startup) and colour mixes are cached: 11 ms a frame, **20 fps at about 50% CPU** with the mic off.
- `mote look` cycles personalities and expressions and saves screenshots to `/home/user/mote/snaps` (cropped to Mote's area). From the laptop: `ssh n810 'cd /home/user/mote/snaps && tar cf - *.bmp | gzip -c && rm -f *.bmp' | tar xzf -` (gzip makes it 20x faster than copying the BMPs).
- The N810's `/tmp` holds only 512 KB.
- The outside room (keyboard door) still has the old style until item 8.

## Item 3: room and needs (done)

- Room drawn once per darkness level: paper wall, peach floor band, window (sun and a cloud by day, night sky when dark), floor lamp. The bowl and ball are props (`Bowl`, `Ball`): drawn only while they move or when something is redrawn over them.
- Pictures: `draw_berry`, `draw_ball`, `draw_moon`, `draw_heart`, one function each, used in the room and in the thought bubble (`draw_picture`).
- Two bubbles: speech (above Mote, kept to its left) and thought (up and right: dots while the mind thinks, else the lowest low need's picture).
- Tap bowl: bounces, a berry rolls to Mote, it chews (hunger +4, crunch). Tap ball: it bounces over, Mote leans in and bats it back with `^ ^` (play +4, sleep -1). Already full (9+): `ugh`, that need -2, growth -1.
- Asleep or drowsy: the bowl and ball still bounce, but nothing is eaten or played.
- `mote room nomind`: scripted taps and need values with full-screen screenshots. On the N810: 19-20 fps, about 51% CPU.

## Item 4: mind lines for every event (done)

- **New `mote-mind` installed on onode** (`/usr/local/bin/mote-mind`, old one at `mote-mind.bak`; undo: `sudo cp /usr/local/bin/mote-mind.bak /usr/local/bin/mote-mind`). Old requests still work. A request can carry `what=` (what happened) and `example=` (a line in the right voice), so **new events need no onode change**: edit the event table's text on the N810. Also takes `personality`, `needs` (low ones become "you feel hungry"), `day`, `first` (first word, item 9) and `allmem=1` (whole life, for the goodbye).
- Every event row with `say=1` asks for a line; fallback = the row's line. Lines at least 4 s apart (3 s chatty); only the newest waiting one is sent.
- Room test with the mind: lines in 1.6-2.0 s ("I touch the hard thing. It crunches.", "My tummy feels tight and yucky. I feel very small.").
- Tried by hand on onode: the goodbye ignores its memories and invents things ("You held me"). Item 8 will name the favourite memories in the goodbye's `what` and add "Bye." if missing.

## Item 5: title and ending screens (done)

- `text_screen()` draws both (text in `TITLE_LINES` / `ENDING_LINES` at the top of `mote.py`, draft from Part 5, for Rose to edit). The title has a small rocking egg (`draw_egg`, reused for item 7). The prompt pulses.
- `mote` (free run): title -> tap -> fades into the room with a new Mote -> ending -> tap or 20 s -> title. 60 s with nobody touching or covering it -> title. Taps in the first 0.8 s of a screen are ignored.
- In free run, keys do nothing (the keyboard is the door; `q` and Esc used to quit). Quit with **exit**, top right, on every screen.
- Count: `/home/user/mote/count`; bumped when a Mote goes out (item 8 sets `mote.gone`). Reset: `echo 0 > /home/user/mote/count` (in CHEATSHEET.md).
- Every Mote now wobbles with the same shape tables, made once at start (1.7 s), so a new Mote starts without a pause.
- `mote screens nomind`: title, fade, ending without taps, with screenshots.
- **Until item 8, nothing sends Mote out**, so the ending screen only shows in the `screens` test.

## Item 6: nap (done)

- Tap the **lamp**: it switches off (grey shade) and the room dims; tap again to switch it on. Ignored while Mote is asleep.
- Lamp off and Mote awake: a small hand and arrow bob near the light sensor, at `SENSOR_AT` (top-left corner for now: **Rose to confirm where the sensor is**).
- Covered with the lamp off: drowsy, asleep after 2 s, and from then a **nap** runs: 8 s the first time, 5 s after (+2 s quiet). The moon crosses the window; z's float up. Then the sun rises (2 s), the room brightens, the lamp comes back on, Mote stretches: day +1, sleep to 10, growth +2, `sunrise` line.
- Covered with the lamp on: sleeps as before, not a nap.
- Uncovered before the nap is done: **groggy** (half-shut eyes, wavy mouth, sway, grumble), growth -1. The 3rd time: **angry** (dusty red shake), trust -2, won't nap for 20 s. Still covered 4 s after sunrise: oversleeps, groggy, growth -1.
- Settings: `SUNRISE_TIME`, `OVERSLEEP`, `EARLY_ANGRY`, `NAP_BLOCK`, `LAMP_DIM`, `SENSOR_AT`, `NAP_GROW`.
- `mote nap` (test): pretend light readings, lamp tap, full nap, oversleep, 3 early wakes, screenshots. All steps behaved; 20 fps awake (10 asleep, as before), about 50% CPU.
- A nap counts even when sleep is already full (the spec gives sleep's too-much as oversleeping only).

## Item 7: egg, hello, personality (done; the voice path is untested)

- A new Mote starts as an egg in the middle of the room, rocking now and then, with "Say hello so it knows your voice." under it and two rings pulsing out (faster while it hears a voice). The status line is hidden while the egg shows.
- The mic starts on the title screen (so it has learnt the room's level by the egg) and stops once it hatches. For 8 s the egg listens: one crack per second of voice, and it hatches when the voice ends. A tap is one crack; 3 taps hatch it. Silence for 8 s hatches it too.
- The hello: seconds of voice and its level above the room's. Long (0.8 s or more) -> chatty; else quiet (level below 60) -> shy, loud (above 180) -> playful, otherwise -> quiet. No voice or taps only -> random. Settings `HELLO_*`. **Every hello is logged** (`hatched: hello ... (voice 0.9 s, level 120 above the room ...)`) for tuning.
- First line: one event per case (`hatched-quiet/loud/long/short/nothing`) with the spec's fallback lines; the mind is told how the voice shaped it.
- Then it sits tiny in a pale half-shell, eyes over the broken edge. A poke, pet or hold there makes it duck (no affection yet). After 2 needs met (3 for shy) it climbs out (`out-shell` line). It doesn't chase the ball from the shell.
- Size now follows growth (half size at 0, full at 10), easing smoothly: item 8's size step is done.
- `mote egg` (3 taps) and `mote egg quiet` (silence): pretend light, screenshots. 18 fps while the egg listens (mic on), 19.5-20 fps after, 60-65% CPU.
- **Not tested: speaking to the egg** (I can't from here). Rose: run `mote fast`, tap the title, say hello, then read the `hatched:` line in the newest log in `/home/user/mote/logs`.

## Item 8: growth, days, ending (done)

- Size follows growth (built in item 7). After `NAPS_TO_GROW` naps (2; 1 in `mote fast`), 6 s after the sunrise line, Mote is **ready**: `ready` line, it glances at the bottom edge, a small arrow bobs there (the status line hides meanwhile).
- Keyboard out when ready: **good** (no need ever went empty) -> the outside shows, Mote looks around, turns and waves (`^ ^`, rocking), says the **goodbye**, hops off to the right, and the ending screen fades in (count +1; tests don't count). **Not yet** (a need went empty once) -> it peeks and shrinks back, `not-yet` line; after the next nap it asks again and goes out regardless.
- The goodbye asks the mind with its whole life (`allmem=1`), the hello it hatched to and its two most frequent favourite things (ball, berry, petted, held, naps), waits up to 7 s, and adds "Bye." if missing. Fallback: "Thank you for the warm things. Bye."
- Once it is going out, touches, light and needs are ignored, and the outside stays even if the keyboard is closed.
- The outside is restyled: pale sky, sun (moon when dark), soft hills, a meadow with a sandy path, two round trees, a few flowers.
- `mote leave`: pretend keyboard and light; not-yet, then the good ending and the ending screen, with screenshots. On the N810: both endings behaved, mind lines 1.7-2.0 s, 18-19 fps.

## Item 9: hello through the mind (done)

- While the egg hears a voice, the audio streams to the mind as in step 6. When it hatches, the hello goes to speech recognition (`trigger=heard`; no onode change). Its words become Mote's first word (sent as `first=` from then on) and a memory (`first heard "hello, little one"`); the first line starts with a hatchling's try at it ("Hel... lo?").
- Skipped (device-only hello kept) if no words come back within `HELLO_ASR_WAIT` (4 s), if longer than 6 words, or if a word is on `HELLO_SKIP`. The personality always comes from the device's measurement.
- Timing: the hello is sent with `wordsonly=1`, so mote-mind only recognizes it (no reply line): words back in about 1 s, the first line about 3 s after hatching. **mote-mind updated on onode 2026-12-09** with Rose's OK (previous version kept as `/usr/local/bin/mote-mind.item4.bak`; the original is still `mote-mind.bak`). An older mote-mind ignores `wordsonly` and still works, just slower.
- Turn it off: `HELLO_MIND = False`.
- Test: `mote egg /home/user/mote/hello-test.wav` plays a recorded "Hello little one" (Windows speech voice, 8 kHz) into the egg. With the mind: heard as "Hello, little one.", line "Hel... lo? Big warm sound made me come out. I talk a lot." With `nomind`: the fallback line at once. A real room sound reaching the egg first was recognized as no words, and the device-only line was used, as intended.

## Rehearsal 1 fixes (2026-12-09, before class)

- Rose's notes: low sleep now always says "I'm getting sleepy... can you turn off the lights?" (fixed line, `say=2` in the event table); lamp off shows an arrow pointing straight up at the top-left corner with "light sensor"; an early wake always says "I need more sleep." (`woke-early`); the ball has a soft highlight instead of the white stripe (it read as a slash).
- From the log: growth kept dropping back to 0 in fast mode because a need staying empty cost -1 every 2.5 s; now -1 per 20 s of real time (`EMPTY_GROW_EVERY`). Lines queued before going out were said instead of the goodbye, and the goodbye took over 7 s (whole life, repeats included): now only the goodbye is said once it goes out, the goodbye sends each memory once (newest 20), and waits up to 10 s. Retested: goodbye in 1.9 s.
- The lamp switches back on at sunrise (a new day), so the next nap needs the lamp off again; the sleepy line asks for it.

## Not working / open

- All four needs start at 5 and run at the same speed, so hunger, play and sleep go low together. As specified; can stagger if rehearsal shows it's confusing.
- Asleep or drowsy, a tap on the bowl or ball bounces it but feeds nothing (the spec doesn't say).
- The status line along the bottom (`SHOW_DEBUG`) is on; to ask Rose whether visitors should see it.
- The hello thresholds (`HELLO_QUIET`, `HELLO_LOUD`) come from October's quiet-booth numbers; tune them in the showcase room.
- Test steps now count from when the room appears (startup takes 5-9 s with the mind connecting).
- Before the showcase run a full `mote fast` and a full `mote` with real hands: I could only drive the steps with pretend light and keyboard readings. (Where the N810 is now the sensor reads 0, so it would fall asleep at once.)
- The old test modes (`clap`, `hide`, `voice`) need the clap/voice switches on.
