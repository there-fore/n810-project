# Mote, the October creature demo (Python 2.5 + pygame 1.7.1 on the N810).
# Build steps 1-5: a blob that breathes and blinks, sleeps when the light
# sensor is covered, feels touch (poke, pet, hold) with trust and moods,
# peeks into the outside room when the keyboard (the door) slides out,
# hears claps (startles and hides), chirps, and says short lines that its
# mind on onode writes (mote-mind) at the boundaries between moments.
# Thresholds are from CREATURE.md ("Affordance -> behaviour").
# Usage (on the N810, as user):  DISPLAY=:0 python2.5 mote.py [test|touch|door|clap|mind|...] [raw] [nomind] [secs]
#   test  = timed COVER / UNCOVER prompts, then a summary of reaction times
#   touch = timed POKE / PET / HOLD prompts, then a summary of what Mote felt
#   annoy = timed prompts to poke Mote fast, twice (checks the annoyed look)
#   hold  = timed prompts to hold Mote, then pet and hold (checks the held look)
#   door  = timed prompts to slide the keyboard out and in, then a summary
#   clap  = timed prompts to clap, talk, hold and sleep, then a summary
#   hide  = timed prompts to clap, then hold Mote while it hides (twice)
#   show  = Mote is startled on cue 3 times (no clapping), to watch the look
#   mind  = the demo script with the mind: wake, pet, clap, door, goodnight
#   nomind = don't connect to the mind (fallback lines only)
#   raw   = log every touch event pygame delivers
#   secs  = quit after this many seconds (default: run until the top-right
#           corner is tapped, or Esc / q is pressed)
#   fast  = rehearsal mode: needs run down 4x faster, naps take 2 s, the
#           ending comes after 1 sleep (MOTE-REDESIGN.md, ground rule 6)
import os, sys, time, math, random, array, wave, signal, threading, subprocess, Queue
import pygame
from pygame.locals import *

# ===== Showcase settings (MOTE-REDESIGN.md). Tune here, one line each. =====
CLAP_ON = False            # clap startle: off for the showcase (room chatter)
VOICE_AFTER_HATCH = False  # listen for speech after hatching: off for the showcase
MOOD_LINES = False         # say a line when the mood band changes (old demo)
SHOW_DEBUG = True          # the small status line along the bottom edge

# Needs (Part 4): each 0..NEED_MAX, low at NEED_LOW or below, empty at 0
NEED_MAX = 10
NEED_START = 5
NEED_LOW = 3
NEED_FULL = 9              # refilling a need at or above this is "too much"
TOO_MUCH_DROP = 2          # ...which drops that need by this
# (name, seconds per -1, refill amount, picture in the thought bubble)
NEEDS = [('hunger', 10.0, 4, 'berry'),
         ('play', 10.0, 4, 'ball'),
         ('sleep', 10.0, NEED_MAX, 'moon'),
         ('affection', 20.0, 1, 'heart')]
PLAY_SLEEP_COST = 1        # each play also costs this much sleep
NEED_SPEED = 1.0           # needs run down this many times faster (fast mode: 4)

# Naps, growth and days (Parts 2 and 4)
NAP_FIRST = 8.0            # s covered (lamp off) for the 1st nap...
NAP_LATER = 5.0            # ...and for later ones
NAPS_TO_GROW = 2           # completed naps -> grown, asks to go outside
GROW_MAX = 10
EMPTY_GROW_EVERY = 20.0    # s a need stays empty -> growth -1
NAP_GROW = 2               # growth per completed nap
# (a nap is counted from falling asleep, 2 s after covering, with the lamp off)
SUNRISE_TIME = 2.0         # s: after a nap the sun rises and the room brightens
OVERSLEEP = 4.0            # s still covered after sunrise -> wakes groggy
EARLY_ANGRY = 3            # the 3rd early wake makes it angry...
ANGRY_TRUST = -2           # ...trust -2...
NAP_BLOCK = 20.0           # ...and it won't nap for this many s
LAMP_DIM = 0.4             # how dark the room is with the lamp off (0..1)
READY_DELAY = 6.0          # s after the last sunrise before it asks to go out
GOODBYE_WAIT = 10.0        # s: the goodbye may take the mind longer (whole life)
LEAVE_SPEED = 260          # px/s: it hops away out of the picture
SENSOR_AT = (8, 2)         # px: the hint's top-left: its arrow points up at the light sensor

# Title and ending screens (Part 5): draft text for Rose to edit.
# (text, font size, y, style): style b = bold, i = italic, p = the pulsing prompt
TITLE_LINES = [
    ('MOTE', 110, 190, 'b'),
    ('Something is about to hatch.', 36, 262, ''),
    ("Look after it until it's ready to go outside.", 36, 300, ''),
    ('tap to begin', 36, 372, 'ip'),
    ('Rose Chan  \xb7  Small Linux Devices, Large Language Models  \xb7  Parsons, Fall 2026', 22, 450, ''),
]
ENDING_LINES = [
    ('Thank you for looking after Mote.', 36, 44, ''),
    ('Mote no. %(count)d has gone out into the world.', 40, 86, 'b'),
    ('The end.', 36, 128, ''),
    ('Designed by Rose Chan', 24, 196, ''),
    ('Code co-written with Claude Opus 5.5 (Anthropic)', 24, 224, ''),
    ("Mote's voice: Gemma 4 E2B, running on Rose's own Oracle Cloud server", 24, 252, ''),
    ('Nokia N810 (2007)  \xb7  Maemo  \xb7  Python + pygame', 24, 280, ''),
    ('PSAM 5600 Small Linux Devices, Large Language Models', 24, 308, ''),
    ('Instructor: David Carroll  \xb7  Parsons School of Design  \xb7  Fall 2026', 24, 336, ''),
    ('tap to hatch a new Mote', 36, 412, 'ip'),
]
ENDING_TIMEOUT = 20.0      # s: no tap on the ending screen -> the title
IDLE_RESET = 60.0          # s: nobody touching Mote at all -> the title
SCREEN_GUARD = 0.8         # s: taps this soon after a screen appears are ignored
FADE_TIME = 0.8            # s: the title fades into the room
COUNT_PATH = '/home/user/mote/count'   # Motes sent out (survives restarts)
EGG_COLOR = (234, 216, 180)
SHELL_COLOR = (246, 240, 228)   # the half-shell: paler, so a yellow Mote shows in it

# Personalities (Part 3a). Colour: pale watercolour tones. Rule tweaks:
# rate = need -> seconds per -1, refill = need -> refill amount,
# out_after = needs met before it climbs out of the shell,
# talk_gap = s between unprompted lines, nap_extra = s added to each nap
PERSONALITIES = {
    'shy':     {'color': (170, 184, 200), 'refill': {'affection': 2}, 'out_after': 3},
    'playful': {'color': (226, 196, 120), 'rate': {'play': 7.0}, 'refill': {'play': 5}},
    'chatty':  {'color': (222, 170, 176), 'talk_gap': 3.0},
    'quiet':   {'color': (150, 204, 196), 'rate': {'sleep': 7.0}, 'nap_extra': 2.0},
}
PERSONALITY_ORDER = ['shy', 'playful', 'chatty', 'quiet']

# The egg and the hello (Part 2 steps 1-3, Part 3a)
EGG_H = 150                # px: the egg in the room
HELLO_PROMPT = 'Say hello so it knows your voice.'
HELLO_WAIT = 8.0           # s: the egg listens this long for a hello
HELLO_TAPS = 3             # taps (cracks) that hatch it without a voice
HELLO_LONG = 0.8           # s of voice: at least this long -> long (chatty)
HELLO_QUIET = 60           # voice level above the room's: below this -> quiet (shy)
HELLO_LOUD = 180           # ...above this -> loud (playful). Voice measured 50-240
# the hello -> personality (None = random)
HELLO_PERSONALITY = {'quiet': 'shy', 'loud': 'playful', 'long': 'chatty',
                     'short': 'quiet', 'nothing': None}
HELLO_MIND = True          # item 9: the hello goes to speech recognition (first word)
HELLO_ASR_WAIT = 4.0       # s: no words back by then -> device-only hello
HELLO_MAX_WORDS = 6        # longer than this isn't a hello: skipped
HELLO_SKIP = ['fuck', 'shit', 'bitch', 'cunt', 'dick', 'kill', 'die', 'stupid', 'ugly', 'hate']
SIZE_MIN = 0.5             # size at hatching (growth 0); full size at GROW_MAX
SHELL_SINK = 26            # px: Mote sits this far down in its half-shell...
DUCK = 32                  # ...and ducks this much further when petted there
OUT_DELAY = 1.3            # s after the last need met before it climbs out
OUT_AFTER = 2              # needs met before it climbs out of the shell
TALK_GAP = 4.0             # s: unprompted lines at least this far apart

# The event table (ground rule 1). One row per event:
#   expression and seconds it shows (0 = until changed), chirp, memory text,
#   say (1 = ask the mind for a line), what happened (for the mind),
#   fallback line (said when the mind is slow or off).
# New events are a row here, not new code.
def ev(expr, secs, chirp, memory, say, what, line):
    return {'expr': expr, 'secs': secs, 'chirp': chirp, 'memory': memory,
            'say': say, 'what': what, 'line': line}

EVENT_TABLE = {
    'low-hunger': ev(None, 0, None, 'felt hungry', 1,
        'your tummy feels empty. Ask for something from the bowl',
        "My tummy is empty. Is something in the bowl?"),
    'low-play': ev(None, 0, None, 'felt wiggly', 1,
        'you feel wiggly. Ask to play with the round bouncy thing on the floor',
        "Something round over there. Can I?"),
    'low-sleep': ev(None, 0, None, 'felt sleepy', 2,          # 2 = always this line
        'you feel very sleepy. Ask for the tall light to go off so you can sleep',
        "I'm getting sleepy... can you turn off the lights?"),
    'low-affection': ev(None, 0, None, 'felt lonely', 1,
        'you feel lonely. Ask to be stroked gently',
        "Will you pet me? Just a little?"),
    'met-hunger': ev('eat', 1.2, 'crunch', 'ate a berry', 1,
        'you just ate a crunchy little berry from the bowl',
        "Crunchy! That was good."),
    'met-play': ev('play', 1.6, 'boing', 'played with the ball', 1,
        'you chased the round bouncy thing and batted it back',
        "Again! The round thing bounces!"),
    'met-affection': ev(None, 0, None, 'was petted', 1,
        'you were stroked gently and feel warm',
        "That's nice. Your touch is warm."),
    'much-hunger': ev('ugh', 1.5, 'ugh', 'ate too much', 1,
        'you were given food but you were already full, and it made you feel sick',
        "Ugh. No more. I'm full."),
    'much-play': ev('ugh', 1.5, 'ugh', 'played too much', 1,
        'you were made to play but you were already worn out from playing',
        "No more ball. I'm tired of it."),
    'much-affection': ev('ugh', 1.5, 'ugh', 'was smothered', 1,
        'you were petted far too much and felt squashed',
        "Too much! I need some space."),
    'empty-hunger': ev('sad', 2.0, 'whimper', 'was very hungry', 0, '', ''),
    'empty-play': ev('sad', 2.0, 'whimper', 'was very bored', 0, '', ''),
    'empty-sleep': ev('sad', 2.0, 'whimper', 'was very tired', 0, '', ''),
    'empty-affection': ev('sad', 2.0, 'whimper', 'was very lonely', 0, '', ''),
    'poke': ev('flinch', 0.4, 'eep', 'poked', 0, '', ''),
    'annoyed': ev('annoyed', 2.0, 'grr', 'poked a lot', 0, '', ''),
    'hold': ev('calm', 0, 'purr', 'held', 0, '', ''),
    'hatched-quiet': ev('hop', 1.0, 'wow', 'hatched to a quiet hello', 1,
        'you just hatched. The first voice you heard said hello very quietly, so you are quiet and shy too. Tell them their voice made you this way',
        "You sound quiet. I'm quiet too."),
    'hatched-loud': ev('hop', 1.0, 'wow', 'hatched to a loud hello', 1,
        'you just hatched. The first voice you heard said hello loudly, so you are loud and playful too. Tell them their voice made you this way',
        "You're loud! I'm loud too!"),
    'hatched-long': ev('hop', 1.0, 'wow', 'hatched to a long hello', 1,
        'you just hatched. The first voice you heard talked for a long time, so you want to talk a lot too. Tell them their voice made you this way',
        "You talk a lot. I want to talk too."),
    'hatched-short': ev('hop', 1.0, 'wow', 'hatched to a little hello', 1,
        'you just hatched. The first voice you heard said just a little hello, so you like little things too. Tell them their voice made you this way',
        "Just a little hello. I like little."),
    'hatched-nothing': ev('hop', 1.0, 'wow', 'hatched in the quiet', 1,
        'you just hatched but you could not hear any voice. Say you could not hear them, and that you are curious',
        "I couldn't hear you. I'm curious!"),
    'duck': ev('duck', 1.2, 'eep', None, 0, '', ''),
    'out-shell': ev('hop', 1.0, 'wow', 'climbed out of the shell', 1,
        'you climbed out of your eggshell onto the big floor for the first time',
        "I'm out! The floor is so big."),
    'woke-early': ev('groggy', 4.0, 'grumble', 'woke up too early', 2, '',
        "I need more sleep."),
    'groggy': ev('groggy', 4.0, 'grumble', 'woke up too early', 1,
        'you were woken up too early and feel groggy and grumpy',
        "Why is it so dark in here?"),
    'angry': ev('annoyed', 3.0, 'grr', 'was woken again and again', 1,
        'you were woken up early again and again and you are cross',
        "Stop waking me! I'm cross."),
    'sunrise': ev('stretch', 1.5, 'wake', 'slept and grew', 1,
        'you slept all night, the sun came up, and you feel bigger',
        "The sun is back. I feel bigger!"),
    'ready': ev(None, 0, 'wow', 'wanted to go outside', 1,
        'you are grown and want to see what is beyond the door at the bottom edge',
        "What's out there? I think I'm ready."),
    'not-yet': ev('peekout', 2.0, 'peek', 'was too scared to go out', 1,
        'you peeked outside but felt too small and scared to go',
        "Not yet. Can I stay a little longer?"),
    'goodbye': ev('wave', 0, 'say', 'went outside', 1,
        'you are going out into the big world. Say goodbye, made from the things you remember',
        "Thank you for the warm things. Bye."),
}

LUX_PATH = '/sys/devices/platform/i2c_omap.2/i2c-0/0-0029/lux'
LUX_EVERY = 1 / 3.0        # poll light 3 times a second
DARK = 2                   # lux at or below this always counts as covered
BRIGHT = 5                 # lux at or above this can count as uncovered
# Covered and uncovered follow the room: a hand over the sensor in a bright
# room still lets ~7 lux through (108 lux room, 2026-10-28).
ROOM_WINDOW = 10.0         # s: the room's level = brightest uncovered reading this recent
DARK_SHARE = 0.15          # covered = at or below this share of the room's level
BRIGHT_SHARE = 0.3         # uncovered = at or above this share of it
SLEEP_AFTER = 2.0          # covered this long (after drowsy) -> asleep
WAKE_ANIM = 1.0            # eyes take this long to open; dark again -> asleep

SLIDE_PATH = '/sys/devices/platform/gpio-switch/slide/state'
SLIDE_EVERY = 0.1          # poll the keyboard slide 10 times a second
LIGHT_IGNORE = 1.5         # s: ignore light after the keyboard moves (it tilts the device)
OUTSIDE_BRIGHT = 30        # settled lux at or above this -> "saw outside (bright)"
DOOR_TRUST = 2             # seeing outside is what Mote wants most
DOOR_WIPE = 0.6            # s: the door slides open / shut on screen
PEEK_TIME = 3.0            # s: Mote looks around the outside room
MEMORIES = 8               # remember the last this many events

# The mic: gst-launch streams 8 kHz mono 16-bit audio out of fdsink (a named
# pipe with filesink delivered nothing) to a thread that measures each slice.
MIC_CMD = ('exec gst-launch-0.10 dsppcmsrc ! audio/x-raw-int,rate=8000,channels=1 ! '
           'fdsink fd=3 3>&1 >/dev/null 2>&1')   # gst prints status on stdout
MIC_BLOCK = 640            # bytes per DSP buffer (40 ms)
MIC_SLICE = 1600           # bytes per loudness slice (100 ms)
MIC_SKIP = 1               # slices to skip at switch-on (a click)
BASE_WINDOW = 5.0          # s: baseline = median of the quiet slices this recent...
BASE_MIN = 2               # ...once there are at least this many
QUIET_TIMES = 4            # a slice below this x baseline is quiet
CLAP_TIMES = 20            # clap: one slice above this x baseline...
CLAP_FLOOR = 600           # ...and above this (claps measured 946-1350)...
CLAP_FALL = 5              # ...back below this x baseline, or below...
CLAP_DROP = 8              # ...the peak / this (a clap rings on in a big room:
                           # 1428 -> 369 -> 140 -> 68 at school, baseline 8)...
CLAP_SLICES = 3            # ...within this many slices (300 ms); else just loud
CLAP_TRUST = -2
VOICE_TIMES = 4            # voice: slices above this x baseline...
VOICE_FLOOR = 12           # ...and above this (quiet booth: 1-4)...
VOICE_ON = 5               # ...for this many of the last 10 (speech is loud
                           # syllables with gaps: typical 6-11, top 10% ~88)
VOICE_OFF_TIMES = 4        # ends below this x baseline...
VOICE_OFF = 7              # ...for this many slices in a row (0.7 s)...
VOICE_MAX = 60             # ...or after this many slices (6 s)
PREROLL = 5                # slices kept from before it started (0.5 s)
CHUNK_MIN = 2              # send speech to the mind this many slices at a time
ULAW_GAIN = 8              # louder before 8-bit mu-law: N810 speech is quiet
                           # (booth: 9-65 per slice), and mu-law's finest step is 8
HIDE_TIME = 3.0            # s: hides after a clap
HIDE_FOND = 1.5            # s: a fond Mote recovers faster
PEEK_OUT = 1.0             # s: peeks out after hiding
STIR_TIME = 1.0            # s: a clap while asleep makes it stir
SNAP_UNDO = 0.8            # s: a "clap" this soon before the keyboard moves was its snap
SNAP_MUTE = 0.5            # s: ignore the mic this long after the keyboard moves

SOUND_RATE = 22050
CHIRP_MUTE = 0.3           # s: ignore the mic this long after a chirp ends
                           # (the speaker's echo arrives 0.2-0.3 s after it starts)
# chirps: (seconds, start Hz, end Hz, volume, wobble Hz); 0 Hz = a gap
CHIRPS = {
    'wake': [(0.18, 900, 1600, 0.6, 0)],
    'eep':  [(0.08, 1900, 2500, 0.7, 0)],
    'grr':  [(0.3, 220, 180, 0.7, 30)],
    'purr': [(0.35, 420, 480, 0.6, 22)],
    'yelp': [(0.2, 2600, 900, 0.8, 0)],
    'peek': [(0.07, 1300, 1500, 0.5, 0), (0.06, 0, 0, 0, 0), (0.08, 1500, 1900, 0.5, 0)],
    'wow':  [(0.3, 700, 1900, 0.6, 0)],
    'say':  [(0.06, 1000, 1300, 0.5, 0), (0.04, 0, 0, 0, 0), (0.08, 1300, 1100, 0.5, 0)],
    'crunch': [(0.05, 700, 400, 0.7, 70), (0.03, 0, 0, 0, 0), (0.06, 650, 350, 0.7, 70)],
    'boing': [(0.25, 300, 1000, 0.6, 9)],
    'ugh':  [(0.3, 480, 260, 0.6, 14)],
    'grumble': [(0.5, 210, 160, 0.6, 16)],
    'whimper': [(0.4, 950, 620, 0.4, 6)],
    'crack': [(0.04, 2600, 1800, 0.6, 0)],
    'tap':  [(0.05, 1200, 1000, 0.4, 0)],
}

# The mind: one open `ssh onode2 mote-mind` (Gemma E2B on onode writes the lines)
MIND_CMD = ['ssh', '-o', 'BatchMode=yes', '-o', 'ServerAliveInterval=15', 'onode2', 'mote-mind']
MIND_WAIT = 4.0            # s: no line by then -> the fallback line
MIND_WAIT_VOICE = 8.0      # s: the same for speech (sending + recognizing + the line)
VOICE_TRUST = 1            # a reply to a gentle voice
MIND_GAP = TALK_GAP        # s: unprompted lines at least this far apart (personality may change it)
MIND_RETRY = 15.0          # s: reconnect this long after the connection drops
MIND_STALE = 8.0           # s: a wish not sent by then is out of date
AWAKE_FOR_GOODNIGHT = 20.0 # s awake before covering -> goodnight line
SAY_TIME = 4.0             # s a line stays up...
SAY_PER_CHAR = 0.1         # ...plus this per character
SAY_WIDTH = 330            # px: lines wrap at this width
SAY_RIGHT = 40             # px: the speech bubble ends this far right of Mote's middle
# fallback lines, so the whole script works without onode
FALLBACK = {
    'wake': "Oh! The dark is gone.",
    'mood-curious': "You're not so scary.",
    'mood-fond': "I like you. Stay close.",
    'mood-timid': "I'll be small for a bit.",
    'peekout': "Is the loud thing gone?",
    'door-bright': "So much bright out there!",
    'door-dim': "It's dim out there.",
    'goodnight': "Goodnight. You stayed with me.",
    'heard': "Your voice is soft. I like it.",
    'heard-nothing': "Hm? Was that a sound?",
}

def first_try(text):
    # a hatchling's attempt at the first word it heard: "hello" -> "Hel... lo?"
    w = [c for c in text.split()[0] if c.isalpha()]
    if len(w) < 2:
        return ''
    w = ''.join(w).lower()
    h = (len(w) + 1) / 2
    return '%s... %s?' % (w[:h].capitalize(), w[h:])


def clean(text):
    # safe inside one key=value request line
    return str(text).replace('\t', ' ').replace('\n', ' ').replace('|', ' ')


def fallback(trig):
    # the device's own line for a trigger: the event table first
    row = EVENT_TABLE.get(trig)
    if row and row['line']:
        return row['line']
    return FALLBACK.get(trig, "Hm?")


class Need:
    # one need (hunger, play, sleep, affection): only the numbers differ.
    # tick() and change() return what crossed: 'low', 'empty' or None
    def __init__(self, name, every, refill, picture):
        self.name, self.every, self.amount, self.picture = name, every, refill, picture
        self.value = NEED_START
        self.acc = 0.0             # part of the next -1 already run down

    def low(self):
        return self.value <= NEED_LOW

    def empty(self):
        return self.value <= 0

    def full(self):
        return self.value >= NEED_FULL

    def change(self, d):
        old = self.value
        self.value = max(0, min(NEED_MAX, self.value + d))
        if self.value <= 0 < old:
            return 'empty'
        if self.value <= NEED_LOW < old:
            return 'low'
        return None

    def tick(self, dt):
        self.acc += dt * NEED_SPEED / self.every
        out = None
        while self.acc >= 1:
            self.acc -= 1
            out = self.change(-1) or out
        return out

    def refill(self, amount=None):
        # returns 'much' (already full: drops instead), 'met-low' or 'met'
        if self.full():
            self.change(-TOO_MUCH_DROP)
            return 'much'
        was_low = self.low()
        self.change(amount or self.amount)
        self.acc = 0.0
        return was_low and 'met-low' or 'met'

    def __str__(self):
        return '%s %d' % (self.name, self.value)


BUBBLE = (253, 251, 247)   # soft white bubbles...
BUBBLE_SHADOW = (214, 204, 188)   # ...with a faint shadow, no outline
BUBBLE_DOT = (200, 190, 178)
BUBBLE_TEXT = (74, 64, 58) # dark warm grey

POKE_TIME = 0.6            # down and up within this, and still -> poke (taps: 0.05-0.55 s)
STILL = 20                 # px: moved less than this from where it went down
                           # (taps drift 8-9 px, fast ones up to 18)
PET_MOVE = 25              # px: moved this far within PET_QUICK -> pet
PET_QUICK = 0.6            # s (swipes cover 80-200 px in well under this)
PET_FAR = 60               # px: moved this far at any time -> pet
HOLD_TIME = 1.0            # pressed this long without becoming a pet -> hold
                           # (a pressing finger can slowly drift ~30 px)
DROPOUT = 0.1              # s: lifted and back down this fast, nearby, during a
                           # pet or hold, is one touch (light presses drop out)
MARGIN = 40                # px added around Mote's body for touches (aim is off by up to ~30 px)
PET_PX = 300               # px stroked per +1 trust, added up over short swipes
PET_MAX = 3                # most trust one petting session can give
PET_GAP = 2.0              # no petting this long -> the session is over
POKES_ANNOY = 3            # this many pokes...
POKES_WITHIN = 5.0         # ...within this many seconds -> annoyed, trust -1

TRUST_START = 3
MOODS = ((3, 'timid'), (6, 'curious'), (10, 'fond'))     # (highest trust, mood)
MOOD_SCALE = {'timid': 0.85, 'curious': 1.0, 'fond': 1.1}

W, H = 800, 480
FPS_AWAKE = 20
FPS_ASLEEP = 10
QUIT_BOX = Rect(W - 80, 0, 80, 80)
PROMPT_AREA = Rect(0, 0, W, 60)
DEBUG_AREA = Rect(0, H - 40, W, 40)

# The look (Part 1): flat watercolour blobs on warm paper, no outlines
PAPER = (238, 232, 220)
PAPER_SPECKS = 400         # grain: this many 1-2 px specks, a shade off
DUSK = (52, 60, 98)        # night and naps: the room mixes toward this...
DUSK_MIX = 0.62            # ...this far when fully dark
SHADOW = (222, 212, 196)   # Mote's soft shadow on the floor
INK = (62, 52, 48)         # eyes and mouth
BODY_W, BODY_H = 220, 180  # Mote at full size (grown)
BLOB_POINTS = 24           # points around the body's wobbly edge
WOBBLE = 0.035             # how far the edge wobbles (share of the radius)
WASH_LIGHT = 0.22          # the soft wash is this much lighter...
BLOT_DARK = 0.07           # ...and the blots near the edge this much darker
TIMID_PALE = 0.25          # timid: mixed toward white this much
FOND_WARM = (236, 150, 110)
FOND_MIX = 0.15            # fond: a touch warmer and stronger
ANGRY_RED = (196, 112, 104)  # annoyed: the blob turns a dusty red
HEART = (226, 132, 146)    # small flat pink hearts
BG_AWAKE = PAPER           # (older names, still used by the door scene)
BG_ASLEEP = (14, 16, 30)
BODY = (226, 196, 120)
EYE = INK
BLUSH = HEART
TEXT = (90, 78, 70)        # prompts, dark warm grey
DIM_TEXT = (168, 156, 142) # the status line
EXIT_LINE = (150, 138, 126)
EXIT_FILL = (226, 218, 204)

T0 = time.time()
NOTES = []                # (time, name) for the test summaries
MIC = None                 # the Mic, once started
MIND = None                # the Mind, once started
SOUNDS = {}                # chirp name -> (pygame Sound, seconds)
SAY_FONT = None

def now():
    return time.time() - T0

def log(msg):
    print '%6.1f  %s' % (now(), msg)
    sys.stdout.flush()

def note(name):
    NOTES.append((now(), name))

def read_file(path):
    try:
        f = open(path)
        try:
            return f.read().strip()
        finally:
            f.close()
    except IOError:
        return None

def read_lux():
    try:
        return int(float(read_file(LUX_PATH)))
    except (TypeError, ValueError):
        return None

def read_slide():
    # 'open' or 'closed' (None if unreadable)
    s = read_file(SLIDE_PATH)
    if s in ('open', 'closed'):
        return s
    return None

_MIXES = {}

def mix(a, b, k):
    # remembered: the same few mixes come up every frame
    key = (a, b, int(k * 100))
    c = _MIXES.get(key)
    if c is None:
        k = key[2] / 100.0
        c = _MIXES[key] = (int(a[0] + (b[0] - a[0]) * k), int(a[1] + (b[1] - a[1]) * k),
                           int(a[2] + (b[2] - a[2]) * k))
    return c

FLOOR_Y = 418              # Mote's bottom sits here
FLOOR_TOP = 330            # the floor band starts here
# The room (Part 1): flat, muted, no outlines
FLOOR_COLOR = (234, 206, 184)   # peach floor band
FLOOR_SHADOW = (218, 186, 164)
WINDOW = Rect(46, 42, 176, 136) # top left
SKY_DAY = (196, 218, 226)
SKY_NIGHT = (58, 66, 108)
SUN_COLOR = (246, 222, 150)
CLOUD_COLOR = (246, 244, 238)
SILL_COLOR = (214, 200, 182)
LAMP_X = 736               # floor lamp, right side
LAMP_TOP = 120
LAMP_POLE = (150, 134, 122)
LAMP_SHADE = (244, 218, 142)
BOWL_X = 120               # food bowl, bottom left (terracotta)
BOWL_COLOR = (198, 122, 96)
BERRY = (148, 68, 98)
LEAF_COLOR = (120, 160, 110)
BALL_X = 610               # ball, bottom right (mustard, white stripe)
BALL_D = 58
BALL_COLOR = (214, 172, 80)
MOON_COLOR = (244, 232, 176)
PROP_MARGIN = 30           # px added around the bowl and ball for taps
BOWL_BOUNCE = 0.35         # s: the bowl bounces...
BERRY_ROLL = 0.8           # ...and the berry takes this long to reach Mote
BALL_OUT = 0.7             # s: the ball bounces over to Mote...
BALL_BACK = 0.8            # ...and back after Mote bats it
NEED_PICTURE = 60          # px: the picture in the thought bubble
BLOB_SEED = 1.3            # every Mote wobbles alike (blots and colour differ)
BLOB_LOOP = 20.0           # s: the wobble repeats after this...
BLOB_FRAMES = 100          # ...in this many shapes, worked out once at start
_BLOBS = {}

def blob(cx, cy, rx, ry, t, seed, n=BLOB_POINTS):
    # points around a circle whose radius wobbles slowly with three sine
    # waves: a hand-painted edge that breathes. The bottom is a bit flatter.
    # The unit shapes are made once (6 ms each on the N810); a frame only scales one.
    key = (n, seed)
    if key not in _BLOBS:
        w0 = 2 * math.pi / BLOB_LOOP
        frames = []
        for f in range(BLOB_FRAMES):
            ft = f * BLOB_LOOP / BLOB_FRAMES
            pts = []
            for i in range(n):
                a = 2 * math.pi * i / n
                w = 1 + WOBBLE * (math.sin(3 * a + 4 * w0 * ft + seed)
                                  + 0.7 * math.sin(5 * a - 3 * w0 * ft + seed * 2)
                                  + 0.5 * math.sin(2 * a + 2 * w0 * ft + seed * 3))
                y = math.sin(a)
                if y > 0:
                    y *= 0.88
                pts.append((w * math.cos(a), w * y))
            frames.append(pts)
        _BLOBS[key] = frames
    fr = _BLOBS[key][int(t * BLOB_FRAMES / BLOB_LOOP) % BLOB_FRAMES]
    return [(cx + rx * x, cy + ry * y) for x, y in fr]


def capsule(surf, color, cx, cy, w, h):
    # a small upright oval: two circles and a bar (pygame's tiny ellipses
    # come out as diamonds)
    r = w / 2
    if h <= w:
        pygame.draw.rect(surf, color, Rect(cx - r, cy - h / 2, w, h))
        return
    pygame.draw.circle(surf, color, (cx, cy - h / 2 + r), r)
    pygame.draw.circle(surf, color, (cx, cy + h / 2 - r), r)
    pygame.draw.rect(surf, color, Rect(cx - r, cy - h / 2 + r, w, h - 2 * r))


def paint_paper(surf, dark):
    # the warm paper with its grain, mixed toward dusk by dark (0..1)
    k = dark * DUSK_MIX
    surf.fill(mix(PAPER, DUSK, k))
    r = random.Random(7)                   # the same grain at every darkness
    for i in range(PAPER_SPECKS):
        c = r.random() < 0.5 and mix(PAPER, INK, 0.06) or mix(PAPER, (255, 255, 255), 0.35)
        x, y, s = r.randrange(W), r.randrange(H), r.choice((1, 1, 2))
        surf.fill(mix(c, DUSK, k), Rect(x, y, s, s))


WINDOW_AREA = WINDOW.inflate(24, 24)   # the window, its sill and a margin

def draw_window(surf, dark, sun=None, moon=None):
    # the window, top left: sky (darker at night), clouds by day, cross bars,
    # a sill. sun = 0 (below the sill) .. 1 (up in its place), None = by the
    # darkness; moon = 0 (left) .. 1 (right) across the sky, None = no moon.
    # Drawn into the still room, and over it while the moon or sun moves.
    win = WINDOW
    k = dark * DUSK_MIX
    def c(col):
        return mix(col, DUSK, k)
    sky = mix(SKY_DAY, SKY_NIGHT, dark)
    surf.fill(sky, win)
    surf.set_clip(win)
    if sun is None and dark < 0.5:
        sun = 1.0
    if sun is not None:
        sy = win.top + 36 + int((1 - sun) * (win.height - 10))
        pygame.draw.circle(surf, c(SUN_COLOR), (win.right - 40, sy), 16)
    if dark < 0.5:
        for dx, dy, r in ((36, 92, 12), (52, 86, 15), (70, 93, 11)):
            pygame.draw.circle(surf, mix(c(CLOUD_COLOR), sky, dark * 2),
                               (win.left + dx, win.top + dy), r)
    if moon is not None:                   # rises on the left, sets on the right
        mx = win.left + 20 + int(moon * (win.width - 40))
        my = win.top + 30 + int(((moon - 0.5) * 2) ** 2 * 50)
        draw_moon(surf, mx, my, 30, sky)
    surf.set_clip(None)
    pygame.draw.line(surf, c(PAPER), (win.centerx, win.top), (win.centerx, win.bottom), 6)
    pygame.draw.line(surf, c(PAPER), (win.left, win.centery), (win.right, win.centery), 6)
    pygame.draw.rect(surf, c(SILL_COLOR), Rect(win.left - 10, win.bottom, win.width + 20, 8))


def draw_inside(surf, dark, lamp=True):
    # the room Mote lives in, drawn once per darkness level and lamp: paper
    # wall, a peach floor band, the window and the lamp. (The bowl and the
    # ball move, so they are drawn as props, not here.)
    paint_paper(surf, dark)
    k = dark * DUSK_MIX
    def c(col):
        return mix(col, DUSK, k)
    pygame.draw.rect(surf, c(FLOOR_COLOR), Rect(0, FLOOR_TOP, W, H - FLOOR_TOP))
    pygame.draw.rect(surf, c(mix(FLOOR_COLOR, PAPER, 0.5)), Rect(0, FLOOR_TOP, W, 5))
    draw_window(surf, dark)
    # floor lamp, right: a thin pole, a small foot, a soft yellow shade
    # (lit: a soft glow under it; off: a grey shade)
    lx = LAMP_X
    if lamp:
        pygame.draw.ellipse(surf, mix(c(PAPER), LAMP_SHADE, 0.35),
                            Rect(lx - 56, LAMP_TOP + 14, 112, 70))
    pygame.draw.line(surf, c(LAMP_POLE), (lx, LAMP_TOP + 30), (lx, FLOOR_Y - 4), 3)
    pygame.draw.ellipse(surf, c(LAMP_POLE), Rect(lx - 22, FLOOR_Y - 8, 44, 10))
    shade = lamp and LAMP_SHADE or mix(LAMP_SHADE, LAMP_POLE, 0.55)
    pygame.draw.polygon(surf, c(shade), [(lx - 34, LAMP_TOP + 34), (lx + 34, LAMP_TOP + 34),
                                          (lx + 20, LAMP_TOP), (lx - 20, LAMP_TOP)])


def make_arrow():
    # a small arrow pointing down at the bottom edge (the keyboard slides out)
    s = pygame.Surface((44, 46)).convert()
    s.fill((255, 0, 255))
    s.set_colorkey((255, 0, 255))
    ink = mix(INK, PAPER, 0.25)
    pygame.draw.line(s, ink, (22, 0), (22, 30), 6)
    pygame.draw.polygon(s, ink, [(4, 24), (40, 24), (22, 45)])
    return s


LAMP_HIT = Rect(LAMP_X - 50, LAMP_TOP - 20, 100, FLOOR_Y - LAMP_TOP + 30)

def make_hint():
    # an arrow pointing straight up at the light sensor (top-left corner),
    # with "light sensor" in small letters: cover it to sleep. Drawn once.
    s = pygame.Surface((170, 84)).convert()
    key = (255, 0, 255)
    s.fill(key)
    s.set_colorkey(key)
    ink = mix(INK, PAPER, 0.2)
    pygame.draw.line(s, ink, (12, 82), (12, 10), 4)
    pygame.draw.polygon(s, ink, [(1, 16), (23, 16), (12, 0)])
    try:
        img = pygame.font.Font(None, 26).render('light sensor', 0, ink)   # no fringe
        s.blit(img, (26, 8))
    except Exception:
        pass
    return s


# The pictures (ground rule 3): each one function, used in the room and in
# the thought bubble. d = about how wide; k = how dark (0..1)
def draw_berry(surf, x, y, d, k=0.0):
    r = max(3, d / 2)
    pygame.draw.circle(surf, mix(BERRY, DUSK, k), (x, y), r)
    pygame.draw.circle(surf, mix(mix(BERRY, (255, 255, 255), 0.35), DUSK, k),
                       (x - r / 3, y - r / 3), max(1, r / 3))
    pygame.draw.ellipse(surf, mix(LEAF_COLOR, DUSK, k), Rect(x, y - r - r / 2, r, r / 2 + 1))


def draw_ball(surf, x, y, d, angle=0.6, k=0.0):
    r = max(4, d / 2)
    pygame.draw.circle(surf, mix(BALL_COLOR, DUSK, k), (x, y), r)
    pygame.draw.circle(surf, mix(mix(BALL_COLOR, (255, 255, 255), 0.45), DUSK, k),
                       (x - r / 3, y - r / 3), max(2, r / 3))


def draw_moon(surf, x, y, d, bg, k=0.0):
    r = max(4, d / 2)
    pygame.draw.circle(surf, mix(MOON_COLOR, DUSK, k * 0.3), (x, y), r)
    pygame.draw.circle(surf, bg, (x + r * 45 / 100, y - r * 20 / 100), r * 85 / 100)


def draw_picture(name, surf, x, y, d, bg, k=0.0):
    if name == 'berry':
        draw_berry(surf, x, y, d, k)
    elif name == 'ball':
        draw_ball(surf, x, y, d, 0.6, k)
    elif name == 'moon':
        draw_moon(surf, x, y, d, bg, k)
    elif name == 'heart':
        draw_heart(surf, x, y - d / 6, d / 2, mix(HEART, DUSK, k))


class Bowl:
    # bottom left. Tap: it bounces and a berry rolls to Mote
    def __init__(self):
        self.x, self.y = BOWL_X, FLOOR_Y
        self.t0 = -10.0            # when it was last tapped
        self.berry = None          # (start x, end x) of the rolling berry
        self.arrived = True

    def rect(self):
        return Rect(self.x - 60, self.y - 60, 120, 70)

    def hit(self, pos):
        return self.rect().inflate(2 * PROP_MARGIN, 2 * PROP_MARGIN).collidepoint(pos)

    def busy(self, t):
        return t - self.t0 < BOWL_BOUNCE or not self.arrived

    def tap(self, t, mote, feed):
        if self.busy(t):
            return
        self.t0 = t
        chirp('tap')
        log('tap bowl')
        note('tap bowl')
        if feed:
            self.berry = (self.x + 20, int(mote.x - mote.body.width / 2 - 8))
            self.arrived = False

    def tick(self, t):
        # returns 'berry' once, when the berry reaches Mote
        if not self.arrived and t - self.t0 >= BERRY_ROLL:
            self.arrived = True
            self.berry = None
            return 'berry'
        return None

    def draw(self, screen, t, k):
        bounce = 0
        dt = t - self.t0
        if dt < BOWL_BOUNCE:
            bounce = int(math.sin(dt / BOWL_BOUNCE * math.pi) * 10)
        x, y = self.x, self.y - bounce
        pygame.draw.ellipse(screen, mix(FLOOR_SHADOW, DUSK, k * DUSK_MIX), Rect(x - 50, self.y - 7, 100, 14))
        for bx, by in ((-16, -34), (2, -38), (18, -33)):          # berries in it
            draw_berry(screen, x + bx, y + by, 16, k * DUSK_MIX)
        pygame.draw.polygon(screen, mix(BOWL_COLOR, DUSK, k * DUSK_MIX),
            [(x - 52, y - 34), (x + 52, y - 34), (x + 34, y - 2), (x - 34, y - 2)])
        pygame.draw.rect(screen, mix(mix(BOWL_COLOR, (255, 255, 255), 0.2), DUSK, k * DUSK_MIX),
                         Rect(x - 52, y - 36, 104, 6))
        area = self.rect()
        if self.berry:
            a = min(1.0, dt / BERRY_ROLL)
            bx = int(self.berry[0] + (self.berry[1] - self.berry[0]) * a)
            by = FLOOR_Y - 12 - int(abs(math.sin(a * math.pi * 2)) * 14 * (1 - a))
            draw_berry(screen, bx, by, 22, k * DUSK_MIX)
            area = area.union(Rect(bx - 16, by - 22, 32, 40))
        return area


class Ball:
    # bottom right. Tap: it bounces over to Mote, Mote bats it back
    def __init__(self):
        self.home = BALL_X
        self.x, self.y = float(BALL_X), FLOOR_Y - BALL_D / 2
        self.angle = 0.6
        self.t0 = -10.0
        self.to = BALL_X           # where it rolls to
        self.hit_done = True

    def rect(self):
        # the ball and its shadow on the floor, however high it bounces
        r = BALL_D / 2 + 4
        top = int(self.y) - r
        return Rect(int(self.x) - r, top, 2 * r, FLOOR_Y + 9 - top)

    def hit(self, pos):
        r = BALL_D / 2 + PROP_MARGIN
        return dist(pos, (self.x, self.y)) < r

    def busy(self, t):
        return t - self.t0 < BALL_OUT + BALL_BACK

    def tap(self, t, mote, play):
        if self.busy(t):
            return
        self.t0 = t
        chirp('tap')
        log('tap ball')
        note('tap ball')
        self.to = self.home
        if play:
            self.to = int(mote.reach_x + mote.body.width / 2 + BALL_D / 2 + 4)
        self.hit_done = False

    def tick(self, t):
        # moves the ball; returns 'ball' once, when it reaches Mote
        dt = t - self.t0
        old = self.x
        out = None
        if dt < BALL_OUT:
            a = dt / BALL_OUT
            self.x = self.home + (self.to - self.home) * a
            hop = abs(math.sin(a * math.pi * 2)) * 30 * (1 - a * 0.5)
        elif dt < BALL_OUT + BALL_BACK:
            if not self.hit_done:
                self.hit_done = True
                if self.to != self.home:
                    out = 'ball'
            a = (dt - BALL_OUT) / BALL_BACK
            self.x = self.to + (self.home - self.to) * a
            hop = abs(math.sin(a * math.pi * 2)) * 24 * (1 - a)
        else:
            self.x, hop = float(self.home), 0
        self.y = FLOOR_Y - BALL_D / 2 - hop
        self.angle += (self.x - old) / (BALL_D / 2.0)            # it rolls
        return out

    def draw(self, screen, t, k):
        sw = BALL_D - int((FLOOR_Y - BALL_D / 2 - self.y) / 2)
        pygame.draw.ellipse(screen, mix(FLOOR_SHADOW, DUSK, k * DUSK_MIX),
                            Rect(int(self.x) - sw / 2, FLOOR_Y - 6, sw, 12))
        draw_ball(screen, int(self.x), int(self.y), BALL_D, self.angle, k * DUSK_MIX)
        return self.rect()


def draw_heart(screen, x, y, s, color):
    # two bumps and a point; (x, y) is between the bumps, s is half the width
    pygame.draw.circle(screen, color, (x - s / 2, y), s / 2 + 1)
    pygame.draw.circle(screen, color, (x + s / 2, y), s / 2 + 1)
    pygame.draw.polygon(screen, color, [(x - s, y + 1), (x + s, y + 1), (x, y + s * 13 / 10)])

ROOM_LEVELS = 4            # the outside room, drawn at 4 darknesses (awake .. asleep)
WALL = (104, 88, 84)
FLOOR = (92, 66, 48)
FLOOR_LINE = (74, 52, 38)
SKIRTING = (70, 56, 52)
RUG = (124, 82, 92)
FRAME = (210, 196, 172)
SKY = (150, 200, 236)
NIGHT_SKY = (24, 30, 64)
SUN = (252, 228, 130)
MOON = (230, 230, 200)
CLOUD = (240, 244, 250)
LEAF = (90, 150, 90)
POT = (180, 100, 70)
LAMP = (240, 210, 150)
POLE = (60, 50, 50)
GRASS = (192, 208, 160)    # outside: the meadow...
HILL_FAR = (170, 192, 176) # ...soft far hills...
PATH = (234, 218, 186)     # ...a sandy path...
TREE = (146, 178, 136)     # ...and round trees
TRUNK = (150, 120, 100)

def make_exit_sign():
    # A circled X with "exit" under it, for QUIT_BOX (tap it to quit).
    # Drawn on its own surface once, then copied onto every frame.
    s = pygame.Surface(QUIT_BOX.size).convert()
    key = (255, 0, 255)
    s.fill(key)
    s.set_colorkey(key)
    cx, cy, r, d = QUIT_BOX.width / 2, 32, 22, 9
    pygame.draw.circle(s, EXIT_FILL, (cx, cy), r)
    pygame.draw.circle(s, EXIT_LINE, (cx, cy), r, 2)
    pygame.draw.line(s, EXIT_LINE, (cx - d, cy - d), (cx + d, cy + d), 4)
    pygame.draw.line(s, EXIT_LINE, (cx - d, cy + d), (cx + d, cy - d), 4)
    try:
        img = pygame.font.Font(None, 22).render('exit', 1, EXIT_LINE, PAPER)
        s.blit(img, (cx - img.get_width() / 2, cy + r + 3))
    except Exception:
        pass
    return s


def draw_room(surf, dark):
    # outside, in the same flat watercolour style: a pale sky, the sun (the
    # moon when dark), soft hills, a meadow with a path, two round trees.
    # dark = 0 (awake) .. 1 (asleep) mixes it toward dusk. Drawn once per level.
    paint_paper(surf, dark)
    k = dark * DUSK_MIX
    def c(col):
        return mix(col, DUSK, k)
    sky = mix(mix(SKY_DAY, PAPER, 0.35), SKY_NIGHT, dark)
    pygame.draw.rect(surf, sky, Rect(0, 0, W, 300))
    if dark < 0.5:
        pygame.draw.circle(surf, c(SUN_COLOR), (W - 170, 92), 34)
        for x, y in ((150, 80), (460, 118)):
            for dx, dy, r in ((0, 6, 18), (22, 0, 24), (46, 7, 17)):
                pygame.draw.circle(surf, c(CLOUD_COLOR), (x + dx, y + dy), r)
    else:
        draw_moon(surf, W - 170, 92, 56, sky)
    pygame.draw.ellipse(surf, c(HILL_FAR), Rect(-160, 210, 620, 220))
    pygame.draw.ellipse(surf, c(mix(HILL_FAR, GRASS, 0.4)), Rect(330, 230, 700, 200))
    pygame.draw.rect(surf, c(GRASS), Rect(0, 318, W, H - 318))
    pygame.draw.ellipse(surf, c(GRASS), Rect(-60, 290, W + 120, 70))
    pygame.draw.polygon(surf, c(PATH), [(W / 2 - 18, 300), (W / 2 + 18, 300),
                                        (W / 2 + 200, H), (W / 2 - 200, H)])
    for x, y, r in ((110, 250, 52), (690, 240, 46)):        # round trees
        pygame.draw.rect(surf, c(TRUNK), Rect(x - 7, y + r - 14, 14, 70))
        pygame.draw.circle(surf, c(TREE), (x, y), r)
        pygame.draw.circle(surf, c(mix(TREE, (255, 255, 255), 0.2)), (x - r / 4, y - r / 4), r / 2)
    rr = random.Random(3)                                    # a few flowers
    for i in range(14):
        x, y = rr.randrange(20, W - 20), rr.randrange(360, H - 50)
        if abs(x - W / 2) < 200 * (y - 300) / (H - 300.0) + 30:
            continue                                         # not on the path
        pygame.draw.circle(surf, c(rr.choice((HEART, SUN_COLOR, CLOUD_COLOR))), (x, y), 4)

def dist(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


class Touch:
    # Turns pygame mouse events into poke / pet / hold. A still finger sends
    # no events, so hold comes from tick(). Each method returns a list of
    # (name, pos): down, move, pet, hold, poke, up.
    def __init__(self):
        self.g = None          # the touch in progress
        self.up_at = None      # (time, pos) of a lift that may be a dropout
        self.downs = self.dropouts = 0
        self.stroked = 0.0     # px petted since take_stroked() last ran

    def down(self, t, pos, on_mote):
        self.downs += 1
        # join a dropout only during a pet or hold: fast pokes also lift and
        # come back down within 0.1 s, and must stay separate
        if self.up_at and t - self.up_at[0] < DROPOUT \
                and self.g['kind'] in ('pet', 'hold') \
                and dist(pos, self.up_at[1]) < 40:
            self.up_at = None
            self.dropouts += 1
            return self.move(t, pos)
        out = self.finish()
        if on_mote:
            self.g = {'t': t, 'at': pos, 'pos': pos, 'far': 0,
                      'kind': None, 'moved_t': t}
            out.append(('down', pos))
        return out

    def move(self, t, pos):
        g = self.g
        if not g or self.up_at:
            return []
        step = dist(pos, g['pos'])
        if step >= 3:                      # jitter is about 2 px
            g['moved_t'] = t
            if g['kind'] == 'pet':
                self.stroked += step
        g['pos'] = pos
        g['far'] = max(g['far'], dist(pos, g['at']))
        out = [('move', pos)]
        quick = t - g['t'] < PET_QUICK and g['far'] >= PET_MOVE
        if g['kind'] != 'pet' and (quick or g['far'] >= PET_FAR):
            g['kind'] = 'pet'
            self.stroked += g['far']       # quick swipes are only a few jumps
            out.append(('pet', pos))
        return out

    def up(self, t, pos):
        if self.g:
            self.up_at = (t, pos)
        return []

    def finish(self):
        # the finger really lifted: report a poke if it was one, then the lift
        g, out = self.g, []
        if g:
            secs = (self.up_at or (now(), 0))[0] - g['t']
            log('lift after %.2f s, moved %d px, %s' % (secs, g['far'],
                g['kind'] or 'tap'))
            if g['kind'] is None and secs < POKE_TIME and g['far'] < STILL:
                out.append(('poke', g['at']))
            out.append(('up', g['pos']))
        self.g = self.up_at = None
        return out

    def tick(self, t):
        if self.up_at and t - self.up_at[0] >= DROPOUT:
            return self.finish()
        g = self.g
        if g and not self.up_at and (
                (g['kind'] is None and t - g['t'] >= HOLD_TIME) or
                (g['kind'] == 'pet' and t - g['moved_t'] >= HOLD_TIME)):
            # pressed a while, or petted and then rested: a hold. Distances
            # restart here, so it takes PET_FAR of rubbing to pet again.
            g['kind'] = 'hold'
            g['at'], g['far'] = g['pos'], 0
            return [('hold', g['pos'])]
        return []

    def take_stroked(self):
        px, self.stroked = self.stroked, 0.0
        return px


def rms(chunk):
    # loudness of a slice; Maemo's Python has no audioop, and every other
    # sample is plenty (the whole slice took a third of the processor)
    s = array.array('h', chunk).tolist()[::2]
    return int((sum([v * v for v in s]) / float(len(s))) ** 0.5)


class Mic:
    # reads the mic in a thread; take() turns the slices into events: 'clap',
    # 'loud', and for speech 'listen' (it started), 'heard' (with the audio)
    # or 'unheard' (listening was stopped)
    def __init__(self, verbose):
        self.verbose = verbose     # log every slice that isn't quiet
        self.proc = None
        self.lock = threading.Lock()
        self.slices = []           # (arrival time, level, audio) not yet handled
        self.count = 0
        self.mute_until = 0
        self.muted = 0             # slices ignored after a chirp
        self.quiet = []            # (time, level) of recent quiet slices
        self.spike = None          # level of a possible clap
        self.spike_base = 0
        self.after = 0             # slices since the spike
        self.started = None
        self.can_listen = False    # set each frame: may Mote listen?
        self.recent = []           # the last 10 slices: (loud for voice?, audio)
        self.pre = []              # the PREROLL slices before those
        self.recording = None      # audio slices while listening
        self.still = 0             # quiet slices in a row while listening
        self.sent = 0              # recorded slices already sent to the mind
        self.heard_secs = 0.0      # length of the last recording
        self.levels = None         # [(time, level)] of every slice, for `mic` mode
        self.last = 0              # the newest slice's level

    def start(self):
        try:
            self.proc = subprocess.Popen(MIC_CMD, shell=True, stdout=subprocess.PIPE)
        except OSError, e:
            log('mic not started: %s' % e)
            return
        self.thread = threading.Thread(target=self.read)
        self.thread.setDaemon(True)
        self.thread.start()

    def read(self):
        buf = ''
        f = self.proc.stdout
        while True:
            d = f.read(MIC_BLOCK)
            if not d:
                break
            if self.started is None:
                self.started = now()
                log('mic streaming')
            buf += d
            while len(buf) >= MIC_SLICE:
                chunk, buf = buf[:MIC_SLICE], buf[MIC_SLICE:]
                level = rms(chunk)
                self.lock.acquire()
                try:
                    self.slices.append((now(), level, chunk))
                finally:
                    self.lock.release()
        log('mic stopped')

    def stop(self):
        if self.proc:
            try:
                os.kill(self.proc.pid, signal.SIGTERM)
            except OSError:
                pass
            self.proc = None
            self.thread.join(1.0)  # let it finish before Python shuts down

    def baseline(self):
        if len(self.quiet) < BASE_MIN:
            return None
        s = sorted([l for _, l in self.quiet])
        return max(1, s[len(s) / 2])

    def take(self):
        # returns [(name, level, baseline, audio)] for the slices that arrived
        self.lock.acquire()
        try:
            got, self.slices = self.slices, []
        finally:
            self.lock.release()
        heard = []
        for t, level, chunk in got:
            self.count += 1
            if self.count <= MIC_SKIP:
                continue
            self.last = level
            if self.levels is not None:
                self.levels.append((t, level))
            base = self.baseline()
            if self.recording is not None:
                heard += self.keep_listening(level, chunk, base, t < self.mute_until)
            if t < self.mute_until:
                self.muted += 1
                self.push(False, chunk)
                continue
            self.quiet = [(s, l) for s, l in self.quiet if t - s < BASE_WINDOW]
            base = self.baseline()
            if self.verbose and base and level >= QUIET_TIMES * base:
                log('mic %d (baseline %d)' % (level, base))
            loud = base is not None and level > max(VOICE_TIMES * base, VOICE_FLOOR)
            self.push(loud, chunk)
            if self.recording is None and self.can_listen \
                    and len([1 for v, _ in self.recent if v]) >= VOICE_ON:
                # someone is talking: keep what came just before too
                self.recording = self.pre + [c for _, c in self.recent]
                self.still = self.sent = 0
                log('listening (baseline %d)' % base)
                heard.append(('listen', level, base, None))
            if self.spike is not None:
                # a clap is one spike, gone again within 300 ms
                self.after += 1
                if level < max(CLAP_FALL * self.spike_base, self.spike / CLAP_DROP):
                    heard.append(('clap', self.spike, self.spike_base, None))
                    self.spike = None
                elif self.after >= CLAP_SLICES:
                    heard.append(('loud', self.spike, self.spike_base, None))
                    self.spike = None
                continue
            if base and level > CLAP_TIMES * base and level > CLAP_FLOOR:
                self.spike, self.spike_base, self.after = level, base, 0
                continue
            if self.recording is None and (base is None or level < QUIET_TIMES * base):
                self.quiet.append((t, level))
        if self.recording is not None and not self.can_listen:
            log('listening stopped')
            self.recording = None
            heard.append(('unheard', 0, 0, None))
        return heard

    def push(self, loud, chunk):
        if len(self.recent) == 10:
            self.pre = (self.pre + [self.recent[0][1]])[-PREROLL:]
        self.recent = self.recent[-9:] + [(loud, chunk)]

    def keep_listening(self, level, chunk, base, muted):
        # adds a slice to the recording; ends it after 0.7 s of quiet or 6 s.
        # Slices older than the last VOICE_OFF go to the mind at once ('chunk'),
        # so most of it is there when they stop; 'heard' carries the rest,
        # without the quiet end
        self.recording.append(chunk)
        if not muted and base and level < VOICE_OFF_TIMES * base:
            self.still += 1
        elif not muted:
            self.still = 0
        n = len(self.recording)
        if self.still >= VOICE_OFF or n >= VOICE_MAX + PREROLL + 10:
            why = self.still >= VOICE_OFF and 'quiet' or 'too long'
            cut = n - min(self.still, VOICE_OFF - 2)
            pcm = ''.join(self.recording[self.sent:cut])
            self.recording = None
            self.heard_secs = cut * 0.1
            log('heard %.1f s of audio (ended: %s, %.1f s sent early)' % (
                self.heard_secs, why, self.sent * 0.1))
            return [('heard', level, base or 0, pcm)]
        if n - VOICE_OFF - self.sent >= CHUNK_MIN:
            pcm = ''.join(self.recording[self.sent:n - VOICE_OFF])
            self.sent = n - VOICE_OFF
            return [('chunk', level, base, pcm)]
        return []


def mic_on():
    # (re)starts the mic: a fresh Mic each time (the room's level is learnt anew)
    global MIC
    if MIC and MIC.proc:
        return
    MIC = Mic(False)
    MIC.start()
    log('mic on')


def mic_off():
    if MIC and MIC.proc:
        MIC.stop()
        MIC.started = MIC.levels = None
        log('mic off')


def make_chirp(path, parts):
    # writes a short whistle: each part sweeps from one pitch to another
    out = array.array('h')
    ph = 0.0
    for secs, f0, f1, vol, wobble in parts:
        n = int(SOUND_RATE * secs)
        for i in range(n):
            k = i / float(n)
            if not f0:
                out.append(0)
                continue
            ph += 2 * math.pi * (f0 + (f1 - f0) * k) / SOUND_RATE
            amp = 14000 * vol * math.sin(math.pi * k)    # soft in, soft out
            if wobble:
                amp *= 0.6 + 0.4 * math.sin(2 * math.pi * wobble * i / SOUND_RATE)
            out.append(int(amp * math.sin(ph)))
    w = wave.open(path, 'wb')
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SOUND_RATE)
    w.writeframes(out.tostring())
    w.close()


def cache_dir():
    # Chirps and the mu-law table take ~30 s to make, so they are kept in
    # Mote's own folder, which survives restarts (/tmp is wiped by them).
    d = '/home/user/mote/cache'
    try:
        if not os.path.isdir(d):
            os.makedirs(d)
        return d
    except OSError:
        return '/tmp'


def load_chirps():
    # made once and kept in cache_dir()
    if not pygame.mixer.get_init():
        log('no sound: the mixer did not start')
        return
    t = now()
    for name, parts in CHIRPS.items():
        path = '%s/mote-%s-1.wav' % (cache_dir(), name)
        if not os.path.exists(path):
            make_chirp(path, parts)
        SOUNDS[name] = (pygame.mixer.Sound(path), sum([p[0] for p in parts]))
    log('chirps ready in %.1f s' % (now() - t))


def chirp(name):
    if name not in SOUNDS:
        return
    sound, secs = SOUNDS[name]
    sound.play()
    if MIC:
        MIC.mute_until = max(MIC.mute_until, now() + secs + CHIRP_MUTE)


def ulaw_table():
    # 16-bit sample (read unsigned) -> its mu-law byte, louder by ULAW_GAIN.
    # Making it takes a few seconds, so it is saved like the chirps
    path = '%s/mote-ulaw-%d.bin' % (cache_dir(), ULAW_GAIN)
    try:
        f = open(path, 'rb')
        old = f.read()
        f.close()
        if len(old) == 65536:
            return old
    except IOError:
        pass
    out = []
    for u in xrange(65536):
        s = u >= 32768 and u - 65536 or u
        s = max(-32768, min(32767, s * ULAW_GAIN))
        sign = 0
        if s < 0:
            sign, s = 0x80, -s
        s = min(s, 32635) + 0x84                 # G.711: clip, add the bias
        exp, mask = 7, 0x4000
        while exp > 0 and not s & mask:
            exp, mask = exp - 1, mask >> 1
        out.append(chr(~(sign | exp << 4 | (s >> (exp + 3)) & 0x0F) & 0xFF))
    table = ''.join(out)
    try:
        f = open(path, 'wb')
        f.write(table)
        f.close()
    except IOError, e:
        log('ulaw table not saved: %s' % e)
    return table


class Mind:
    # one SSH connection to mote-mind, kept open; one request at a time.
    # Mote sets mote.wants; tick() sends it, and shows the line (or the
    # fallback after MIND_WAIT) in a speech bubble.
    def __init__(self, enabled):
        self.prefix = ''           # said before the first line ("Hel... lo?")
        self.enabled = enabled
        self.proc = None
        self.ready = False
        self.lock = threading.Lock()
        self.replies = []          # (time, line) from mote-mind, not yet handled
        self.sent = []             # request numbers awaiting a reply, oldest first
        self.seq = 0
        self.asked = None          # (number, trigger, time, wait) while thinking
        self.said = None           # (text, trigger, until) while a line shows
        self.last_said = -100.0
        self.last_try = -100.0
        self.connect_t = 0
        self.streamed = False      # speech sent early, not yet answered
        # one thread writes everything, in order: speech is big, the link is
        # slow, and turning it into mu-law takes time, so the frames don't wait
        self.out = Queue.Queue()   # (connection, line, 16-bit audio or None)
        self.table = None
        self.table_th = threading.Thread(target=self.load_table)
        self.table_th.setDaemon(True)
        self.table_th.start()
        th = threading.Thread(target=self.writer)
        th.setDaemon(True)
        th.start()

    def load_table(self):
        t = now()
        self.table = ulaw_table()
        log('mu-law table ready in %.1f s' % (now() - t))

    def writer(self):
        while True:
            proc, text, pcm = self.out.get()
            data = ''
            if pcm:
                if self.table is None:
                    self.table_th.join()
                data = ''.join(map(self.table.__getitem__, array.array('H', pcm)))
            try:
                proc.stdin.write(text + '\n' + data)
                proc.stdin.flush()
            except (IOError, OSError, ValueError), e:
                log('mind: cannot send (%s)' % e)

    def connect(self):
        self.last_try = self.connect_t = now()
        self.sent = []
        try:
            self.proc = subprocess.Popen(MIND_CMD, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=open('/dev/null', 'w'))
        except OSError, e:
            log('mind not started: %s' % e)
            self.proc = None
            return
        th = threading.Thread(target=self.read, args=(self.proc,))
        th.setDaemon(True)
        th.start()
        self.write('trigger=hello')

    def read(self, proc):
        while True:
            line = proc.stdout.readline()
            if not line:
                break
            line = line.rstrip('\n')
            if line == 'ready':
                self.ready = True
                log('mind ready (%.1f s to connect)' % (now() - self.connect_t))
                continue
            self.lock.acquire()
            try:
                self.replies.append((now(), line))
            finally:
                self.lock.release()
        if self.proc is proc:
            self.ready = False
            self.proc = None
            log('mind connection closed')

    def write(self, text, pcm=None):
        # pcm: 16-bit audio, sent as mu-law after the line (its length is in it)
        if self.proc is None:
            return False
        self.out.put((self.proc, text, pcm))
        return True

    def stream(self, pcm):
        # speech while they are still talking: the mind keeps it for later
        if self.ready and self.write('chunk=%d' % (len(pcm) / 2), pcm):
            self.streamed = True

    def drop(self):
        # they stopped being heard (asleep, hiding): forget what was sent
        if self.streamed and self.ready:
            self.write('drop=1')
        self.streamed = False

    def stop(self):
        proc, self.proc = self.proc, None
        if proc:
            try:
                proc.stdin.close()
                os.kill(proc.pid, signal.SIGTERM)
            except (IOError, OSError):
                pass

    def status(self):
        if not self.enabled:
            return 'off'
        if self.asked:
            return 'thinking'
        return self.ready and 'ready' or 'connecting'

    def tick(self, mote):
        t = now()
        if self.enabled and self.proc is None and t - self.last_try >= MIND_RETRY:
            self.connect()
        self.lock.acquire()
        try:
            got, self.replies = self.replies, []
        finally:
            self.lock.release()
        for at, line in got:
            if not self.sent:
                continue
            n = self.sent.pop(0)
            if not self.asked or self.asked[0] != n:
                log('mind: late line dropped: %s' % line)
                continue
            n, trig, t0, wait = self.asked
            self.asked = None
            if mote.outside() and trig != 'goodbye':
                log('mind: %s dropped (going out)' % trig)
                continue
            # "line=...", or "error=...", then "<TAB>heard=..." for speech
            parts = line.split('\t')
            heard = [p[6:] for p in parts[1:] if p.startswith('heard=')]
            line = parts[0]
            if trig == 'hello':                    # the egg's hello: only the words
                log('mind: hello heard as %r (%.1f s)' % (heard and heard[0] or '', at - t0))
                mote.feel_hello(heard and heard[0].strip() or None)
                continue
            if trig == 'heard':
                mote.feel_heard(heard and heard[0].strip() or None,
                                line == 'error=heard nothing')
            if line.startswith('line=') and line[5:].strip():
                text = line[5:].strip()
                if trig == 'goodnight' and 'night' not in text.lower():
                    text += ' Goodnight.'
                if trig == 'goodbye' and 'bye' not in text.lower():
                    text += ' Bye.'
                self.say(text, trig, 'mind %.1f s' % (at - t0))
            elif line == 'error=heard nothing':
                log('mind: heard nothing in the recording')
                self.say(FALLBACK['heard-nothing'], trig, 'fallback, heard nothing')
            else:
                log('mind: %s' % line)
                self.say(fallback(trig), trig, 'fallback, mind error')
        if self.asked and t - self.asked[2] >= self.asked[3]:
            n, trig, t0, wait = self.asked
            self.asked = None
            if trig == 'hello':
                log('mind: no hello words in %.0f s' % wait)
                mote.feel_hello(None)
            elif trig == 'heard':
                mote.feel_heard(None)
            if trig == 'hello' or (mote.outside() and trig != 'goodbye'):
                pass
            elif n is None:
                self.say(fallback(trig), trig, 'fallback, no mind')
            else:
                self.say(fallback(trig), trig, 'fallback, no line in %.0f s' % wait)
        if self.said and t >= self.said[2]:
            self.said = None
        if mote.voice is not None and not self.asked:
            # a reply to speech skips the wait, and covers any other wish
            pcm, mote.voice = mote.voice, None
            if mote.state != 'awake':
                log('mind: speech dropped (%s)' % mote.state)
                self.drop()
            else:
                if mote.wants:
                    log('mind: %s not said (speech instead)' % mote.wants)
                    mote.wants = None
                self.ask_voice(pcm, mote)
        trig = mote.wants
        if trig and mote.listening:
            pass                       # don't cut off someone who is talking
        elif trig and not self.asked:
            if mote.state == 'asleep' and trig != 'goodnight':
                log('mind: %s dropped (asleep)' % trig)
                mote.wants = None
            elif t - mote.wants_t > MIND_STALE:
                log('mind: %s dropped (out of date)' % trig)
                mote.wants = None
            elif trig in ('goodnight', 'goodbye') or t - self.last_said >= MIND_GAP:
                mote.wants = None
                self.ask(trig, mote)

    def ask(self, trig, mote):
        self.seq += 1
        note('ask ' + trig)
        req = 'trigger=%s\tmood=%s\ttrust=%d\tmemories=%s' % (
            trig, mote.mood(), mote.trust, mote.memory_text(trig == 'goodbye'))
        # the event table says what happened (mote-mind needs no change for
        # new events), plus the state (Part 3b)
        row = EVENT_TABLE.get(trig)
        if row and row['what']:
            req += '\twhat=%s\texample=%s' % (clean(mote.what(trig)), clean(row['line']))
        req += '\tpersonality=%s\tneeds=%s\tgrowth=%d\tday=%d' % (
            mote.personality, mote.needs_text(), mote.growth, mote.day)
        if mote.first_word:
            req += '\tfirst=%s' % clean(mote.first_word)
        if trig == 'goodbye':
            req += '\tallmem=1'
        if self.ready and self.write(req):
            self.sent.append(self.seq)
            self.asked = (self.seq, trig, now(), trig == 'goodbye' and GOODBYE_WAIT or MIND_WAIT)
            log('mind: asked %s' % trig)
        else:
            # no mind: think for a second, then the fallback line
            self.asked = (None, trig, now(), 1.0)
            log('mind: %s, not asked (%s)' % (trig, self.status()))

    def ask_voice(self, pcm, mote, why='heard'):
        # pcm = the end of the recording (8 kHz, 16-bit); the rest went early
        self.seq += 1
        note('ask heard')
        req = 'trigger=heard\tmood=%s\ttrust=%d\tmemories=%s\tulaw=%d' % (
            mote.mood(), mote.trust, mote.memory_text(), len(pcm) / 2)
        if why == 'hello':
            req += '\twordsonly=1'        # the egg's hello: just the words, no line
        self.streamed = False
        if self.ready and self.write(req, pcm):
            self.sent.append(self.seq)
            self.asked = (self.seq, why, now(), why == 'hello' and HELLO_ASR_WAIT or MIND_WAIT_VOICE)
            log('mind: asked heard (last %.1f s of speech, %d bytes)' % (
                len(pcm) / 16000.0, len(pcm) / 2))
        else:
            self.asked = (None, why, now(), 0.1)
            log('mind: speech, not sent (%s)' % self.status())

    def say(self, text, trig, source):
        t = now()
        if trig.startswith('hatched-') and self.prefix:
            text = self.prefix + ' ' + text             # its first word, first
        self.prefix = ''
        self.said = (text, trig, t + SAY_TIME + SAY_PER_CHAR * len(text))
        self.last_said = t
        chirp('say')
        log('says (%s, %s): %s' % (trig, source, text))
        note('says %s (%s)' % (trig, source.split(',')[0]))


def wrap(text, font, width):
    lines, cur = [], ''
    for word in text.split():
        trial = cur and cur + ' ' + word or word
        if cur and font.size(trial)[0] > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


BUBBLE_KEY = (255, 0, 255)  # see-through colour of a bubble image

def say_key(mind):
    # what the speech bubble shows; it is only redrawn when this changes
    if mind.said:
        return ('say', mind.said[0])
    return None


def think_key(mind, mote):
    # the thought bubble: dots while the mind thinks, else the picture of
    # the lowest need (when one is low)
    if mind.asked:
        return ('think', int(now() * 3) % 3)             # the dots take turns
    if mote.state == 'awake' and not mote.door and not mote.outside():
        n = mote.lowest_need()
        if n:
            return ('need', n.picture)
    return None


def soft_shape(img, color, rect):
    # a rounded rectangle (or a circle, if square): no outline
    r = min(rect.width, rect.height) / 2
    r = min(r, 22)
    pygame.draw.rect(img, color, rect.inflate(-2 * r, 0))
    pygame.draw.rect(img, color, rect.inflate(0, -2 * r))
    for x, y in ((rect.left + r, rect.top + r), (rect.right - r - 1, rect.top + r),
                 (rect.left + r, rect.bottom - r - 1), (rect.right - r - 1, rect.bottom - r - 1)):
        pygame.draw.circle(img, color, (x, y), r)


def make_bubble(key, mote, where):
    # draws a bubble once into its own image: returns (rect on screen, image).
    # where = (x, top of Mote) when the bubble first appeared; it stays there.
    # Soft white shapes with a faint shadow, no outlines (Part 1).
    mx, top, right = where
    sh = 3                                               # shadow offset
    if key[0] == 'say':
        lines = [SAY_FONT.render(l, 1, BUBBLE_TEXT, BUBBLE)
                 for l in wrap(key[1], SAY_FONT, SAY_WIDTH)]
        lh = SAY_FONT.get_linesize()
        w = max([l.get_width() for l in lines]) + 40
        h = lh * len(lines) + 26
        tail = 26                                        # clear of Mote's head
        # above Mote, kept left of the thought bubble
        x = max(10, min(mx + SAY_RIGHT - w, mx - w / 2))
        y = max(10, top - 24 - tail - h)
        img = pygame.Surface((w + sh, h + tail + sh)).convert()
        img.fill(BUBBLE_KEY)
        tx = max(26, min(w - 26, mx - x))                # tail, pointing at Mote
        pts = [(tx - 12, h - 4), (tx + 10, h - 4), (tx - 4, h + tail - 1)]
        for off, col in ((sh, BUBBLE_SHADOW), (0, BUBBLE)):
            pygame.draw.polygon(img, col, [(px + off, py + off) for px, py in pts])
            soft_shape(img, col, Rect(off, off, w, h))
        for i, l in enumerate(lines):
            img.blit(l, (20, 13 + i * lh))
    else:
        # up and to the right of Mote, trailing small circles toward it
        img = pygame.Surface((140, 128)).convert()
        img.fill(BUBBLE_KEY)
        for off, col in ((sh, BUBBLE_SHADOW), (0, BUBBLE)):
            for r, cx, cy in ((7, 14, 116), (11, 30, 96)):   # trail toward Mote
                pygame.draw.circle(img, col, (cx + off, cy + off), r)
            pygame.draw.ellipse(img, col, Rect(8 + off, 2 + off, 128, 84))
        if key[0] == 'think':
            for i in range(3):
                on = key[1] == i
                pygame.draw.circle(img, on and BUBBLE_TEXT or BUBBLE_DOT,
                                   (48 + 24 * i, 44), on and 7 or 5)
        else:
            draw_picture(key[1], img, 72, 46, NEED_PICTURE, BUBBLE)
        x = max(10, min(W - 150, right - 8))
        y = max(10, top - 112)
    img.set_colorkey(BUBBLE_KEY)
    return Rect((x, y), img.get_size()), img


class Mote:
    def __init__(self, egg=False):
        self.stage = egg and 'egg' or 'out'    # egg, shell (just hatched), out
        self.egg_t0 = now()
        self.cracks = 0
        self.crack_t = -10.0
        self.hearing_t = None      # a voice started at the egg
        self.out_at = None         # climbs out of the shell then
        self.prompt_img = None
        self.shown_growth = 0.0    # size follows growth, smoothly
        self.state = 'awake'       # awake, drowsy, asleep, waking, sunrise
        self.since = now()
        self.dark_since = None
        self.bright_since = None
        self.room = []             # (time, lux) of recent uncovered readings
        self.next_blink = now() + 2
        self.blink_until = 0
        self.trust = TRUST_START
        self.expr = None           # face: notice, flinch, happy, calm, annoyed
        self.expr_until = 0        # 0 = until something changes it
        self.expr_since = now()
        self.phase = 0.0           # breathing, kept smooth when its pace changes
        self.felt = '-'            # last thing felt, for the debug corner
        self.finger = None
        self.pet_px = 0.0          # px stroked in this petting session
        self.pet_gain = 0          # trust this session has given
        self.pet_last = 0
        self.pokes = []
        self.scale = MOOD_SCALE[self.mood()]
        self.x = float(W / 2)
        self.last_t = now()
        self.body = None
        self.color = BODY
        self.door = False          # keyboard out: the outside room shows
        self.door_t = -10.0        # when the keyboard last moved
        self.light_quiet_until = 0 # ignore light until then (the slide tilts it)
        self.ignored = []          # lux readings ignored since the slide moved
        self.outside_pending = False   # note what it saw once the light settles
        self.memories = []         # (time, text), the last MEMORIES events
        self.stir_since = -10.0    # a clap while asleep
        self.wants = None          # the newest thing Mote wants to say (a trigger)
        self.wants_t = 0.0         # when it wanted it
        self.startle = None        # (time, trust, memories) before the last fright
        self.awake_since = 0.0
        self.listening = False     # someone is talking: ripples
        self.listen_since = 0.0
        self.voice = None          # a recording for the mind to answer
        self.life = []             # every memory since hatching (for the goodbye)
        self.growth = 0
        self.day = 1
        self.naps = 0
        self.met = 0               # needs met so far (to come out of the shell)
        self.ever_empty = False    # the assessment flag (Part 4)
        self.first_word = None     # what it heard at the egg (item 9)
        self.hello_case = None     # hatched, waiting for the hello's words
        self.gone = False          # it went out into the world: the ending (item 8)
        self.needs = [Need(*row) for row in NEEDS]
        self.need = dict([(n.name, n) for n in self.needs])
        self.empty_acc = 0.0       # s a need has stayed empty (growth -1 per 10 s)
        self.lamp = True           # the floor lamp (off: the room dims, naps count)
        self.napping = False       # asleep with the lamp off: a nap is running
        self.nap_t0 = 0.0
        self.nap_len = 0.0
        self.morning = False       # just woke at sunrise: covering doesn't count yet
        self.overslept = False
        self.early_wakes = 0       # woken early from a nap (the 3rd -> angry)
        self.nap_block_until = 0.0 # angry: won't nap until then
        self.ending = None         # ready (asks to go out), outside, wave, leave
        self.ready_at = None       # asks to go out then
        self.go_anyway = False     # said "not yet" once: next time it goes
        self.ending_t = 0.0
        self.bye_until = None      # the goodbye line is shown until then
        self.seed = BLOB_SEED      # the wobble tables are made once, at start
        # a few soft blots near the edge, on the lower right (away from the wash)
        self.blots = [(random.uniform(-0.6, 1.8), random.uniform(0.7, 0.8),
                       random.uniform(6, 11)) for i in range(3)]
        self.glance = (0, 0)       # eyes slide a few px now and then
        self.reach_x, self.reach_until = 0, 0.0   # moves toward the ball
        self.next_glance = now() + 3
        self.set_personality(random.choice(PERSONALITY_ORDER), 'random for now')

    def set_personality(self, name, why):
        # colour and rule tweaks (Part 3a)
        global MIND_GAP
        p = PERSONALITIES[name]
        self.personality = name
        self.base_color = p['color']
        for n in self.needs:
            row = [r for r in NEEDS if r[0] == n.name][0]
            n.every = p.get('rate', {}).get(n.name, row[1])
            n.amount = p.get('refill', {}).get(n.name, row[2])
        self.out_after = p.get('out_after', OUT_AFTER)
        self.nap_extra = p.get('nap_extra', 0.0)
        MIND_GAP = p.get('talk_gap', TALK_GAP)
        log('personality: %s (%s)' % (name, why))
        note('personality ' + name)

    def lowest_need(self):
        # the low need with the lowest value (table order breaks ties), or None
        low = [n for n in self.needs if n.low()]
        if not low:
            return None
        low.sort(lambda a, b: cmp(a.value, b.value))
        return low[0]

    def needs_text(self):
        return ','.join(['%s:%d' % (n.name, n.value) for n in self.needs])

    def grow(self, d, why):
        old = self.growth
        self.growth = max(0, min(GROW_MAX, self.growth + d))
        if self.growth != old:
            log('growth %d -> %d (%s)' % (old, self.growth, why))
            note('growth %d' % self.growth)

    def event(self, name):
        # one row of the event table: expression, chirp, memory, mind line
        row = EVENT_TABLE[name]
        log('event %s' % name)
        note('event ' + name)
        if row['expr']:
            self.set_expr(row['expr'], row['secs'])
        if row['chirp']:
            chirp(row['chirp'])
        if row['memory']:
            self.remember(row['memory'])
        if row['say'] == 2 and MIND:                     # a fixed line, said at once
            MIND.say(row['line'], name, 'fixed line')
        elif row['say']:
            self.want(name)

    def feed_need(self, name, amount=None):
        # refill one need; runs the met / too-much events. Returns the result
        n = self.need[name]
        got = n.refill(amount)
        log('need %s: %s -> %d' % (name, got, n.value))
        if got == 'much':
            self.event('much-' + name)
            self.grow(-1, 'too much ' + name)
        else:
            self.met += 1
            if self.stage == 'shell' and self.met >= self.out_after and not self.out_at:
                self.out_at = now() + OUT_DELAY          # after this line is shown
            if got == 'met-low':
                self.grow(1, name + ' met while low')
            if 'met-' + name in EVENT_TABLE:
                self.event('met-' + name)
        return got

    def can_eat(self):
        return self.state == 'awake' and self.stage != 'egg' and self.expr not in ('hide',)

    def feel_prop(self, name, ball=None):
        # a prop reached Mote: 'berry' from the bowl, 'ball' to bat back
        if not self.can_eat():
            log('%s reached Mote while %s: ignored' % (name, self.state))
            return
        if name == 'berry':
            self.feed_need('hunger')
        elif name == 'ball':
            got = self.feed_need('play')
            if got != 'much':
                crossed = self.need['sleep'].change(-PLAY_SLEEP_COST)
                log('play cost sleep: %s' % self.need['sleep'])
                if crossed:
                    self.event('%s-sleep' % crossed)

    def chase(self, ball_x):
        # the ball is coming: lean and hop a little toward it (not from the shell)
        if self.stage != 'out':
            return
        self.reach_x = max(W / 2, min(ball_x - 120, W / 2 + 50))
        self.reach_until = now() + BALL_OUT + 0.5

    def egg_tap(self):
        # a tap on the egg: one crack; enough cracks hatch it
        if self.hearing_t is not None:
            return                                       # the voice is cracking it
        log('egg tapped')
        note('egg tap')
        self.crack()
        if self.cracks >= HELLO_TAPS:
            self.hatch('nothing', 'taps')

    def crack(self):
        self.cracks += 1
        self.crack_t = now()
        chirp('crack')

    def egg_listen(self):
        self.hearing_t = now()
        log('egg hears a voice')
        note('egg hears')

    def egg_heard(self, pcm=None):
        # the hello ended: measure it (Part 3a), hatch, and (item 9) send it
        # to the mind for its words
        self.hello_pcm = pcm
        if self.hearing_t is None:
            self.hearing_t = now()
        base = (MIC and MIC.baseline()) or 1
        top = max(VOICE_TIMES * base, VOICE_FLOOR)
        lv = [l for s, l in (MIC and MIC.levels or [])
              if s >= self.hearing_t - 1.5 and l > top]
        if not lv:
            self.hatch('nothing', 'no voice in the recording')
            return
        secs = len(lv) * 0.1
        level = sum(lv) / len(lv) - base
        if secs >= HELLO_LONG:
            case = 'long'
        elif level < HELLO_QUIET:
            case = 'quiet'
        elif level > HELLO_LOUD:
            case = 'loud'
        else:
            case = 'short'
        self.hatch(case, 'voice %.1f s, level %d above the room (%d); quiet < %d, loud > %d, long >= %.1f s'
                   % (secs, level, base, HELLO_QUIET, HELLO_LOUD, HELLO_LONG))

    def egg_tick(self):
        t = now()
        if self.hearing_t is not None:                   # a crack per second of voice
            while self.cracks < min(HELLO_TAPS, 1 + int(t - self.hearing_t)):
                self.crack()
            if t - self.hearing_t > HELLO_WAIT:          # the mic never finished
                self.hatch('nothing', 'voice never ended')
        elif t - self.egg_t0 >= HELLO_WAIT:
            self.hatch('nothing', 'silence')

    def listen_open(self):
        # the egg's mic window (Part 2 step 1)
        return self.stage == 'egg' and (self.hearing_t is not None
                                        or now() - self.egg_t0 < HELLO_WAIT)

    def hatch(self, case, why):
        name = HELLO_PERSONALITY[case] or random.choice(PERSONALITY_ORDER)
        log('hatched: hello %s (%s)' % (case, why))
        note('hatched ' + case)
        self.stage = 'shell'
        self.since = now()
        self.set_personality(name, 'hello ' + case)
        self.event('hatched-' + case)
        pcm = getattr(self, 'hello_pcm', None)
        self.hello_pcm = None
        if case != 'nothing' and pcm and HELLO_MIND and MIND and MIND.ready \
                and not MIND.asked:
            # the first line waits (up to HELLO_ASR_WAIT) for the hello's words
            self.wants = None
            self.hello_case = case
            MIND.ask_voice(pcm, self, 'hello')
        elif MIND:
            MIND.drop()                                  # forget any streamed hello

    def feel_hello(self, text):
        # the hello's words came back from the mind (None: nothing usable)
        case, self.hello_case = self.hello_case, None
        if text:
            text = ' '.join(text.replace('|', ' ').replace('\t', ' ').split())
            words = [w.strip('.,!?"\'').lower() for w in text.split()]
            if len(words) > HELLO_MAX_WORDS or len(text) > 50:
                log('hello words skipped (too long): %s' % text)
                text = None
            elif [w for w in words if w in HELLO_SKIP]:
                log('hello words skipped (not friendly)')
                text = None
        if text:
            self.first_word = text
            self.remember('first heard "%s"' % text.lower().strip('.!?'))
            note('first word ' + text)
            if MIND:
                MIND.prefix = first_try(text)
            log('first word: %s' % text)
        if case:
            self.want('hatched-' + case)

    def outside(self):
        # out in the world (or on its way): the outside shows, keyboard or not
        return self.ending in ('outside', 'wave', 'leave')

    def go_out(self):
        # grown and the keyboard slid out (Part 2 step 13)
        if self.ever_empty and not self.go_anyway:
            log('not yet: a need went empty (one more day)')
            self.ending = None
            self.go_anyway = True
            self.event('not-yet')
            return
        log('goes outside')
        note('goes outside')
        self.wants = None                                # only the goodbye now
        self.ending, self.ending_t = 'outside', now()
        self.set_expr('peek', PEEK_TIME)
        chirp('wow')

    def tick_ending(self, t):
        if self.ready_at and t >= self.ready_at and self.state == 'awake' and not self.ending:
            self.ready_at = None
            self.ending = 'ready'
            self.event('ready')
        if self.ending == 'ready' and self.door and self.door_k() >= 1 \
                and self.state == 'awake':
            self.go_out()
        elif self.ending == 'outside' and t - self.ending_t >= PEEK_TIME:
            self.ending, self.ending_t = 'wave', t       # turns back and waves
            self.event('goodbye')
        elif self.ending == 'wave':
            if MIND and MIND.said and MIND.said[1] == 'goodbye' and self.bye_until is None:
                self.bye_until = MIND.said[2]
            if (self.bye_until and t >= self.bye_until) or t - self.ending_t > 30:
                log('hops away')
                self.ending, self.ending_t = 'leave', t
                self.set_expr('hop', 0)
        elif self.ending == 'leave' and self.x >= W + 140:
            log('gone out into the world')
            note('gone')
            self.gone = True

    def tap_lamp(self):
        # the floor lamp: off dims the room, and sleep then counts as a nap
        if self.state not in ('awake', 'drowsy'):
            log('lamp tapped while %s: ignored' % self.state)
            return
        self.lamp = not self.lamp
        chirp('tap')
        log('lamp %s' % (self.lamp and 'on' or 'off'))
        note('lamp ' + (self.lamp and 'on' or 'off'))

    def nap_left(self):
        # 0 (just fell asleep) .. 1 (the nap is done): the moon's place
        if not self.napping:
            return None
        return max(0.0, min(1.0, (now() - self.nap_t0) / self.nap_len))

    def end_nap(self):
        # the nap is done: the sun rises (the sensor may still be covered)
        self.napping = False
        self.state, self.since = 'sunrise', now()
        log('nap done: sunrise')
        note('sunrise')

    def after_sunrise(self):
        # the sun is up: a new day, sleep full, growth +2, a stretch
        t = now()
        self.state, self.since = 'awake', t
        self.awake_since = t
        self.lamp = True
        self.morning, self.overslept = True, False
        self.early_wakes = 0
        self.naps += 1
        self.day += 1
        n = self.need['sleep']
        if n.low():
            self.grow(1, 'sleep met while low')
        n.value, n.acc = NEED_MAX, 0.0
        self.grow(NAP_GROW, 'nap %d done' % self.naps)
        log('day %d begins (naps %d)' % (self.day, self.naps))
        self.event('sunrise')
        if self.naps >= NAPS_TO_GROW and not self.ending:
            self.ready_at = t + READY_DELAY              # after the sunrise line

    def woke_early(self):
        # uncovered before the nap was done: groggy, or angry the 3rd time
        self.early_wakes += 1
        log('woken early from a nap (%d)' % self.early_wakes)
        if self.early_wakes >= EARLY_ANGRY:
            self.early_wakes = 0
            self.nap_block_until = now() + NAP_BLOCK
            self.event('angry')
            self.change_trust(ANGRY_TRUST, 'woken again and again', False)
            log('angry: no naps for %d s' % NAP_BLOCK)
        else:
            self.event('woke-early')
            self.grow(-1, 'woken early')

    def tick_needs(self, dt):
        if self.state in ('asleep', 'waking', 'sunrise') or self.stage == 'egg' \
                or self.outside():
            return
        for n in self.needs:
            crossed = n.tick(dt)
            if crossed:
                log('need %s %s (%s)' % (n.name, crossed, self.needs_text()))
            if crossed == 'low':
                self.event('low-' + n.name)
            elif crossed == 'empty':
                self.event('empty-' + n.name)
                self.grow(-1, n.name + ' empty')
                if not self.ever_empty:
                    self.ever_empty = True
                    log('assessment: a need went empty (not-yet ending)')
        if [n for n in self.needs if n.empty()]:
            self.empty_acc += dt                         # real seconds, even in fast mode
            if self.empty_acc >= EMPTY_GROW_EVERY:
                self.empty_acc -= EMPTY_GROW_EVERY
                self.grow(-1, 'a need stayed empty')
        else:
            self.empty_acc = 0.0

    def mood(self):
        for top, name in MOODS:
            if self.trust <= top:
                return name

    def change_trust(self, d, why, say=True):
        # say=False when another line covers it (the peek-out, the door)
        old, old_mood = self.trust, self.mood()
        self.trust = max(0, min(10, self.trust + d))
        msg = 'trust %d -> %d (%s)' % (old, self.trust, why)
        if self.mood() != old_mood:
            msg += ', mood %s -> %s' % (old_mood, self.mood())
            if say and MOOD_LINES:
                self.want('mood-' + self.mood())
        log(msg)
        note('trust %d' % self.trust)

    def want(self, trigger):
        # the mind sends only the newest, so this replaces any older wish
        if self.outside() and trigger != 'goodbye':
            return                                       # only the goodbye now
        if self.wants and self.wants != trigger:
            log('wants %s (replaces %s)' % (trigger, self.wants))
        self.wants = trigger
        self.wants_t = now()

    def memory_text(self, everything=False):
        # "what,seconds ago|..." for mote-mind; everything = its whole life
        t = now()
        mems = self.memories
        if everything:                                   # each thing once, newest 20
            last = {}
            for s, m in self.life:
                last[m] = s
            mems = [(s, m) for m, s in last.items()]
            mems.sort()
            mems = mems[-20:]
        return '|'.join(['%s,%d' % (clean(m), t - s) for s, m in mems])

    def what(self, trig):
        # what happened, for the mind: the event table's text; the goodbye
        # also names its hello and its favourite things (Part 3c)
        text = EVENT_TABLE[trig]['what']
        if trig != 'goodbye':
            return text
        counts = {}
        for _, m in self.life:
            counts[m] = counts.get(m, 0) + 1
        nice = ['played with the ball', 'ate a berry', 'was petted', 'held',
                'slept and grew', 'climbed out of the shell']
        fav = [(counts[m], m) for m in nice if m in counts]
        fav.sort()
        fav.reverse()
        hello = [m for _, m in self.life if m.startswith('hatched')]
        if hello:
            text += '. You remember that you %s' % hello[0]
        if fav:
            text += '. Your favourite things: ' + ', '.join(
                ['%s (%d times)' % (m, c) for c, m in fav[:2]])
        return text + '. End with Bye.'

    def set_expr(self, expr, secs=0):
        if expr != self.expr:
            self.expr_since = now()
        self.expr = expr
        self.expr_until = secs and now() + secs or 0

    def set_state(self, state, lux):
        log('lux=%-3s %s -> %s' % (lux, self.state, state))
        note(state)
        if state == 'drowsy' and self.state == 'awake' \
                and now() - self.awake_since >= AWAKE_FOR_GOODNIGHT:
            self.want('goodnight')
        elif state == 'awake' and self.wants == 'goodnight':
            self.wants = None                            # uncovered again in time
        old = self.state
        self.state = state
        self.since = now()
        if state == 'awake':
            self.awake_since = self.since
            if old == 'waking' and self.napping:         # uncovered too soon
                self.napping = False
                self.woke_early()
        if state == 'asleep' and not self.lamp and not self.napping:
            self.napping = True                          # a nap starts
            self.nap_t0 = self.since
            self.nap_len = (self.naps and NAP_LATER or NAP_FIRST) + self.nap_extra
            log('nap starts (%.0f s)' % self.nap_len)
            note('nap')
        elif state == 'asleep' and self.napping:
            log('nap goes on')                           # dark again in time
        if state == 'waking' and not self.napping:
            chirp('wake')
            self.remember('woke up')
            self.want('wake')
        if state != 'awake':
            self.finger = None
            self.set_expr(None)

    def hit(self, pos):
        return self.body is not None \
            and self.body.inflate(2 * MARGIN, 2 * MARGIN).collidepoint(pos)

    def remember(self, text):
        self.memories = (self.memories + [(now(), text)])[-MEMORIES:]
        self.life.append((now(), text))
        log('memory: %s (%d kept)' % (text, len(self.memories)))

    def feel_slide(self, state, first=False):
        # state is 'open' or 'closed'; first = the reading at startup
        if state is None or (state == 'open') == self.door:
            return
        t = now()
        self.door = state == 'open'
        if first:
            self.door_t = t - DOOR_WIPE                  # no wipe, no trust
            log('keyboard already %s' % state)
            return
        self.door_t = t
        self.light_quiet_until = t + LIGHT_IGNORE
        if MIC:
            MIC.mute_until = max(MIC.mute_until, t + SNAP_MUTE)
        if self.startle and t - self.startle[0] < SNAP_UNDO and self.expr == 'hide':
            # the keyboard snaps as it slides, just before the switch: not a clap
            st, self.trust, self.memories = self.startle
            self.startle = None
            self.set_expr(None)
            log('the "clap" %.1f s ago was the keyboard: fright undone, trust %d' % (
                t - st, self.trust))
            note('fright undone (keyboard)')
        log('keyboard %s (light ignored for %.1f s)' % (state, LIGHT_IGNORE))
        note('door ' + state)
        if self.ending or self.stage == 'egg':
            return                                       # the ending handles the door
        if self.door and self.state == 'asleep':
            log('door opened while asleep: Mote does not see it')
        elif self.door:
            self.set_expr('peek', PEEK_TIME)
            chirp('wow')
            self.felt = 'saw outside'
            self.change_trust(DOOR_TRUST, 'door opened', False)
            self.outside_pending = True
        else:
            if self.outside_pending:
                log('door closed before the light settled: nothing remembered')
            self.outside_pending = False
            if self.expr == 'peek':
                self.set_expr(None)
            if self.state != 'asleep':
                self.felt = 'back inside'

    def door_k(self):
        # how far the door is open on screen: 0 = inside .. 1 = the outside room
        k = (now() - self.door_t) / DOOR_WIPE
        if self.outside():
            return 1.0
        if self.door:
            return min(1.0, k)
        return max(0.0, 1.0 - k)

    def room_level(self):
        if not self.room:
            return 0
        return max([l for _, l in self.room])

    def light_limits(self):
        # (covered at or below, uncovered at or above), from the room's level
        room = self.room_level()
        return max(DARK, int(room * DARK_SHARE)), max(BRIGHT, int(room * BRIGHT_SHARE))

    def feel_light(self, lux):
        t = now()
        if lux is None:
            return
        if t < self.light_quiet_until:
            self.ignored.append(lux)
            return
        if self.ignored:
            msg = 'light ignored: %d readings, lux %d-%d' % (len(self.ignored),
                min(self.ignored), max(self.ignored))
            log(msg)
            note(msg)
            self.ignored = []
        if self.outside_pending:
            self.outside_pending = False
            kind = lux >= OUTSIDE_BRIGHT and 'bright' or 'dim'
            self.remember('saw outside (%s)' % kind)
            note('saw outside %s (lux %d)' % (kind, lux))
            self.want('door-' + kind)
        dark, bright = self.light_limits()
        if lux > dark:
            # the room's level; while covered, the last one is kept
            self.room = [(s, l) for s, l in self.room if t - s < ROOM_WINDOW] + [(t, lux)]
        if lux <= dark:
            if self.dark_since is None:
                log('covered: lux %d <= %d (room %d)' % (lux, dark, self.room_level()))
            self.bright_since = None
            if self.dark_since is None:
                self.dark_since = t
        elif lux >= bright:
            self.dark_since = None
            if self.bright_since is None:
                self.bright_since = t
        if self.stage == 'egg' or self.outside():
            return                                       # the egg doesn't sleep
        if self.state == 'sunrise':
            return                                       # wakes whatever the light
        if self.morning:
            if self.bright_since is not None:
                self.morning = False                     # uncovered after sunrise
            elif self.dark_since is not None and not self.overslept \
                    and t - max(self.dark_since, self.since) >= OVERSLEEP:
                self.overslept = True                    # kept covered: oversleeps
                log('overslept')
                self.event('groggy')
                self.grow(-1, 'overslept')
            return
        if self.state == 'awake' and self.dark_since is not None \
                and t < self.nap_block_until:
            return                                       # angry: won't nap
        if self.state == 'awake' and self.dark_since is not None:
            self.set_state('drowsy', lux)
        elif self.state == 'drowsy':
            if self.bright_since is not None:
                self.set_state('awake', lux)
            elif t - self.dark_since >= SLEEP_AFTER:
                self.set_state('asleep', lux)
        elif self.state == 'asleep' and self.bright_since is not None:
            # first bright reading: eyes start opening at once (feels instant)
            self.set_state('waking', lux)
        elif self.state == 'waking' and self.dark_since is not None:
            # dark again before the eyes are fully open: back to sleep
            self.set_state('asleep', lux)

    def feel_sound(self, name, level, base):
        t = now()
        if name == 'loud':
            log('loud sound %d (baseline %d), not a clap' % (level, base))
            note('loud, not a clap')
            return
        log('clap %d (baseline %d)' % (level, base))
        if not CLAP_ON and level:          # level 0 = a staged fright (show mode)
            log('clap ignored (CLAP_ON is off)')
            return
        if self.state not in ('awake', 'waking'):
            # asleep (or dozing off): it stirs and rolls over, stays asleep
            self.stir_since = t
            log('clap while %s: stirs' % self.state)
            note('stir (%s)' % self.state)
            return
        if self.state == 'waking':
            self.set_state('awake', '')
        secs = self.mood() == 'fond' and HIDE_FOND or HIDE_TIME
        self.finger = None
        if self.wants:
            log('fright: %s not said' % self.wants)
            self.wants = None
        self.startle = (t, self.trust, list(self.memories))
        self.set_expr('hide', secs)
        chirp('yelp')
        self.felt = 'startled'
        note('startle')
        self.change_trust(CLAP_TRUST, 'loud sound', False)
        self.remember('startled by a loud sound')

    def feel_voice(self, name, pcm):
        # someone talks: 'listen' (started), 'heard' (pcm = the recording),
        # 'unheard' (listening stopped: asleep, hiding or thinking)
        if name == 'listen':
            self.listening = True
            self.listen_since = now()
            note('listen')
        elif name == 'heard':
            self.listening = False
            self.voice = pcm
            note('heard %.1f s' % MIC.heard_secs)
        else:
            self.listening = False
            note('unheard')

    def feel_heard(self, text, nothing=False):
        # the mind's answer to speech arrived (text = what it heard, if known)
        if nothing:
            return
        if text:
            text = text.replace('|', ' ').replace('\t', ' ')
            if len(text) > 40:
                text = text[:40].rsplit(' ', 1)[0] + '...'
            self.remember('heard "%s"' % text)
            note('heard "%s"' % text)
        else:
            self.remember('heard a voice')
        self.change_trust(VOICE_TRUST, 'gentle voice', False)

    def feel_touch(self, name, pos):
        if self.outside():
            return                                       # it's leaving
        if self.stage == 'egg':
            if name == 'down':
                self.egg_tap()
            return
        if self.stage == 'shell' and name in ('poke', 'pet', 'hold') and self.state == 'awake':
            if self.expr != 'duck':                      # too new to be touched
                log('touch %s in the shell: ducks' % name)
                self.event('duck')
            return
        if name in ('poke', 'pet', 'hold') and self.state != 'awake':
            log('touch %s ignored (%s)' % (name, self.state))
            note('touch %s (ignored, %s)' % (name, self.state))
        if self.state != 'awake':
            return
        if self.expr == 'hide':
            # hiding: only a still, comforting hold reaches it
            if name == 'hold':
                log('held while hiding: comes out early')
                note('hide ended by hold')
            else:
                if name in ('poke', 'pet'):
                    log('touch %s ignored (hiding)' % name)
                    note('touch %s (ignored, hiding)' % name)
                return
        t = now()
        if name in ('poke', 'pet', 'hold'):
            log('touch %s at %s' % (name, pos))
            note('touch ' + name)
            self.felt = name
        if name in ('down', 'move'):
            self.finger = pos
            if name == 'down' and self.expr not in ('flinch', 'annoyed'):
                self.set_expr('notice')
        elif name == 'poke':
            self.pokes = [p for p in self.pokes if t - p < POKES_WITHIN] + [t]
            if len(self.pokes) >= POKES_ANNOY:
                self.pokes = []
                self.felt = 'poked a lot'
                note('touch annoyed')
                self.event('annoyed')
                self.change_trust(-1, 'poked a lot')
            elif self.expr != 'annoyed':
                self.event('poke')
        elif name == 'pet':
            if self.expr != 'happy':
                chirp('purr')
            self.set_expr('happy')
        elif name == 'hold':
            self.event('hold')
            self.change_trust(1, 'held')
            self.feed_need('affection')
        elif name == 'up':
            self.finger = None
            if self.expr == 'happy':
                self.set_expr('happy', 0.8)      # keeps smiling between swipes
            elif self.expr in ('notice', 'calm'):
                self.set_expr(None)

    def update(self, stroked):
        # stroked = px petted since the last frame
        t = now()
        dt = t - self.last_t
        self.last_t = t
        if self.state == 'waking' and t - self.since >= WAKE_ANIM:
            self.set_state('awake', '')
        if self.state == 'asleep' and self.napping and t - self.nap_t0 >= self.nap_len:
            self.end_nap()
        if self.state == 'sunrise' and t - self.since >= SUNRISE_TIME:
            self.after_sunrise()
        if self.stage == 'egg':
            self.egg_tick()
        if self.out_at and t >= self.out_at and self.state == 'awake':
            self.out_at = None
            self.stage = 'out'
            log('out of the shell')
            self.event('out-shell')
        self.tick_ending(t)
        self.shown_growth += (self.growth - self.shown_growth) * min(1.0, dt * 1.5)
        self.tick_needs(dt)
        if self.state == 'awake' and t >= self.next_blink:
            self.blink_until = t + 0.15
            self.next_blink = t + random.uniform(2.5, 6.0)
        if t >= self.next_glance:
            self.glance = random.choice(((0, 0), (0, 0), (-4, 0), (4, 0), (3, -2), (-3, -2)))
            self.next_glance = t + random.uniform(1.5, 4.0)
        if self.expr == 'hide' and t >= self.expr_until:
            self.set_expr('peekout', PEEK_OUT)           # the coast is clear?
            chirp('peek')
            log('peeks out')
            note('peek out')
            self.want('peekout')
        if self.expr_until and t >= self.expr_until:
            self.set_expr(None)
        period = 2.2                                     # s per breath
        if self.state == 'asleep':
            period = 4.0
        elif self.expr == 'calm':
            period = 3.6                                 # held: slower
        self.phase = (self.phase + dt * 2 * math.pi / period) % (2 * math.pi)
        if self.pet_px and t - self.pet_last > PET_GAP:
            self.pet_px, self.pet_gain = 0.0, 0          # petting session over
        if stroked and self.state == 'awake' and self.stage == 'out':
            self.pet_px += stroked
            self.pet_last = t
            if self.pet_px >= PET_PX and self.pet_gain < PET_MAX:
                self.pet_px -= PET_PX
                self.pet_gain += 1
                self.change_trust(1, 'petted')
                if self.pet_gain == 1:           # once per petting session
                    self.feed_need('affection')
        # size and place follow the mood; fond Mote follows your finger
        target = MOOD_SCALE[self.mood()]
        self.scale += (target - self.scale) * min(1.0, dt * 3)
        tx = W / 2
        if self.mood() == 'fond' and self.finger:
            tx = max(250, min(W - 250, self.finger[0]))
        if t < self.reach_until:                     # hops after the ball
            tx = self.reach_x
        if self.stage != 'out':
            tx = W / 2                               # the egg and shell stay put
        step = 200 * dt
        if self.ending == 'leave':                   # hops away to the right
            tx, step = W + 300, LEAVE_SPEED * dt
        self.x += max(-step, min(step, tx - self.x))

    def lid(self):
        # 0 = eyes fully open, 1 = fully closed
        t = now()
        if self.state == 'asleep':
            return 1.0
        if self.state == 'sunrise':                      # opens as the sun comes up
            return max(0.0, min(1.0, 1.0 - ((t - self.since) / SUNRISE_TIME - 0.5) * 2))
        if self.state == 'drowsy':
            return min(0.6, 0.3 + (t - self.since) * 0.3)
        if self.state == 'waking':
            k = (t - self.since) / WAKE_ANIM
            return 1.0 - k + 0.4 * math.sin(k * math.pi * 3) * (1 - k)
        if t < self.blink_until:
            return 1.0
        if self.expr in ('annoyed', 'ugh'):
            return 0.45
        if self.expr == 'groggy':
            return 0.6
        if self.expr == 'sad':
            return 0.3
        if self.expr in ('hide', 'duck'):
            return 1.0
        if self.expr in ('notice', 'peek', 'peekout', 'stretch', 'hop') or self.listening:
            return 0.0
        if self.mood() == 'timid':
            return 0.25
        return 0.0

    def darkness(self):
        # 0 = awake .. 1 = asleep, for the background
        t = now()
        low = (not self.lamp) and LAMP_DIM or 0.0       # the lamp off dims the room
        if self.state == 'asleep':
            return min(1.0, low + (t - self.since) / 1.5)
        elif self.state == 'drowsy':
            return max(low, 0.4)
        elif self.state == 'waking':
            return max(low, 1.0 - (t - self.since) / WAKE_ANIM)
        elif self.state == 'sunrise':
            return max(0.0, 1.0 - (t - self.since) / SUNRISE_TIME)
        return low

    def background(self):
        # roughly the colour behind Mote (for things that fade into it)
        if self.door or self.outside():
            return mix(GRASS, DUSK, self.darkness() * DUSK_MIX)
        return mix(PAPER, DUSK, self.darkness() * DUSK_MIX)

    def body_color(self):
        # personality colour, shifted by mood, expression and the dark
        c = self.base_color
        mood = self.mood()
        if mood == 'timid':
            c = mix(c, (255, 255, 255), TIMID_PALE)
        elif mood == 'fond':
            c = mix(c, FOND_WARM, FOND_MIX)
        if self.expr == 'annoyed':
            c = mix(c, ANGRY_RED, 0.75)
        return mix(c, DUSK, self.darkness() * DUSK_MIX * 0.8)

    def draw_egg_stage(self, screen):
        # the egg in the middle of the room: rocks now and then and on each
        # crack; a ring pulses while it listens; the prompt underneath
        t = now()
        cx, bottom, h = W / 2, FLOOR_Y, EGG_H
        k = (t - self.egg_t0) % 3.0
        a = k < 1.2 and 0.1 * math.sin(k / 1.2 * math.pi * 3) * (1 - k / 1.2) or 0.0
        d = t - self.crack_t
        if d < 0.5:
            a += 0.18 * math.sin(d / 0.5 * math.pi * 4) * (1 - d / 0.5)
        area = draw_egg(screen, cx, bottom, h, a, self.cracks)
        self.body = area.inflate(-28, -28)
        if self.listen_open():
            bg = self.background()
            pace = self.hearing_t is not None and 0.5 or 1.4  # faster while it hears you
            for i in range(2):
                k = ((t - self.egg_t0) / pace + i / 2.0) % 1.0
                rx, ry = int(h * 0.48 + k * 50), int(h * 0.62 + k * 50)
                ring = Rect(cx - rx, bottom - h / 2 - ry, 2 * rx, 2 * ry)
                pygame.draw.ellipse(screen, mix(TEXT, bg, 0.3 + 0.7 * k), ring, 2)
                area = area.union(ring)
        if self.prompt_img is None and SAY_FONT:
            self.prompt_img = SAY_FONT.render(HELLO_PROMPT, 1, TEXT)
        if self.prompt_img:
            img = self.prompt_img
            r = Rect(cx - img.get_width() / 2, FLOOR_Y + 16, img.get_width(), img.get_height())
            screen.blit(img, r)
            area = area.union(r)
        return area

    def draw(self, screen):
        # draws Mote (not the background); returns the area it covered
        if self.stage == 'egg':
            return self.draw_egg_stage(screen)
        t = now()
        asleep = self.state == 'asleep'
        curled = asleep or self.state == 'sunrise'
        calm = self.expr == 'calm'
        breath = math.sin(self.phase)
        depth = 0.03
        bw, bh = BODY_W, BODY_H
        if curled:
            bw, bh = int(bw * 1.12), int(bh * 0.8)       # curled up, flatter
        if calm:                                         # held: settles, sinks
            k = min(1.0, (t - self.expr_since) / 0.6)
            bw, bh = int(bw * (1 + 0.08 * k)), int(bh * (1 - 0.12 * k))
            depth = 0.05                                 # deeper, slower breaths
        stretch = squash = hop = lean = 0
        if self.state == 'waking':
            stretch = math.sin((t - self.since) / WAKE_ANIM * math.pi) * 30
        if self.expr == 'stretch':                       # sunrise: a long stretch
            stretch = math.sin(min(1.0, (t - self.expr_since) / 1.2) * math.pi) * 40
        if self.expr == 'flinch':
            squash = 25 * max(0.0, self.expr_until - t) / 0.4
        if self.expr == 'peek':                          # rises, tall and alert
            stretch = 18 * min(1.0, (t - self.expr_since) / 0.4)
        if self.expr == 'eat':                           # chews: little squashes
            squash = 8 * abs(math.sin((t - self.expr_since) * math.pi * 4))
        hide = 0.0
        if self.expr == 'hide':
            hide = min(1.0, (t - self.expr_since) / 0.15)
        elif self.expr == 'peekout':
            hide = max(0.0, 1.0 - (t - self.expr_since) / 0.6)
        scale = self.scale * self.size() * (1 - 0.4 * hide)
        bw = int((bw * (1 + depth * breath) - stretch * 0.5 + squash) * scale)
        bh = int((bh * (1 - depth * breath) + stretch - squash) * scale)
        if self.expr in ('hop', 'play'):
            hop = int(abs(math.sin((t - self.expr_since) * math.pi / 0.4)) * 22 * scale)
        elif self.mood() == 'fond' and self.state == 'awake' and not calm and not hide \
                and not self.expr:
            hop = int(abs(math.sin(t * math.pi / 0.6)) * 8)
        if self.finger and self.expr == 'happy':
            lean = max(-15, min(15, (self.finger[0] - self.x) / 4))
        shake = 0
        if self.expr == 'annoyed':                       # shakes
            shake = int(math.sin(t * 2 * math.pi * 8) * 5)
        elif self.expr == 'hide':                        # trembles
            shake = int(math.sin(t * 2 * math.pi * 12) * 3)
        if asleep and t - self.stir_since < STIR_TIME:   # stirs: rolls a little
            k = (t - self.stir_since) / STIR_TIME
            shake = int(math.sin(k * math.pi * 2) * 14 * (1 - k))
        if self.expr == 'wave':                          # rocks side to side: bye!
            lean = int(math.sin((t - self.expr_since) * 2 * math.pi * 1.2) * 12)
        if self.expr == 'groggy':                        # slow sway
            lean = int(math.sin((t - self.expr_since) * math.pi * 0.8) * 6)
        cx = int(self.x + lean + shake)
        base = self.base_y() + int(50 * hide)
        body = Rect(cx - bw / 2, base - hop - bh + bh / 16, bw, bh)   # flat bottom on the floor
        self.body = body
        self.color = color = self.body_color()

        # soft shadow on the floor, smaller while hopping
        sw = int(bw * 0.8 * (1 - min(0.4, hop / 60.0)))
        shadow = Rect(cx - sw / 2, base - 6, sw, 14)
        pygame.draw.ellipse(screen, mix(FLOOR_SHADOW, DUSK, self.darkness() * DUSK_MIX), shadow)
        # the body: a wobbly watercolour blob, a lighter wash, a few blots
        cy = body.centery
        pygame.draw.polygon(screen, color, blob(cx, cy, bw / 2, bh / 2, t, self.seed))
        wash = mix(color, (255, 255, 255), WASH_LIGHT)
        pygame.draw.polygon(screen, wash, blob(cx - bw / 14, cy - bh / 10,
            bw * 0.36, bh * 0.33, t, self.seed + 2, 16))
        blot = mix(color, INK, BLOT_DARK)
        for a, d, r in self.blots:
            pygame.draw.circle(screen, blot, (int(cx + math.cos(a) * bw / 2 * d),
                int(cy + math.sin(a) * bh / 2 * d)), max(2, int(r * scale)))
        area = body.inflate(16, 16).union(shadow)

        ey = body.top + bh * 36 / 100
        self.draw_face(screen, cx, ey, bw, bh, scale)
        if self.stage == 'shell':                        # sits in its half-shell
            area = area.union(draw_shell(screen, W / 2, FLOOR_Y, EGG_H,
                                         self.darkness() * DUSK_MIX))

        # floating z's while asleep
        if asleep and FONT:
            for i in range(3):
                k = ((t - self.since) / 3.0 + i / 3.0) % 1.0
                img = FONT.render('z', 1, mix(PAPER, self.background(), k))
                pos = (int(cx + bw / 2 - 10 + k * 60), int(body.top - 20 - k * 120))
                screen.blit(img, pos)
                area = area.union(Rect(pos, img.get_size()))

        # a small heart floats up every 1.6 s while held
        if calm:
            k = ((t - self.expr_since) % 1.6) / 1.6
            s = 9
            hx = int(cx + bw / 4 + math.sin(k * math.pi * 2) * 6)
            hy = int(body.top - 6 - k * 70)
            draw_heart(screen, hx, hy, s, mix(HEART, self.background(), k))
            area = area.union(Rect(hx - s - 2, hy - s - 2, 2 * s + 4, 3 * s))

        # listening: ripples spread out from its sides, two at a time
        if self.listening:
            for side, a0, a1 in ((-1, 0.75 * math.pi, 1.25 * math.pi),
                                 (1, -0.25 * math.pi, 0.25 * math.pi)):
                ex = cx + side * (bw / 2 - 12)
                for i in range(2):
                    k = ((t - self.listen_since) / 0.8 + i / 2.0) % 1.0
                    r = int(10 + k * 36)
                    ring = Rect(ex - r, ey - r, 2 * r, 2 * r)
                    pygame.draw.arc(screen, mix(TEXT, self.background(), k),
                                    ring, a0, a1, 3)
                area = area.union(Rect(ex - 50, ey - 50, 100, 100))
        return area

    def draw_face(self, screen, cx, ey, bw, bh, scale):
        # tiny dark eyes and one line for a mouth (Part 1)
        t = now()
        lid = max(0.0, min(1.0, self.lid()))
        s = max(0.45, scale)
        ink = mix(INK, DUSK, self.darkness() * 0.3)
        lw = max(2, int(round(3 * s)))                   # line width
        ew, eh = max(4, int(7 * s)), max(5, int(11 * s)) # eye oval
        gap = max(9, int(bw * 0.12))                     # eye centre from the middle
        look = list(self.glance)
        if self.finger and self.mood() != 'timid':
            dx, dy = self.finger[0] - cx, self.finger[1] - ey
            d = max(1.0, math.sqrt(dx * dx + dy * dy))
            look = [int(4 * dx / d), int(3 * dy / d)]
        if self.expr == 'peek':                          # looking around
            look = [int(6 * math.sin((t - self.expr_since) * 2 * math.pi / 1.5)), -2]
        elif self.expr == 'peekout':                     # wary: quick glances
            look = [int(6 * math.sin((t - self.expr_since) * 2 * math.pi / 0.5)), -2]
        elif self.expr == 'ugh':                         # turns away
            look = [int(bw * 0.12), 1]
        elif self.ending == 'ready' and not self.finger and int(t / 1.5) % 2 == 0:
            look = [0, 4]                                # glances at the bottom edge
        ex0, ey0 = cx + look[0], ey + look[1]
        ex0 = max(cx - bw / 4, min(cx + bw / 4, ex0))
        e = self.expr
        for side in (-1, 1):
            ex = ex0 + side * gap
            if e in ('happy', 'eat', 'hop', 'play', 'wave'):   # ^ ^
                pygame.draw.lines(screen, ink, 0, [(ex - ew, ey0 + eh / 4),
                    (ex, ey0 - eh / 3), (ex + ew, ey0 + eh / 4)], lw)
            elif e == 'calm' or (e == 'stretch' and lid < 0.95):   # u u
                pygame.draw.lines(screen, ink, 0, [(ex - ew, ey0 - eh / 5),
                    (ex - ew / 2, ey0 + eh / 4), (ex + ew / 2, ey0 + eh / 4),
                    (ex + ew, ey0 - eh / 5)], lw)
            elif e == 'flinch':                          # > <
                pygame.draw.lines(screen, ink, 0, [(ex + ew * side, ey0 - eh / 2),
                    (ex - ew * side, ey0), (ex + ew * side, ey0 + eh / 2)], lw)
            elif lid >= 0.95:                            # closed: a short line
                pygame.draw.line(screen, ink, (ex - ew, ey0 + 1), (ex + ew, ey0 + 1), lw)
            else:
                h = max(2, int(eh * (1 - lid)))
                capsule(screen, ink, ex, ey0 + eh / 2 - h / 2, ew, h)
        # the mouth
        my = ey + int(bh * 0.2)
        mw = max(6, int(bw * 0.07))
        kind = self.mouth()
        if kind == 'open':
            ow, oh = max(5, int(9 * s)), max(5, int(11 * s))
            if e == 'eat':                               # chewing
                oh = max(3, int(oh * (0.4 + 0.6 * abs(math.sin((t - self.expr_since) * math.pi * 4)))))
            pygame.draw.ellipse(screen, ink, Rect(cx - ow / 2, my - oh / 2, ow, oh))
        elif kind == 'flat':
            pygame.draw.line(screen, ink, (cx - mw, my), (cx + mw, my), lw)
        else:
            pts = []
            for i in range(7):
                k = i / 6.0 * 2 - 1                      # -1 .. 1
                if kind == 'smile':
                    dy = (1 - k * k) * 5 * s
                elif kind == 'frown':
                    dy = -(1 - k * k) * 5 * s
                else:                                    # wavy (groggy, ugh)
                    dy = math.sin(k * math.pi * 2) * 2.5 * s
                pts.append((cx + int(k * mw), my + int(dy)))
            pygame.draw.lines(screen, ink, 0, pts, lw)

    def mouth(self):
        e = self.expr
        if self.state in ('asleep', 'sunrise'):
            return 'flat'
        if e in ('happy', 'calm', 'hop', 'play', 'stretch', 'wave'):
            return 'smile'
        if e in ('sad', 'annoyed', 'hide'):
            return 'frown'
        if e in ('flinch', 'notice', 'peek', 'peekout', 'eat') or self.listening:
            return 'open'
        if e in ('groggy', 'ugh'):
            return 'wavy'
        if self.mood() == 'fond':
            return 'smile'
        return 'flat'

    def size(self):
        # growth sets size: small at hatching, full size when grown
        return SIZE_MIN + (1 - SIZE_MIN) * self.shown_growth / GROW_MAX

    def base_y(self):
        # where Mote's bottom sits: on the floor, or down in its shell
        if self.stage == 'shell':
            y = FLOOR_Y - SHELL_SINK
            if self.expr == 'duck':
                y += int(DUCK * min(1.0, (now() - self.expr_since) / 0.15))
            return y
        return FLOOR_Y


def light_schedule():
    # (start time, text on screen, event name for the summary)
    steps = [(0, 'Get ready: hold the N810 normally, cover nothing', None)]
    t = 6
    for i in range(1, 6):
        steps.append((t, 'Round %d of 5: COVER the light sensor in 3...' % i, None))
        steps.append((t + 3, 'COVER the light sensor now (keep it covered)', 'cover'))
        steps.append((t + 9, 'Get ready to UNCOVER in 3...', None))
        steps.append((t + 12, 'UNCOVER now', 'uncover'))
        t += 18
    steps.append((t, 'Done', 'done'))
    return steps


TOUCH_TRIES = [
    ('POKE the middle of Mote once: quick, firm tap', 4, 'poke 1 (expect: poke)'),
    ('POKE the middle of Mote once again', 4, 'poke 2 (expect: poke)'),
    ('PET Mote: stroke it side to side', 6, 'pet (expect: pet, trust +2 or +3)'),
    ('HOLD: press the middle of Mote, keep still', 4, 'hold (expect: hold, trust +1)'),
    ('POKE Mote 4 times, fast', 5, 'pokes (expect: pokes, annoyed, trust -1)'),
]
HOLD_TRIES = [
    ('HOLD: press the middle of Mote, keep still', 5, 'hold 1 (expect: hold)'),
    ('PET Mote a little, then HOLD it still', 7, 'pet then hold (expect: pet, hold)'),
]
ANNOY_TRIES = [
    ('POKE Mote 4 times, fast, then watch it', 5, 'pokes 1 (expect: annoyed)'),
    ('POKE Mote 4 times, fast, once more', 5, 'pokes 2 (expect: annoyed)'),
]

def touch_schedule(tries):
    steps = [(0, 'Get ready: hold the N810 screen up, light uncovered', None)]
    t = 5
    for text, secs, label in tries:
        steps.append((t, text + ' in 3...', None))
        steps.append((t + 3, text + ' NOW', 'try ' + label))
        steps.append((t + 3 + secs, 'Lift your finger and wait', None))
        t += 3 + secs + 3
    steps.append((t, 'Done', 'done'))
    return steps


def door_schedule():
    steps = [(0, 'Get ready: keyboard IN, light sensor uncovered', None)]
    t = 6
    for i in range(1, 4):
        steps.append((t, 'Round %d of 4: SLIDE the keyboard OUT in 3...' % i, None))
        steps.append((t + 3, 'SLIDE the keyboard OUT now, then watch Mote',
                      'try out %d (expect: door open, trust +2, saw outside)' % i))
        steps.append((t + 10, 'Get ready to slide it back IN in 3...', None))
        steps.append((t + 13, 'SLIDE the keyboard back IN now',
                      'try in %d (expect: door closed)' % i))
        t += 19
    # last round: fall asleep and wake up in the outside room
    steps.append((t, 'Round 4 of 4: SLIDE the keyboard OUT in 3...', None))
    steps.append((t + 3, 'SLIDE the keyboard OUT now', 'try out 4 (expect: door open)'))
    steps.append((t + 7, 'Keep it out. COVER the light sensor in 3...', None))
    steps.append((t + 10, 'COVER the light sensor now (keep it covered)',
                  'try cover (expect: drowsy, asleep, the room dims)'))
    steps.append((t + 15, 'Get ready to UNCOVER in 3...', None))
    steps.append((t + 18, 'UNCOVER now', 'try uncover (expect: waking, awake)'))
    steps.append((t + 22, 'Get ready to slide it back IN in 3...', None))
    steps.append((t + 25, 'SLIDE the keyboard back IN now', 'try in 4 (expect: door closed)'))
    steps.append((t + 31, 'Done', 'done'))
    return steps


def clap_schedule():
    steps = [(0, 'Get ready: stay quiet, light sensor uncovered', None)]
    t = 6
    for i in range(1, 4):
        steps.append((t, 'Round %d of 3: CLAP once, close to the N810, in 3...' % i, None))
        steps.append((t + 3, 'CLAP once now, then watch Mote',
                      'try clap %d (expect: startle, trust -2, peek out)' % i))
        t += 11
    steps.append((t, 'Next: TALK out loud for 3 s, in 3...', None))
    steps.append((t + 3, 'TALK out loud now (Mote should NOT startle)',
                  'try talk (expect: no startle)'))
    t += 10
    steps.append((t, 'Next: CLAP, then HOLD the middle of Mote still, in 3...', None))
    steps.append((t + 3, 'CLAP now, then HOLD Mote still right away',
                  'try clap and hold (expect: startle, hold ends the hide)'))
    t += 10
    steps.append((t, 'Lift your finger. Next: POKE Mote twice, slowly, in 3...', None))
    steps.append((t + 3, 'POKE Mote twice, slowly (it chirps, no startle)',
                  'try pokes (expect: 2 pokes, no startle)'))
    t += 10
    steps.append((t, 'Next: COVER the light sensor, in 3...', None))
    steps.append((t + 3, 'COVER the light sensor now (keep it covered)',
                  'try cover (expect: drowsy, asleep)'))
    steps.append((t + 9, 'Keep it covered and SLAP the table once with your other hand',
                  'try clap asleep (expect: stir, stays asleep)'))
    steps.append((t + 14, 'UNCOVER now', 'try uncover (expect: waking)'))
    steps.append((t + 19, 'Done', 'done'))
    return steps


def hide_schedule():
    # a clap, then a hold while Mote hides, twice
    steps = [(0, 'Get ready: stay quiet, light sensor uncovered', None)]
    t = 6
    for i in range(1, 3):
        steps.append((t, 'Round %d of 2: CLAP once, in 3...' % i, None))
        steps.append((t + 3, 'CLAP once now', 'try clap %d (expect: startle)' % i))
        steps.append((t + 4.5, 'Now HOLD the middle of Mote, keep still',
                      'try hold %d (expect: hold ends the hide, trust +1)' % i))
        steps.append((t + 9, 'Lift your finger and wait', None))
        t += 13
    steps.append((t, 'Done', 'done'))
    return steps


def show_schedule():
    # no clapping needed: Mote is startled on cue (event names start 'fake')
    steps = [(0, 'Watch Mote: it gets a fright in 3 s (no need to clap)', None)]
    t = 3
    for i, mood in ((1, 'timid'), (2, 'timid'), (3, 'fond')):
        steps.append((t, 'Startle %d of 3 (%s): hides for %s s, then peeks out' % (
            i, mood, mood == 'fond' and HIDE_FOND or HIDE_TIME), 'fake clap ' + mood))
        steps.append((t + 6, 'Next one in 2 s...', None))
        t += 8
    steps.append((t, 'Done', 'done'))
    return steps


def mind_schedule():
    # the demo script, minus voice
    steps = [(0, 'Get ready: first you will COVER the light sensor', None),
             (6, 'COVER the light sensor now, keep it covered', None)]
    t = 6
    steps.append((t + 8, 'UNCOVER now', 'try wake (expect: wake line)'))
    steps.append((t + 15, 'Next: PET Mote, in 3...', None))
    steps.append((t + 18, 'PET Mote now: stroke it side to side',
                  'try pet (expect: mood line, timid -> curious)'))
    steps.append((t + 28, 'Next: CLAP once, in 3...', None))
    steps.append((t + 31, 'CLAP once now', 'try clap (expect: hide, then a peek-out line)'))
    steps.append((t + 42, 'Next: SLIDE the keyboard OUT, in 3...', None))
    steps.append((t + 45, 'SLIDE the keyboard OUT now', 'try door (expect: door line)'))
    steps.append((t + 56, 'Next: slide it IN, then COVER the sensor, in 3...', None))
    steps.append((t + 59, 'Slide the keyboard IN, then COVER the sensor',
                  'try goodnight (expect: goodnight line, sleeps)'))
    steps.append((t + 75, 'Done', 'done'))
    return steps


def voice_schedule():
    # talk to Mote 3 times, then stay quiet, then one clap
    steps = [(0, 'Get ready: stay QUIET, light sensor uncovered', None)]
    t = 6
    for i in range(1, 4):
        steps.append((t, 'Round %d of 3: SAY something gentle to Mote, in 3...' % i, None))
        steps.append((t + 3, "TALK to Mote now, e.g. \"Hi Mote, it's okay\", then stop",
                      'try talk %d (expect: ripples, thinking, a reply, trust +1)' % i))
        t += 17
    steps.append((t, 'Next: stay QUIET for 6 s, in 3...', None))
    steps.append((t + 3, 'Stay QUIET now (Mote should not listen)',
                  'try quiet (expect: no listening)'))
    t += 9
    steps.append((t, 'Next: CLAP once, in 3...', None))
    steps.append((t + 3, 'CLAP once now', 'try clap (expect: startle, no listening)'))
    steps.append((t + 10, 'Done', 'done'))
    return steps


SNAP_AREA = Rect(200, 100, 400, 340)   # look mode: the part of the screen to save
LOOKS = ['shy', 'playful', 'chatty', 'quiet', 'happy', 'calm', 'flinch', 'eat',
         'ugh', 'sad', 'groggy', 'annoyed', 'asleep', 'blink']

def look_schedule():
    # each look in turn, with a screenshot (/tmp/mote-look-NN.bmp) after 1.2 s
    steps = []
    t = 1
    for i, name in enumerate(LOOKS):
        steps.append((t, '', 'look ' + name))
        steps.append((t + 1.2, '', 'snap %02d-%s' % (i, name)))
        t += 2
    steps.append((t, '', 'done'))
    return steps


def room_schedule():
    # the room with fake taps: bowl, ball, too much, and each need picture
    # (screenshots of the whole screen in /home/user/mote/snaps)
    return [(2, '', 'needs 6 6 6 6'), (2.5, '', 'snapfull 00-room'),
            (3, '', 'tapat %d %d' % (BOWL_X, FLOOR_Y - 20)),
            (3.4, '', 'snapfull 01-berry'), (4.1, '', 'snapfull 02-eat'),
            (6, '', 'tapat %d %d' % (BALL_X, FLOOR_Y - 20)),
            (6.4, '', 'snapfull 03-ball'), (6.9, '', 'snapfull 04-bat'),
            (7.6, '', 'snapfull 05-back'),
            (9, '', 'needs 9 6 6 6'), (9.2, '', 'tapat %d %d' % (BOWL_X, FLOOR_Y - 20)),
            (10.4, '', 'snapfull 06-toomuch'),
            (13, '', 'needs 2 6 6 6'), (13.5, '', 'snapfull 07-hungry'),
            (19, '', 'needs 6 2 6 6'), (19.5, '', 'snapfull 08-wiggly'),
            (25, '', 'needs 6 6 2 6'), (25.5, '', 'snapfull 09-sleepy'),
            (31, '', 'needs 6 6 6 1'), (31.5, '', 'snapfull 10-lonely'),
            (36, '', 'done')]


def nap_schedule():
    # the nap with pretend light readings ('lux N'): lamp off, a full nap with
    # the moon and the sunrise, oversleeping, then 3 early wakes (angry)
    lamp = 'tapat %d %d' % (LAMP_X, LAMP_TOP + 60)
    steps = [(0, '', 'lux 60'), (1.5, '', 'snapfull 00-day'),
            (2, '', lamp), (2.6, '', 'snapfull 01-lampoff'),
            (3, '', 'lux 0'), (7, '', 'snapfull 02-moon'), (11, '', 'snapfull 03-moon'),
            (14.3, '', 'snapfull 04-sunrise'), (16.2, '', 'snapfull 05-morning'),
            (20.5, '', 'snapfull 06-overslept'), (21, '', 'lux 60'),
            (23, '', lamp), (23.5, '', 'lux 0'), (27, '', 'lux 60'), (28.6, '', 'snapfull 07-groggy'),
            (30, '', 'lux 0'), (33, '', 'lux 60'),
            (36, '', 'lux 0'), (39, '', 'lux 60'), (40.6, '', 'snapfull 08-angry'),
            (42, '', 'lux 0'), (44, '', 'snapfull 09-blocked'), (45, '', 'lux 60'),
            (47, '', 'done')]
    return steps


def egg_schedule(quiet, hello=None):
    # the egg: 3 taps hatch it (or, quiet, 8 s of silence), then two needs
    # met in the shell -> it climbs out. Screenshots in /home/user/mote/snaps
    egg = 'tapat %d %d' % (W / 2, FLOOR_Y - EGG_H / 2)
    bowl = 'tapat %d %d' % (BOWL_X, FLOOR_Y - 20)
    ball = 'tapat %d %d' % (BALL_X, FLOOR_Y - 20)
    steps = [(0, '', 'lux 60'), (1, '', 'snapfull 00-egg')]
    if hello:
        steps += [(2, '', 'hellofile ' + hello)]
    elif not quiet:
        steps += [(2, '', egg), (2.3, '', 'snapfull 01-crack'), (3, '', egg),
                  (3.3, '', 'snapfull 02-cracks'), (4, '', egg)]
    h = quiet and 9 or 4.2
    if hello:
        h = 2.2
    steps += [(h + 0.3, '', 'snapfull 03-hatch'), (h + 2.5, '', 'snapfull 04-shell'),
              (h + 4, '', 'needs 2 2 6 6'), (h + 5, '', 'tapat %d %d' % (W / 2 - 5, FLOOR_Y - 40)),
              (h + 5.2, '', 'snapfull 05-duck'), (h + 8, '', bowl), (h + 9, '', 'snapfull 06-eat'),
              (h + 12, '', ball), (h + 14.5, '', 'snapfull 07-out'), (h + 16, '', 'snapfull 08-out'),
              (h + 20, '', 'done')]
    return steps


def leave_schedule():
    # grown: a need went empty once, so the 1st time it says not yet; the
    # 2nd time it goes out, waves, says goodbye and leaves -> the ending
    return [(0, '', 'lux 60'), (0.5, '', 'growth 6'), (0.6, '', 'everempty'),
            (1, '', 'ready'), (3, '', 'snapfull 00-ready'),
            (5, '', 'slide open'), (6.4, '', 'snapfull 01-notyet'),
            (9, '', 'slide closed'), (10, '', 'ready'), (12, '', 'snapfull 02-ready2'),
            (13, '', 'slide open'), (13.3, '', 'snapfull 03-door'),
            (15, '', 'snapfull 04-outside'), (17.5, '', 'snapfull 05-wave'),
            (21, '', 'snapfull 06-goodbye'), (27, '', 'snapfull 07-later'),
            (29.5, '', 'snapfull 08-leave'), (31, '', 'snapfull 09-leave'), (60, '', 'done')]


def show_look(mote, name):
    # look mode: set one personality, expression or state
    if mote.state != 'awake':
        mote.state = 'awake'
    if name in PERSONALITIES:
        mote.set_personality(name, 'look mode')
        mote.set_expr(None)
    elif name == 'asleep':
        mote.state, mote.since = 'asleep', now() - 2
    elif name == 'blink':
        mote.blink_until = now() + 5
    else:
        mote.set_expr(name, 0)
    mote.trust = 5


def mic_schedule():
    # how loud is quiet, talking and a clap here? (names: 'level <what> <secs>')
    return [(0, 'Get ready: stay QUIET', None),
            (3, 'Stay QUIET (4 s)', 'level quiet 4'),
            (7, 'Next: TALK normally, about 30 cm away, in 3...', None),
            (10, 'TALK normally now, keep talking (6 s)', 'level talk-normal 6'),
            (16, 'Next: TALK CLOSE, about 10 cm from the N810, in 3...', None),
            (19, 'TALK CLOSE now, keep talking (6 s)', 'level talk-close 6'),
            (25, 'Stop talking. Next: CLAP once, in 3...', None),
            (28, 'CLAP once now', 'level clap 3'),
            (31, 'Done', 'done')]


def mic_summary():
    log('--- mic summary (loudness per 100 ms slice) ---')
    for t0, name in NOTES:
        if not name.startswith('level '):
            continue
        what, secs = name.split()[1:]
        got = [l for t, l in MIC.levels if t0 <= t < t0 + float(secs)]
        got.sort()
        if not got:
            log('%-12s no slices' % what)
            continue
        log('%-12s quietest %4d   typical %4d   loud (top 10%%) %4d   loudest %4d   (%d slices)' % (
            what, got[0], got[len(got) / 2], got[len(got) * 9 / 10], got[-1], len(got)))
    log('voice needs: above %d x baseline and above %d, for %d of 10 slices; baseline now %s' % (
        VOICE_TIMES, VOICE_FLOOR, VOICE_ON, MIC.baseline()))


def tries_summary(mote, what):
    log('--- %s summary (seconds after each prompt) ---' % what)
    marks = [i for i in range(len(NOTES))
             if NOTES[i][1].startswith('try ') or NOTES[i][1] == 'done']
    for a, b in zip(marks, marks[1:]):
        t0 = NOTES[a][0]
        got = ['%s +%.1f' % (n, t - t0) for t, n in NOTES[a + 1:b]]
        log('%s\n         %s' % (NOTES[a][1][4:], ', '.join(got) or 'nothing'))
    log('trust now %d (%s); memories: %s' % (mote.trust, mote.mood(),
        '; '.join([m for _, m in mote.memories]) or 'none'))
    if MIC:
        log('mic: %d slices, %d ignored after chirps, baseline now %s' % (
            MIC.count, MIC.muted, MIC.baseline()))


def light_summary():
    log('--- summary (seconds after each prompt) ---')
    rounds = 0
    for i in range(len(NOTES)):
        t, name = NOTES[i]
        if name not in ('cover', 'uncover'):
            continue
        if name == 'cover':
            rounds += 1
        found = {}
        for t2, n2 in NOTES[i + 1:]:
            if n2 in ('cover', 'uncover', 'done'):
                break
            if n2 not in found:
                found[n2] = t2 - t
        if name == 'cover':
            log('round %d cover:   drowsy %s   asleep %s' % (rounds,
                fmt(found.get('drowsy')), fmt(found.get('asleep'))))
        else:
            log('round %d uncover: eyes open %s   fully awake %s' % (rounds,
                fmt(found.get('waking')), fmt(found.get('awake'))))


def touch_summary(touch, mote):
    log('--- touch summary ---')
    marks = [i for i in range(len(NOTES))
             if NOTES[i][1].startswith('try ') or NOTES[i][1] == 'done']
    for a, b in zip(marks, marks[1:]):
        felt, trust = [], ''
        for t, n in NOTES[a + 1:b]:
            if n.startswith('touch '):
                felt.append(n[6:])
            elif n.startswith('trust '):
                trust = n
        log('%-42s felt: %s  %s' % (NOTES[a][1][4:], ', '.join(felt) or 'nothing', trust))
    log('finger down %d times, %d dropouts joined; trust now %d (%s)' % (
        touch.downs, touch.dropouts, mote.trust, mote.mood()))

def fmt(x):
    if x is None:
        return 'never'
    return '%.1f s' % x


def read_count():
    try:
        return int(read_file(COUNT_PATH) or 0)
    except ValueError:
        return 0


def bump_count():
    # one more Mote has gone out into the world
    n = read_count() + 1
    try:
        f = open(COUNT_PATH, 'w')
        f.write('%d\n' % n)
        f.close()
    except IOError, e:
        log('count not saved: %s' % e)
    log('count: %d Motes sent out' % n)
    return n


def draw_egg(surf, cx, bottom, h, angle=0.0, cracks=0, k=0.0):
    # a soft cream egg in the same flat style; it rocks on its bottom point
    # (angle in radians). cracks = how many zigzag cracks show. Returns its area.
    w = h * 0.76
    ca, sa = math.cos(angle), math.sin(angle)
    def at(x, y):                          # y up from the bottom; rotate
        return (cx + x * ca + y * sa, bottom - (y * ca - x * sa))
    pts = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        x = math.sin(a) * w / 2 * (0.9 + 0.1 * math.cos(a))   # narrower top
        y = h / 2 - math.cos(a) * h / 2
        pts.append(at(x, y))
    pygame.draw.ellipse(surf, mix(FLOOR_SHADOW, DUSK, k), Rect(cx - w * 0.4, bottom - 6, w * 0.8, 12))
    color = mix(EGG_COLOR, DUSK, k)
    pygame.draw.polygon(surf, color, pts)
    wash = []
    for i in range(16):
        a = 2 * math.pi * i / 16
        wash.append(at(-w * 0.1 + math.sin(a) * w * 0.26, h * 0.62 - math.cos(a) * h * 0.24))
    pygame.draw.polygon(surf, mix(color, (255, 255, 255), 0.4), wash)
    for x, y, r in ((0.18, 0.3, 3), (-0.2, 0.5, 2), (0.1, 0.72, 2), (0.25, 0.55, 2)):
        pygame.draw.circle(surf, mix(color, INK, 0.12), [int(v) for v in at(x * w, y * h)], r)
    ink = mix(INK, DUSK, k * 0.3)
    for c in range(min(cracks, 3)):        # cracks across the middle
        y0 = h * (0.5 + 0.1 * (c - 1))
        x0 = -w * 0.36 + c * w * 0.12
        zz = [at(x0 + j * w * 0.1, y0 + (j % 2 and 6 or -6)) for j in range(5)]
        pygame.draw.lines(surf, ink, 0, zz, 2)
    return Rect(cx - w / 2 - 14, bottom - h - 14, w + 28, h + 28)


def draw_shell(surf, cx, bottom, h, k=0.0):
    # the bottom half of the egg after hatching, with a zigzag rim. Drawn in
    # front of Mote, so only its top (and eyes) shows. Returns its area.
    w = h * 0.76
    rim = h * 0.42
    ar = math.acos(1 - 2 * rim / h)        # the egg outline meets the rim here
    xr = math.sin(ar) * w / 2 * (0.9 + 0.1 * math.cos(ar))
    pts = []
    n = 8
    for j in range(n + 1):                 # the rim, left to right
        pts.append((cx - xr + j * 2 * xr / n, bottom - rim + (j % 2 and 7 or -7)))
    for i in range(1, 16):                 # round the bottom, right to left
        a = ar - 2 * ar * i / 16
        x = math.sin(a) * w / 2 * (0.9 + 0.1 * math.cos(a))
        pts.append((cx + x, bottom - (h / 2 - math.cos(a) * h / 2)))
    color = mix(SHELL_COLOR, DUSK, k)
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.lines(surf, mix(color, INK, 0.12), 0, pts[:n + 1], 2)   # the broken edge
    pygame.draw.circle(surf, mix(color, INK, 0.12), (int(cx + w * 0.2), int(bottom - rim * 0.45)), 3)
    pygame.draw.circle(surf, mix(color, INK, 0.12), (int(cx - w * 0.22), int(bottom - rim * 0.3)), 2)
    return Rect(cx - w / 2 - 4, bottom - rim - 10, w + 8, rim + 14)


def text_screen(screen, clock, lines, timeout=None, egg=False, values=None, fade_from=None):
    # the title and ending screens: centred lines on the paper, a pulsing
    # prompt, tap to go on. Returns 'tap', 'timeout' or 'quit', and the
    # screen's still image (for the fade into the room)
    still = pygame.Surface((W, H)).convert()
    paint_paper(still, 0)
    prompt = None
    for text, size, y, style in lines:
        if values:
            text = text % values
        try:
            font = pygame.font.Font(None, size)
        except Exception:
            continue
        font.set_bold('b' in style)
        font.set_italic('i' in style)
        if 'p' in style:
            prompt = (font, text, y)
            continue
        img = font.render(text, 1, TEXT)
        still.blit(img, (W / 2 - img.get_width() / 2, y - img.get_height() / 2))
    if fade_from:                          # fades in over the last picture
        f0 = now()
        while now() - f0 < FADE_TIME:
            still.set_alpha(int(255 * (now() - f0) / FADE_TIME))
            screen.blit(fade_from, (0, 0))
            screen.blit(still, (0, 0))
            pygame.display.flip()
            clock.tick(FPS_AWAKE)
        still.set_alpha(None)
        pygame.event.get()                 # taps during the fade don't count
    screen.blit(still, (0, 0))
    screen.blit(EXIT_SIGN, QUIT_BOX)
    pygame.display.flip()
    shades = []                            # the prompt, faded 8 ways
    if prompt:
        font, text, y = prompt
        for i in range(8):
            img = font.render(text, 1, mix(TEXT, PAPER, i / 10.0))
            shades.append((img, Rect(W / 2 - img.get_width() / 2,
                                     y - img.get_height() / 2, img.get_width(), img.get_height())))
    t0 = now()
    egg_area = None
    while True:
        t = now()
        for ev in pygame.event.get():
            if ev.type == QUIT:
                return 'quit', still
            if ev.type == MOUSEBUTTONDOWN:
                if QUIT_BOX.collidepoint(ev.pos):
                    return 'quit', still
                if t - t0 >= SCREEN_GUARD:
                    log('screen tapped')
                    return 'tap', still
        if MIC:
            MIC.take()                     # the mic learns the room's level
        if timeout and t - t0 >= timeout:
            log('screen timed out')
            return 'timeout', still
        dirty = []
        if shades:
            i = int((0.5 + 0.5 * math.sin((t - t0) * math.pi)) * 7.99)
            img, r = shades[i]
            screen.blit(still, r, r)
            screen.blit(img, r)
            dirty.append(r)
        if egg:                            # a small egg rocks now and then
            if egg_area:
                screen.blit(still, egg_area, egg_area)
                dirty.append(egg_area)
            k = (t - t0) % 3.0
            a = k < 1.2 and 0.16 * math.sin(k / 1.2 * math.pi * 3) * (1 - k / 1.2) or 0.0
            egg_area = draw_egg(screen, W / 2, 128, 70, a)
            dirty.append(egg_area)
        pygame.display.update(dirty)
        clock.tick(FPS_AWAKE)


def set_fast():
    # rehearsal mode (ground rule 6)
    global NEED_SPEED, NAP_FIRST, NAP_LATER, NAPS_TO_GROW
    NEED_SPEED = 4.0
    NAP_FIRST = NAP_LATER = 2.0
    NAPS_TO_GROW = 1
    log('fast mode: needs x4, naps 2 s, grown after 1 sleep')


def main():
    global FONT, MIC, MIND, SAY_FONT, EXIT_SIGN
    args = sys.argv[1:]
    mode = None
    limit = None
    for a in args:
        if a.isdigit():
            limit = int(a)
        elif a in ('test', 'touch', 'annoy', 'hold', 'door', 'clap', 'hide', 'show', 'mind',
                   'voice', 'mic', 'look', 'room', 'screens', 'nap', 'egg', 'leave'):
            mode = a
    raw = 'raw' in args            # log every touch event pygame delivers
    if 'fast' in args:
        set_fast()

    # the mic takes about half a second to start, so it starts first. With
    # claps and listening off it isn't needed (it costs ~17% of the processor)
    MIC = Mic(mode in ('clap', 'hide', 'voice'))
    if mode == 'mic':
        MIC.levels = []
    # The egg listens for a hello: the mic runs from the title until it hatches
    mic_always = CLAP_ON or VOICE_AFTER_HATCH or mode in ('clap', 'hide', 'voice', 'mic')
    if mic_always:
        MIC.start()
    elif mode in (None, 'screens', 'egg'):
        mic_on()
    else:
        log('mic off (no claps or listening)')
    # so does the mind's SSH connection (about 3 s)
    MIND = Mind('nomind' not in args)
    if MIND.enabled:
        MIND.connect()
    pygame.mixer.pre_init(SOUND_RATE, -16, 1, 512)
    pygame.init()
    screen = pygame.display.set_mode((W, H), FULLSCREEN)
    pygame.mouse.set_visible(0)
    try:
        FONT = pygame.font.Font(None, 48)
        SMALL = pygame.font.Font(None, 28)
        SAY_FONT = pygame.font.Font(None, 36)
    except Exception, e:
        log('no font: %s' % e)
        FONT = SMALL = SAY_FONT = None
    clock = pygame.time.Clock()
    exit_sign = EXIT_SIGN = make_exit_sign()
    load_chirps()
    t0 = now()
    blob(0, 0, 1, 1, 0, BLOB_SEED)                       # the wobble tables
    blob(0, 0, 1, 1, 0, BLOB_SEED + 2, 16)
    log('wobble shapes ready in %.1f s' % (now() - t0))
    # the outside room is drawn once per darkness level, then only copied
    # so is the inside room (paper and furniture): still things, drawn once
    # (the inside with the lamp off is never fully bright: levels 1 and up)
    rooms, insides = [], {}
    for i in range(ROOM_LEVELS):
        room = pygame.Surface((W, H)).convert()
        draw_room(room, i / float(ROOM_LEVELS - 1))
        rooms.append(room)
        for lamp in (True, False):
            if lamp or i > 0:
                inside = pygame.Surface((W, H)).convert()
                draw_inside(inside, i / float(ROOM_LEVELS - 1), lamp)
                insides[i, lamp] = inside
    hint = make_hint()
    hint_area = None
    mote = Mote(mode == 'egg')
    if mode == 'egg':
        MIC.levels = []
    touch = Touch()
    log('started, lux=%s, mode %s' % (read_lux(), mode or 'free run'))
    mote.feel_slide(read_slide(), True)

    steps = []
    if mode == 'test':
        steps = light_schedule()
    elif mode == 'touch':
        steps = touch_schedule(TOUCH_TRIES)
    elif mode == 'hold':
        steps = touch_schedule(HOLD_TRIES)
    elif mode == 'annoy':
        steps = touch_schedule(ANNOY_TRIES)
    elif mode == 'door':
        steps = door_schedule()
    elif mode == 'clap':
        steps = clap_schedule()
    elif mode == 'hide':
        steps = hide_schedule()
    elif mode == 'show':
        steps = show_schedule()
    elif mode == 'mind':
        steps = mind_schedule()
    elif mode == 'voice':
        steps = voice_schedule()
    elif mode == 'mic':
        steps = mic_schedule()
    elif mode == 'look':
        steps = look_schedule()
    elif mode == 'room':
        steps = room_schedule()
    elif mode == 'nap':
        steps = nap_schedule()
    elif mode == 'egg':
        hello = [a for a in args if a.endswith('.wav')]
        steps = egg_schedule('quiet' in args, hello and hello[0] or None)
    elif mode == 'leave':
        steps = leave_schedule()
    # test steps (and the time limit) count from now: the start can take 5-9 s
    t_run = now()
    steps = [(st + t_run, a, b) for st, a, b in steps]
    if limit is not None:
        limit += t_run
    if steps and limit is None:
        limit = steps[-1][0] + 1
    prompt = ''
    fake_lux = [None]                      # nap test: pretend light readings
    fake_slide = [None]                    # leave test: pretend keyboard
    next_lux = next_slide = 0
    last_lux = last_scene = last_prompt = last_debug = last_area = None
    # two bubbles: what Mote says, and what it thinks (dots or a need picture)
    bubbles, wheres, shown = [None, None], [None, None], [None, None]
    last_sprites = []
    bowl, ball = Bowl(), Ball()
    props = [bowl, ball]
    frames, fps_t0, cpu0 = 0, now(), time.clock()
    # free run (the showcase): title -> room -> ending -> title. Test modes
    # go straight to the room.
    app = mode in (None, 'screens') and 'title' or 'room'
    fade, fade_t = None, 0.0               # the title, fading into the room
    last_picture = None                    # the room as Mote left (the ending fades in)
    arrow, arrow_area = make_arrow(), None
    last_active = now()                    # someone touched it or covered it
    running = True
    while running:
        t = now()
        if app != 'room':
            test = mode in ('screens', 'leave') and 2.5 or None   # tests: no taps needed
            if app == 'title':
                if not mic_always:
                    mic_on()               # learns the room's level for the hello
                got, still = text_screen(screen, clock, TITLE_LINES, test, egg=True)
            else:
                got, still = text_screen(screen, clock, ENDING_LINES, test or ENDING_TIMEOUT,
                                         values={'count': read_count()}, fade_from=last_picture)
            if test:
                pygame.image.save(screen, '/home/user/mote/snaps/%s.bmp' % app)
                if app == 'ending':
                    break
            if got == 'quit':
                break
            if app == 'ending':
                app = 'title'
                continue
            # a new Mote for the next visitor
            log('--- a new Mote ---')
            note('new mote')
            mote, touch = Mote(True), Touch()
            mic_on()                       # (already on, unless it failed)
            MIC.levels = []
            bowl, ball = Bowl(), Ball()
            props = [bowl, ball]
            mote.feel_slide(read_slide(), True)
            MIND.said = MIND.asked = None
            bubbles, wheres, shown = [None, None], [None, None], [None, None]
            last_scene = last_area = None
            last_sprites = []
            fade, fade_t = still, now()
            last_active = now()
            if mode == 'screens':          # mid-fade, then the ending
                steps = [(now() + 0.4, '', 'snapfull fade'), (now() + 3, '', 'gone')]
            app = 'room'
            continue
        if mode is None and mote.state == 'awake' and t - last_active >= IDLE_RESET:
            log('nobody for %d s: back to the title' % IDLE_RESET)
            note('idle reset')
            app = 'title'
            continue
        if mote.state != 'awake' or mote.door:
            last_active = t                # covering the sensor, the keyboard out
        if mote.gone:
            app = 'ending'                 # it went out into the world
            if mode is None:
                bump_count()               # (tests don't count)
            last_picture = pygame.Surface((W, H)).convert()
            last_picture.blit(screen, (0, 0))
            continue
        felt = []
        for ev in pygame.event.get():
            if raw and ev.type in (MOUSEBUTTONDOWN, MOUSEBUTTONUP, MOUSEMOTION):
                log('raw %s %s on Mote: %s' % (pygame.event.event_name(ev.type),
                    ev.pos, mote.hit(ev.pos)))
            if ev.type == QUIT:
                running = False
            elif ev.type == KEYDOWN and mode == 'door':
                # the keyboard is out and held: keys must not end the test
                log('key %s pressed (ignored)' % pygame.key.name(ev.key))
            elif ev.type == KEYDOWN and mode is None:
                # the showcase: visitors slide the keyboard out; keys do nothing
                log('key %s pressed (ignored)' % pygame.key.name(ev.key))
            elif ev.type == KEYDOWN and ev.key in (K_ESCAPE, K_q):
                running = False
            elif ev.type == MOUSEBUTTONDOWN:
                last_active = t
                if QUIT_BOX.collidepoint(ev.pos):
                    running = False
                elif mote.door_k() == 0 and LAMP_HIT.collidepoint(ev.pos):
                    mote.tap_lamp()
                elif mote.door_k() == 0 and not (mote.body and mote.body.collidepoint(ev.pos)) \
                        and (bowl.hit(ev.pos) or ball.hit(ev.pos)):
                    # a thing in the room: the bowl feeds, the ball plays
                    ok = mote.can_eat()
                    if bowl.hit(ev.pos):
                        bowl.tap(t, mote, ok)
                    elif not ball.busy(t):
                        if ok:
                            mote.chase(BALL_X)
                        ball.tap(t, mote, ok)
                else:
                    felt += touch.down(t, ev.pos, mote.hit(ev.pos))
            elif ev.type == MOUSEMOTION:
                felt += touch.move(t, ev.pos)
            elif ev.type == MOUSEBUTTONUP:
                felt += touch.up(t, ev.pos)
        felt += touch.tick(t)
        for name, pos in felt:
            mote.feel_touch(name, pos)
        if limit is not None and t >= limit:
            running = False

        while steps and t >= steps[0][0]:
            st, prompt, name = steps.pop(0)
            log('>>> ' + prompt)
            if name:
                note(name)
            if name and name.startswith('look '):
                show_look(mote, name[5:])
            if name and name.startswith('needs '):
                for n, v in zip(mote.needs, name.split()[1:]):
                    n.value, n.acc = int(v), 0.0
                log('needs set: %s' % mote.needs_text())
            if name == 'gone':
                mote.gone = True
            if name and name.startswith('tapat '):
                pos = tuple([int(v) for v in name.split()[1:]])
                pygame.event.post(pygame.event.Event(MOUSEBUTTONDOWN, pos=pos, button=1))
                pygame.event.post(pygame.event.Event(MOUSEBUTTONUP, pos=pos, button=1))
            if name and name.startswith('snapfull '):
                pygame.image.save(screen, '/home/user/mote/snaps/%s.bmp' % name[9:])
                log('screenshot %s' % name[9:])
            if name and name.startswith('snap '):
                pygame.image.save(screen.subsurface(SNAP_AREA), '/home/user/mote/snaps/%s.bmp' % name[5:])
                log('screenshot %s' % name[5:])
            if name and name.startswith('hellofile ') and mote.stage == 'egg':
                # egg test: a recorded hello, as if spoken (8 kHz 16-bit wav)
                w = wave.open(name[10:], 'rb')
                pcm = w.readframes(w.getnframes())
                w.close()
                mote.egg_listen()
                mote.hearing_t -= 1.0
                if MIC.levels is not None:
                    MIC.levels += [(now(), 120)] * (len(pcm) / 1600)
                mote.egg_heard(pcm)
            if name and name.startswith('slide '):  # leave test: pretend keyboard
                fake_slide[0] = name[6:]
            if name == 'everempty':
                mote.ever_empty = True
            if name and name.startswith('growth '):
                mote.growth = int(name[7:])
            if name == 'ready':                     # as if grown after its naps
                mote.naps = max(mote.naps, NAPS_TO_GROW)
                mote.ready_at = now()
            if name and name.startswith('lux '):    # nap test: a pretend light reading
                fake_lux[0] = int(name[4:])
                next_lux = t
            if name and name.startswith('fake clap'):
                if name.endswith('fond'):
                    mote.trust = 8                       # fond hides for less
                mote.feel_sound('clap', 0, 0)

        if t >= next_slide:
            next_slide = t + SLIDE_EVERY
            mote.feel_slide(fake_slide[0] or read_slide())
        if t >= next_lux:
            next_lux = t + LUX_EVERY
            lux = read_lux()
            if fake_lux[0] is not None:
                lux = fake_lux[0]
            if mode in ('test', 'door') and lux != last_lux:
                log('lux %s -> %s' % (last_lux, lux))
            last_lux = lux
            mote.feel_light(lux)
        # it listens only while awake, not hiding, and not waiting on the mind
        # (and the egg listens for a hello)
        egg = mote.stage == 'egg'
        MIC.can_listen = (egg and mote.listen_open()) or (VOICE_AFTER_HATCH and not egg
            and mote.state == 'awake' and mote.expr != 'hide' and not MIND.asked)
        for name, level, base, pcm in MIC.take():
            if egg and name in ('chunk', 'listen', 'heard', 'unheard'):
                if name == 'listen':
                    mote.egg_listen()
                elif name == 'chunk' and HELLO_MIND:
                    MIND.stream(pcm)       # the mind gets the hello as it comes
                elif name == 'heard':
                    mote.egg_heard(pcm)
                elif name == 'unheard':
                    MIND.drop()
            elif name == 'chunk':
                MIND.stream(pcm)
            elif name in ('listen', 'heard', 'unheard'):
                if name == 'unheard':
                    MIND.drop()
                mote.feel_voice(name, pcm)
            else:
                mote.feel_sound(name, level, base)
        if not mic_always and mote.stage != 'egg' and MIC.proc:
            mic_off()                      # hatched: no more listening
        if bowl.tick(t) == 'berry':
            mote.feel_prop('berry')
        if ball.tick(t) == 'ball':
            mote.feel_prop('ball')
        mote.update(touch.take_stroked())
        MIND.tick(mote)

        # redraw only what changed: what moved last frame (Mote, the bowl's
        # berry, the ball), bubbles that changed, the prompt and the status
        # line. The whole screen when the scene changes (it dims, the door).
        k = mote.door_k()
        level = int(round(mote.darkness() * (ROOM_LEVELS - 1)))
        pk = level / float(ROOM_LEVELS - 1)              # props match the room
        lamp = mote.lamp or level == 0
        if k >= 1:
            scene = ('room', level)
        elif k > 0:
            scene = ('door', level, k, lamp)
        else:
            scene = ('inside', level, lamp)
        room = rooms[level]
        inside = insides[level, lamp]

        def paint(rect):
            rect = rect.clip(screen.get_rect())
            if k >= 1:
                screen.blit(room, rect, rect)
            else:
                screen.blit(inside, rect, rect)

        debug = '%s  H%d P%d S%d A%d  grow %d  trust %d  %s  day %d' % (
            mote.personality, mote.need['hunger'].value, mote.need['play'].value,
            mote.need['sleep'].value, mote.need['affection'].value,
            mote.growth, mote.trust, mote.felt, mote.day)
        if not mote.lamp:
            debug += '  lamp off'
        if mote.napping:
            debug += '  nap %d%%' % (100 * mote.nap_left())
        if mote.door:
            debug += '   door open'
        if MIC.started is not None:
            debug += '   mic %s' % (MIC.baseline() or '-')
            if mode == 'mic':
                debug += ', now %d' % MIC.last           # live loudness
        debug += '   mind %s' % MIND.status()
        if not SHOW_DEBUG or mote.stage == 'egg' or mote.ending == 'ready':
            debug = ''                     # (the egg's prompt is down there)
        keys = [SAY_FONT and say_key(MIND), SAY_FONT and think_key(MIND, mote)]
        fading = fade is not None
        full = scene != last_scene or fading
        repaint = []
        if full:
            if k >= 1:
                screen.blit(room, (0, 0))
            else:
                screen.blit(inside, (0, 0))
                if k > 0:                                # the door, part open
                    w = int(W * k)
                    r = Rect((W - w) / 2, 0, w, H)
                    screen.blit(room, r, r)
                    pygame.draw.line(screen, FRAME, r.topleft, r.bottomleft, 4)
                    pygame.draw.line(screen, FRAME, r.topright, r.bottomright, 4)
        else:
            repaint = [last_area] + last_sprites
            for i in (0, 1):
                if keys[i] != shown[i] and bubbles[i]:   # the old bubble goes
                    repaint.append(bubbles[i][0])
            for r in repaint:
                paint(r)
        drawn = list(repaint)
        sprites = []
        if k == 0 and mote.state in ('asleep', 'sunrise'):
            # the moon crosses the window during a nap; the sun rises after it
            if not full:
                paint(WINDOW_AREA)
            if mote.state == 'sunrise':
                draw_window(screen, mote.darkness(),
                            sun=min(1.0, (t - mote.since) / SUNRISE_TIME))
            else:
                draw_window(screen, mote.darkness(), moon=mote.nap_left())
            drawn.append(WINDOW_AREA)
        want = None
        if k == 0 and not mote.lamp and mote.state in ('awake', 'drowsy') \
                and not mote.morning and t >= mote.nap_block_until:
            # lamp off, awake: a hand and an arrow point at the light sensor.
            # It bobs in 3 steps, so it is redrawn only a few times a second
            b = int(abs(math.sin(t * math.pi / 0.9)) * 2.99) * 3
            want = Rect(SENSOR_AT[0], SENSOR_AT[1] + b, 170, 84)
        if want != hint_area or full:
            if hint_area and not full:
                paint(hint_area)
                drawn.append(hint_area)
            if want:
                screen.blit(hint, want)
                drawn.append(want)
            hint_area = want
        want = None
        if k == 0 and mote.ending == 'ready':
            # grown: a small arrow at the bottom edge, where the keyboard comes out
            b = int(abs(math.sin(t * math.pi / 0.9)) * 2.99) * 3
            want = Rect(W / 2 - 22, H - 50 + b, 44, 46)
        if want != arrow_area or full:
            if arrow_area and not full:
                paint(arrow_area)
                drawn.append(arrow_area)
            if want:
                screen.blit(arrow, want)
                drawn.append(want)
            arrow_area = want
        if k == 0:                                       # the bowl and the ball
            for prop in props:
                busy = prop.busy(t)
                if full or busy or prop.rect().collidelist(repaint) != -1:
                    r = prop.draw(screen, t, pk)
                    drawn.append(r)
                    if busy:
                        sprites.append(r)
        area = mote.draw(screen)
        drawn.append(area)
        # bubbles are drawn once into an image, then copied again only when
        # something was redrawn under them
        for i in (0, 1):
            if keys[i] != shown[i]:
                if keys[i] is None:
                    bubbles[i], wheres[i] = None, None
                else:
                    if wheres[i] is None or shown[i] is None or keys[i][0] != shown[i][0]:
                        wheres[i] = (int(mote.x), mote.body.top, mote.body.right)
                    bubbles[i] = make_bubble(keys[i], mote, wheres[i])
                shown[i] = keys[i]
                if bubbles[i]:
                    screen.blit(bubbles[i][1], bubbles[i][0])
                    drawn.append(bubbles[i][0])
            elif bubbles[i] and (full or bubbles[i][0].collidelist(drawn) != -1):
                screen.blit(bubbles[i][1], bubbles[i][0])
                drawn.append(bubbles[i][0])
        if full or prompt != last_prompt:
            if not full:
                paint(PROMPT_AREA)
                drawn.append(PROMPT_AREA)
            if prompt and SMALL:
                screen.blit(SMALL.render(prompt, 1, TEXT), (20, 20))
        if full or debug != last_debug:
            if not full:
                paint(DEBUG_AREA)
                drawn.append(DEBUG_AREA)
            if SMALL and debug:
                screen.blit(SMALL.render(debug, 1, DIM_TEXT), (20, H - 32))
        # the exit sign goes on top of everything; any repaint that reached
        # it is already in the update list, so it needs no update of its own
        if fading:                         # the title fades away over the room
            a = (t - fade_t) / FADE_TIME
            if a >= 1:
                fade = None                # this frame was drawn whole, without it
            else:
                fade.set_alpha(int(255 * (1 - a)))
                screen.blit(fade, (0, 0))
        screen.blit(exit_sign, QUIT_BOX)
        if full:
            pygame.display.flip()
        else:
            pygame.display.update(drawn)
        last_scene, last_prompt, last_debug, last_area = scene, prompt, debug, area
        last_sprites = sprites

        if mote.state == 'asleep':
            clock.tick(FPS_ASLEEP)
        else:
            clock.tick(FPS_AWAKE)
        frames += 1
        if t - fps_t0 >= 10:
            cpu = time.clock()
            log('fps %.1f, cpu %d%%' % (frames / (t - fps_t0),
                100 * (cpu - cpu0) / (t - fps_t0)))
            frames, fps_t0, cpu0 = 0, t, cpu

    if mode == 'test':
        light_summary()
    elif mode in ('touch', 'annoy', 'hold'):
        touch_summary(touch, mote)
    elif mode == 'door':
        tries_summary(mote, 'door')
    elif mode in ('clap', 'hide', 'mind', 'voice'):
        tries_summary(mote, mode)
    elif mode == 'mic':
        mic_summary()
    MIC.stop()
    MIND.stop()
    pygame.quit()
    log('stopped')

if __name__ == '__main__':
    try:
        main()
    finally:
        if MIC:
            MIC.stop()             # never leave gst-launch holding the mic
        if MIND:
            MIND.stop()
