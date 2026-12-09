# Project card update: Mote (9 Dec 2026)

**Rose Chan · PSAM 5600 Small Linux Devices, Large Language Models · Parsons, Fall 2026**

**Mote** is a small creature that lives in a Nokia N810 (2007). A visitor picks up the device, says hello to an egg, and looks after what hatches until it is grown and ready to go out into the world. The device's own sensors are the way in: touch, the light sensor, the mic and the sliding keyboard. A language model on my own server gives Mote its voice.

## What a visitor does (about 3-4 minutes)

1. **Title screen:** "Something is about to hatch." Tap to begin.
2. **Say hello to the egg.** Mote listens for 8 seconds, then cracks and hatches. How you said hello (quiet, loud, long or short) sets its personality and colour, and its first line tells you so. Your words become its first word and its first memory.
3. **Meet its needs.** A thought bubble shows what it wants: a berry (tap the bowl), the ball (tap it), sleep, or affection (pet or hold it). Too much of anything makes it feel sick.
4. **Put it to sleep.** Turn off the lamp and cover the light sensor with your thumb. The moon crosses the window, the sun rises, and Mote wakes up a size bigger. Wake it too early and it is groggy; wake it three times and it gets angry.
5. **Let it go.** After two sleeps it is grown and looks at the bottom edge. Slide out the keyboard: it steps outside, waves, and says a goodbye made from its own life. If a need ever ran empty, it says "not yet" and stays one more day.
6. **Ending screen** with a running count of the Motes sent out; then it resets for the next person.

## Where the AI is, and where it isn't

- **Fixed rules on the device** (needs, growth, naps, endings) keep the experience reliable. Every reaction is instant, on the N810.
- **The model makes it personal:** every line Mote says is written for this visitor, from their hello, this Mote's personality and its memories. The goodbye is written from its whole life.
- **Speech recognition** turns the hello into Mote's first word.
- **It works offline too:** every line has a fallback on the device, so the piece still runs if the network drops.

## How it's built

- **Device:** Nokia N810, Maemo (Diablo), Python 2.5 + pygame 1.7. Watercolour-style drawing in the spirit of The School of Life's blobs, at about 20 frames a second on a 400 MHz ARM11.
- **Mind:** Gemma 4 E2B and Qwen3-ASR on my own Oracle Cloud server, over one SSH connection. A line comes back in about 2 seconds.
- **Code:** co-written with Claude Opus 5.5 (Anthropic). Repo: `there-fore/n810-project`, branch `feat/mote-step6`. Build spec: [MOTE-REDESIGN.md](MOTE-REDESIGN.md); sensors and the mind connection: [CREATURE.md](CREATURE.md).

## What I learned

- **Instant feel, slow mind.** Touch, light and drawing never wait on the network; the model only speaks between moments, so a 2-second reply feels like thinking, not lag.
- **An old device's limits shaped the design.** No accelerometer, a 512 KB temp folder and a slow processor made every frame count: still things are drawn once, and the wobble is worked out at startup.
- **Rules for reliability, the model for meaning.** Fixed rules make the demo work every time; the model makes each Mote different.

## Next

- Tune the hello thresholds and the light levels in a real room, and see whether visitors find each step without being told.
