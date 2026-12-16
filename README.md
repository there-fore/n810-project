# Mote

A small creature that lives in a Nokia N810 (2007). You say hello to an egg, look after what hatches until it's grown, then let it go out into the world.

Mote uses the device's own sensors: the touch screen, the light sensor, the microphone and the sliding keyboard. A language model on my own cloud server gives it a voice, writing every line it says for the person holding it.

Made by Rose Chan ([@there-fore](https://github.com/there-fore)) for PSAM 5600 *Small Linux Devices, Large Language Models* at Parsons, Fall 2026. It was shown at the final showcase on 9 December 2026.

| | |
|---|---|
| ![The N810 in my hand: Mote, still in its shell, says "I'm getting sleepy... can you turn off the lights?"](docs/images/photo-sleepy.jpg) | ![A finger reaches for the ball while Mote thinks about a berry](docs/images/photo-berry.jpg) |
| ![The keyboard slid out: Mote outside on the path, "So much bright out there!"](docs/images/photo-outside.jpg) | ![Asleep under a dark window, the light sensor covered by a thumb](docs/images/photo-asleep.jpg) |

*Mote running on the N810, 15 December 2026. Photos cropped to the device.*

**Screenshots, step by step:**

| | | |
|---|---|---|
| ![The egg: "Say hello so it knows your voice."](docs/images/01-egg.png) | ![Just hatched, in its shell: "Hel... lo? You hear a big voice. It made me feel small."](docs/images/02-first-words.png) | ![Out of the shell: "I feel tiny. Hello sound makes me wiggle a lot."](docs/images/03-hatched.png) |
| 1. Say hello to the egg | 2. It hatches; your hello is its first word | 3. It climbs out of the shell |
| ![A thought bubble shows a berry](docs/images/04-wants-a-berry.png) | ![After the berry: "My little tummy felt happy and full."](docs/images/05-fed.png) | ![A thought bubble shows a heart](docs/images/06-wants-affection.png) |
| 4. It wants a berry: tap the bowl | 5. Fed. Every line comes from the model | 6. It wants affection: pet or hold it |
| ![Lamp off: the room dims and an arrow points to the light sensor](docs/images/07-lamp-off.png) | ![Asleep: the moon in the window](docs/images/08-asleep.png) | ![Morning, a size bigger: "Sun is bright I feel big and soft."](docs/images/09-morning.png) |
| 7. Lamp off; the arrow points to the light sensor | 8. Sensor covered: it sleeps under the moon | 9. The sun rises and it wakes up bigger |
| ![Woken too early: "I need more sleep."](docs/images/10-woken-early.png) | ![Grown: an arrow points down to the keyboard](docs/images/11-ready.png) | ![Outside: "It feels warm and big outside you. I want to see."](docs/images/12-outside.png) |
| 10. Woken too early | 11. Grown: slide out the keyboard | 12. It steps outside |
| ![The goodbye: "I feel new. I went where I wanted to go. Bye."](docs/images/13-goodbye.png) | ![The ending screen: "Mote no. 1 has gone out into the world."](docs/images/14-ending.png) | ![The title screen: "Something is about to hatch."](docs/images/00-title.png) |
| 13. Its goodbye, written from its life | 14. The ending, with credits | Then the title, for the next visitor |

*These screenshots are from the N810's screen (800×480), taken by Mote's own test modes. The line along the bottom shows Mote's readings (personality, the four needs, growth, trust, day) and the mind's status. It is a debug line, and it was on at the showcase.*

## What a visitor does (about 3–4 minutes)

1. **Title screen.** "Something is about to hatch." Tap to begin.
2. **Say hello to the egg.** It listens for 8 seconds, then cracks and hatches. *How* you said hello (quiet, loud, long or short) sets its personality and colour. *What* you said, recognized by speech recognition, becomes its first word ("Hel... lo?") and its first memory.
3. **Meet its needs.** A thought bubble shows what it wants: a berry (tap the bowl), the ball (tap it), sleep, or affection (pet it or hold your finger on it). Too much of anything makes it feel sick.
4. **Put it to sleep.** When it gets sleepy it asks you to turn off the lights, and an arrow points at the light sensor. Tap the lamp off and cover the sensor with your thumb. The moon crosses the window, the sun rises, and Mote wakes up a size bigger. Wake it too early and it says "I need more sleep"; wake it three times and it gets angry.
5. **Let it go.** After two sleeps it's grown and looks toward the keyboard. Slide the keyboard out: Mote steps outside, waves, and says a goodbye made from its whole life. If one of its needs ever ran empty, it says "not yet" and stays one more day.
6. **Ending screen,** with a count of how many Motes have gone out. Then it resets for the next person.

## Where the AI is, and where it isn't

- **Fixed rules on the device** run the needs, growth, naps and endings, so the piece behaves the same every time. Touch, light and drawing never wait for the network.
- **A language model writes every line Mote says** for this visitor, from their hello, this Mote's personality and its memories. Lines come back in about 2 seconds, between moments, so the wait reads as thinking rather than lag.
- **Speech recognition** turns the visitor's hello into Mote's first word.
- **It still works offline.** Every line has a written fallback on the device, so Mote carries on if the network drops.
- **The personality is not AI.** The N810 measures the hello's loudness and length itself.

## Models

**Co-authors of the code** (see the `Co-Authored-By:` trailers in the commit history):
- **Claude Opus 5.5** (Anthropic), through Claude Code, co-wrote almost all of the code and the notes.
- **Claude Haiku 5.5** (Anthropic) co-wrote three commits.

**Models Mote uses while it runs,** self-hosted on my Oracle Cloud node:
- **Gemma 4 E2B** (Google, 4-bit GGUF) writes Mote's lines.
- **Qwen3-ASR 0.6B** (Alibaba, GGUF) recognizes the visitor's hello.

Both run through [llamatalk](onode/llamatalk/run.sh) (llama.cpp servers) on the node, listening on `127.0.0.1` only.

## How it's built

```
 Nokia N810 (Maemo 4.1 Diablo, ARM11 400 MHz)          Oracle Cloud node (Ubuntu 24.04, Ampere)
 ┌────────────────────────────────────────┐            ┌──────────────────────────────────────┐
 │ mote.py  Python 2.5 + pygame 1.7       │  one open  │ mote-mind  (Python 3)                │
 │  - draws at ~20 frames a second        │  ssh conn. │  - speech -> Qwen3-ASR   :8091       │
 │  - touch, light sensor, mic, keyboard  │ ─────────► │  - state + memories -> Gemma 4 E2B   │
 │  - needs, naps, growth, endings        │ ◄───────── │      :8092 -> one short line         │
 │  - a fallback line for every event     │  one line  │                                      │
 └────────────────────────────────────────┘            └──────────────────────────────────────┘
```

- **[mote/mote.py](mote/mote.py)** is the whole app on the device, in one file. Still parts of the picture are drawn once and reused, and only the areas that change are redrawn, so it keeps about 20 frames a second on a 400 MHz processor. The mic streams the hello to the node while the person is still talking, so the first word is back about a second after they stop.
- **[mote/mote-mind](mote/mote-mind)** is a small helper on the node. The N810 starts it once over SSH and keeps the connection open, because each new SSH connection costs the N810 about 3 seconds. It reads one request per line and answers with one line.
- **[MOTE-REDESIGN.md](MOTE-REDESIGN.md)** is the build spec for the showcase version. [mote-redesign-handover.md](mote-redesign-handover.md) records what was built, item by item, and what was measured.

## Setting it up

You need:
- a Nokia N810 with SSH and Python 2.5 + pygame. [N810-setup.md](N810-setup.md) covers reflashing, the archived Maemo repositories, SSH with old key types, and Wi-Fi.
- a Linux server the N810 can reach over SSH, with Python 3. I used Oracle Cloud's free-tier Ampere node; [N810-setup.md](N810-setup.md) covers its setup too.

**1. The mind, on the server**
1. Build [llamatalk](https://github.com/mercurious/llamatalk) and fetch its `asr` and `e2b` model sets. Run it with [onode/llamatalk/run.sh](onode/llamatalk/run.sh), installed as a systemd service with [llamatalk.service](onode/llamatalk/llamatalk.service). It serves Qwen3-ASR on port 8091 and Gemma 4 E2B on port 8092, both on `127.0.0.1`.
2. Copy [mote/mote-mind](mote/mote-mind) to `/usr/local/bin/mote-mind` and make it executable.
3. On the N810, add an SSH host named `onode2` for the server, for both `root` and `user`, with key login ([CHEATSHEET.md](CHEATSHEET.md) has the details). Test it with `ssh onode2 mote-mind`, then type `trigger=hello` and press Enter. The answer should be `ready`.

**2. Mote, on the N810**
1. Copy these into `/tmp/mote-install` on the N810: `mote/mote.py`, `mote/mote-launch.sh`, `mote/mote.desktop` and the three `mote/icons/mote-*.png`.
2. As root, run `sh mote/install-mote.sh`. This puts Mote in `/home/user/mote`, adds **Menu → Extras → Mote**, and adds the `mote` command.
3. Start it from the menu, or type `mote` in X Terminal. Each run's log goes to `/home/user/mote/logs`.

To try it without a server, start it anyway: Mote uses its written fallback lines.

**Useful commands on the N810**
- `mote fast` runs a short version: needs drain four times faster, naps take 2 seconds, and one sleep grows it up. Good for rehearsing.
- `python2.5 mote.py room`, `nap`, `egg`, `leave` or `screens` run scripted tests with pretend sensor readings and save screenshots to `/home/user/mote/snaps`.
- `echo 0 > /home/user/mote/count` resets the count shown on the ending screen.

## Known behaviour and what doesn't work

- **The room needs light.** Mote sleeps whenever the light sensor reads dark. Below about 5 lux it never wakes up, so a dim room ends the piece. The sensor is on the top-left of the device's face.
- **The hello thresholds are guesses.** The quiet/loud levels come from a quiet booth in October and were not tuned in the showcase room, so most hellos may land in the same personality.
- **The four needs drain at the same speed,** so hunger, play and sleep tend to go low together.
- **While it's asleep or drowsy,** tapping the bowl or ball bounces it but feeds nothing.
- **The debug line** along the bottom of the screen is on. It's useful for me and a bit cluttered for visitors.
- **It depends on Wi-Fi to the node.** Without it the fallback lines still play, but the hello no longer becomes its first word and the goodbye isn't personal.
- **Older test modes** (`clap`, `hide`, `voice`) need switches turned on at the top of `mote.py`. Clapping and voice after hatching were cut from the showcase version.

## How the project got here

- **September–October.** I brought up a 2007 N810: reflashed it, found archived Maemo repositories, got SSH working with old key types, and linked it to my Oracle node. I probed every sensor ([probes/SENSORS.md](probes/SENSORS.md)).
- **15 October, first direction.** The first concept was an "Environmental Vibe DJ" that turns room readings into live-coded music ([PROJECT.md](PROJECT.md)).
- **25–28 October.** A creature demo built to show off the sensors ([CREATURE.md](CREATURE.md)) became the project: a blob that sleeps when the light is covered, likes being petted, is startled by claps, and speaks through Gemma on the node. That was build steps 1 to 5, PRs #11 to #15.
- **November.** No commits.
- **December.** I redesigned it for the showcase with an egg, a hello, needs, naps, growth and a goodbye ([MOTE-REDESIGN.md](MOTE-REDESIGN.md), PR #17). After my rehearsal on 9 December I fixed what I found: the sleepy prompt, the light-sensor arrow, "I need more sleep", the growth counter, the ball, and the goodbye.

## Attribution and transcripts

All work was co-authored with the models named above, following the course's [attribution convention](https://github.com/mfadt/sld-fall-2026/blob/main/ATTRIBUTION.md). Every commit a model contributed to carries a `Co-Authored-By:` trailer. The two commits without one, `34c90e2` and `f9051cd`, were my own uploads.

I directed the work through Claude Code sessions. Each feature was a branch and a pull request, and every PR description says what was asked and what was tested. The running notes, [HANDOVER.md](HANDOVER.md) and [mote-redesign-handover.md](mote-redesign-handover.md), record the decisions, the dead ends and the measurements.

### How I directed the model

I didn't publish the raw session logs, because they contain my email and server addresses. This is what they show:

- **How I worked.** The showcase version was built from one written spec, [MOTE-REDESIGN.md](MOTE-REDESIGN.md), one item at a time. After each item, Claude:
  - committed and pushed it
  - installed it on the N810, with my OK
  - tested it with scripted screenshots
  - wrote up the result in [mote-redesign-handover.md](mote-redesign-handover.md)

  I reviewed each item before the next one started.
- **Rules I set.**
  - Ask before installing or changing anything on the N810 or the server.
  - Ask before deciding anything the spec doesn't cover.
  - Keep about 20 frames a second.
  - If a shape doesn't look right at the N810's size, show me options rather than guess.
- **Corrections from my rehearsal (9 December).**
  - Mote should *say* it's sleepy and ask for the lights off.
  - The arrow should point at the light sensor, with a small label.
  - Mote should say "I need more sleep" when woken early.
  - The growth counter was stuck between 0 and 1.
  - The ball had a stripe through it.
- **Dead ends.**
  - The Vibe DJ concept.
  - OpenCode on the node, too heavy for plain questions.
  - USB networking to the N810, which was parked for Wi-Fi.
  - Clapping and talking to Mote after it hatches, cut for the showcase.

## For PSAM 5600: the learning outcomes

| Outcome | Where it shows in this project |
|---|---|
| 1. Linux commands and operations | Reflashing a Maemo device, archived package repositories, SSH with legacy key exchange, reading sensors from `/sys`, a GStreamer mic pipeline, systemd services on the node, shell install scripts ([N810-setup.md](N810-setup.md), [CHEATSHEET.md](CHEATSHEET.md), [probes/](probes/)) |
| 2. What LLMs can do for code | Claude Opus 5.5 wrote Python 2.5 for a 2007 device: no `with`, no modern libraries, a 512 KB temp folder, 20 fps on 400 MHz. I measured where it was reliable and where it needed checking on the real device |
| 3. Bootstrapping and harnessing a model | A written spec ([MOTE-REDESIGN.md](MOTE-REDESIGN.md)) built one item at a time, each one installed and tested on the N810 before the next. Handover notes carry context between sessions. Standing rules required asking before touching the device or the server. Scripted test modes let the model check its own work with screenshots |
| 4. Understanding generated code | The handover explains every item in plain sentences, with what was measured. I reviewed each PR and directed fixes from my own rehearsal notes |
| 5. Policy and ethics | Self-hosted models, so no visitor's voice goes to a third-party AI company: the hello travels over SSH to my own server, is recognized in memory and is never saved as audio (the recognized words are written to the N810's run log). Fixed rules decide what happens and the model only speaks, so the AI can't break the experience, and every line has a non-AI fallback. Model use is disclosed in this README and in every commit |

## Licence

MIT, the same licence as the course repo: anyone may reuse, change or share the code, as long as the copyright notice stays with it. See [LICENSE](LICENSE).

## Code of conduct

This project follows a [Code of Conduct](CODE_OF_CONDUCT.md) adapted from the course's (Contributor Covenant 2.0).
