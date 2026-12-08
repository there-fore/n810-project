# Mote redesign: handover

Build of [MOTE-REDESIGN.md](MOTE-REDESIGN.md) for the 9 Dec showcase, on branch `feat/mote-step6`. Code: [mote/mote.py](mote/mote.py) (N810), [mote/mote-mind](mote/mote-mind) (onode).

**Run it on the N810:** `mote fast` in X Terminal (rehearsal speed) or `mote` (normal). Quit: tap **exit**, top right. Logs: `/home/user/mote/logs`.
**Update the N810 from the laptop:** copy `mote.py mote-launch.sh mote.desktop install-mote.sh icons/mote-*.png` to `n810:/tmp/mote-install/`, then `ssh n810 sh /tmp/mote-install/install-mote.sh`. The previous `mote.py` is kept as `/home/user/mote/mote.py.bak`.
**Rose's OKs (2026-12-08):** install each item's build on the N810; install a new `mote-mind` on onode once at item 4 (old one kept as `mote-mind.bak`).

## Status

| # | Item | State |
|---|---|---|
| 1 | Groundwork | **Done** 2026-12-08 |
| 2 | New look | next |
| 3 | Room and needs | |
| 4 | Mind lines for every event | |
| 5 | Title and ending screens | |
| 6 | Nap | |
| 7 | Egg, hello, personality | |
| 8 | Growth, days, ending | |
| 9 | Hello through the mind | |

## Item 1: groundwork (done)

- Settings block at the top of `mote.py`: needs, naps, growth, personalities, switches (`CLAP_ON`, `VOICE_AFTER_HATCH`, `MOOD_LINES`, `SHOW_DEBUG`).
- `EVENT_TABLE`: one row per event (expression, chirp, memory, say?, what happened, fallback line). `Mote.event(name)` runs a row.
- `Need` class, four instances. Run down while awake; low/empty fire `low-*` / `empty-*` events; `feed_need()` handles met and too-much. Petting (first gain of a session) and holding refill affection.
- Personality: random for now (item 7 sets it from the hello). Sets colour (used from item 2) and the rule tweaks.
- `mote fast`: needs x4, naps 2 s, grown after 1 sleep.
- Clap startle and listening are off; the mic isn't started at all (saves ~17% CPU). It comes back only for the hello at the egg (item 7).
- Mood-change lines are off (`MOOD_LINES`); Part 3b doesn't list them.
- Tested on the N810 (`fast 40`): 20 fps, 21-22% CPU. Needs ran down, low lines fell back to the device lines (the old mote-mind doesn't know the new triggers yet: item 4).

## Not working / open

- All four needs start at 5 and run at the same speed, so hunger, play and sleep go low together. As specified; can stagger if rehearsal shows it's confusing.
- The old test modes (`clap`, `hide`, `voice`) need the clap/voice switches on.
