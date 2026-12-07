"""Original soundtrack for the summary video, synthesised from scratch.

No samples or existing recordings are used: every sound is generated here with
numpy/scipy, so the track carries no third-party rights. 128 BPM, A minor
(Am - F - C - G), with hits and whooshes placed on the video's scene timings
(the T table in video.js).

Usage: python video/music.py out.wav
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, sosfilt

SR = 48000
DUR = 55.5
BPM = 128
BEAT = 60 / BPM
BAR = 4 * BEAT
N = int(SR * DUR)
rng = np.random.default_rng(824)

# scene starts, copied from video.js
T = dict(hook=0, bill=3.3, fix=7.3, neutral=11.3, best=17.0, worst=22.2, gap=27.4, hist=31.6,
         states=37.0, checks=41.4, limits=46.0, end=50.6)

L = np.zeros(N)
R = np.zeros(N)


def t_axis(n):
    return np.arange(n) / SR


def add(sig, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    L[i:i + len(sig)] += sig * gain * np.sqrt(0.5 * (1 - pan))
    R[i:i + len(sig)] += sig * gain * np.sqrt(0.5 * (1 + pan))


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def saw(f, t, detune=0.0):
    ph = (f * (1 + detune)) * t
    return 2 * (ph - np.floor(ph + 0.5))


# ------------------------------------------------------------------ instruments
def kick(len_s=0.42):
    t = t_axis(int(len_s * SR))
    f = 46 + 110 * np.exp(-t * 32)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 7.5)
    click = hp(rng.standard_normal(len(t)), 3000) * np.exp(-t * 300) * 0.25
    return np.tanh(1.6 * (body + click))


def hat(open_=False):
    n = int((0.22 if open_ else 0.05) * SR)
    t = t_axis(n)
    return hp(rng.standard_normal(n), 7500, 4) * np.exp(-t * (18 if open_ else 90)) * 0.5


def clap():
    n = int(0.25 * SR)
    t = t_axis(n)
    env = np.exp(-t * 22)
    for d in (0.0, 0.011, 0.022):  # three quick bursts, like hands
        i = int(d * SR)
        env[i:] += np.exp(-t[: n - i] * 60) * 0.6
    return bp(rng.standard_normal(n), 900, 4500) * env * 0.5


def pluck(f, len_s=0.28):
    t = t_axis(int(len_s * SR))
    s = saw(f, t) + 0.5 * saw(f, t, 0.006)
    env = np.exp(-t * 14)
    return lp(s * env, 3200) * 0.35


def boom(len_s=2.2):
    t = t_axis(int(len_s * SR))
    f = 38 + 60 * np.exp(-t * 6)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    crash = hp(rng.standard_normal(len(t)), 4000) * np.exp(-t * 3.2) * 0.35
    return np.tanh(1.4 * s) + crash


def riser(len_s):
    n = int(len_s * SR)
    t = t_axis(n)
    u = t / len_s
    x = rng.standard_normal(n)
    # sweep a band-pass upward in short blocks
    out = np.zeros(n)
    blk = 2048
    for i in range(0, n, blk):
        c = 400 + 7000 * (i / n) ** 2
        out[i:i + blk] = bp(x[i:i + blk], c * 0.7, min(c * 1.4, SR / 2 - 100))
    return out * (u ** 2) * 0.45


def whoosh(len_s=0.9):
    n = int(len_s * SR)
    t = t_axis(n)
    u = t / len_s
    x = rng.standard_normal(n)
    out = np.zeros(n)
    blk = 1024
    for i in range(0, n, blk):
        c = 600 + 5000 * np.sin(np.pi * i / n)
        out[i:i + blk] = bp(x[i:i + blk], c * 0.6, min(c * 1.6, SR / 2 - 100))
    return out * np.sin(np.pi * u) ** 1.5 * 0.5


def tick():
    n = int(0.03 * SR)
    t = t_axis(n)
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 180) * 0.25


# ------------------------------------------------------------------ arrangement
# A minor: Am - F - C - G, one chord per bar
CHORDS = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
ROOTS = [33, 29, 36, 31]  # bass, an octave below the chord roots


def energy(t):
    """0 = intro/breakdown, 1 = light, 2 = full groove."""
    if t < T["bill"]:
        return 0
    if t < T["neutral"]:
        return 1
    if T["gap"] <= t < T["hist"]:
        return 0
    if t >= T["limits"] and t < T["end"]:
        return 1
    if t >= T["end"]:
        return -1
    return 2


beats = int(DUR / BEAT) + 1
kick_times = []
for b in range(beats):
    t0 = b * BEAT
    e = energy(t0)
    bar = int(t0 // BAR)
    chord, root = CHORDS[bar % 4], ROOTS[bar % 4]
    if e >= 1:
        add(kick(), t0, 0.9)
        kick_times.append(t0)
    if e == 2 and b % 2 == 1:
        add(clap(), t0, 0.55, 0.05)
    if e >= 1:
        add(hat(), t0 + BEAT / 2, 0.35 if e == 2 else 0.22, 0.3)
    if e == 2:
        add(hat(), t0 + BEAT / 4, 0.12, -0.3)
        add(hat(), t0 + 3 * BEAT / 4, 0.12, -0.3)
        if b % 4 == 3:
            add(hat(True), t0 + BEAT / 2, 0.18, 0.4)
    # bass: off-beat eighths (pumping), from the build onwards
    if e >= 1:
        for k, off in enumerate((0.5,)):
            f = midi(root + (12 if (b % 2 and e == 2) else 0))
            n = int(BEAT / 2 * SR)
            tt = t_axis(n)
            s = lp(saw(f, tt) + 0.6 * saw(f, tt, 0.004), 900 if e == 2 else 500) * np.exp(-tt * 5)
            add(np.tanh(2 * s) * 0.32, t0 + off * BEAT)
    # arp: sixteenth notes over the chord, in the full sections
    if e == 2:
        seq = [0, 1, 2, 1, 2, 0, 1, 2]
        for s16 in range(4):
            note = chord[seq[(b * 4 + s16) % len(seq)]] + 12
            add(pluck(midi(note)), t0 + s16 * BEAT / 4, 0.28, -0.35 + 0.7 * (s16 % 2))

# pad: one long chord per bar, everywhere, softer in full sections
for bar in range(int(DUR / BAR) + 1):
    t0 = bar * BAR
    chord = CHORDS[bar % 4]
    n = int(BAR * SR * 1.05)
    tt = t_axis(n)
    s = sum(saw(midi(m), tt, d) for m in chord for d in (-0.004, 0.0, 0.005)) / 9
    env = np.minimum(1, tt / 0.25) * np.minimum(1, (BAR * 1.05 - tt) / 0.3)
    s = lp(s, 1400 if energy(t0) != 2 else 1000) * env
    g = 0.3 if energy(t0) <= 0 else 0.18
    add(s, t0, g, -0.2)
    add(lp(s, 900), t0 + 0.012, g * 0.8, 0.2)  # slight delay on the other side for width

# sidechain: duck pad/bass/arp under each kick
duck = np.ones(N)
for k in kick_times:
    i = int(k * SR)
    n = int(0.3 * SR)
    seg = 1 - 0.55 * np.exp(-t_axis(n) * 9)
    duck[i:i + n] = np.minimum(duck[i:i + n], seg[: max(0, min(n, N - i))])
music_L, music_R = L * duck, R * duck
L[:] = 0
R[:] = 0

# ------------------------------------------------------------------ sound design on the picture
add(boom(1.6), 0.12, 0.55)                       # "Same votes."
add(boom(1.6), 0.82, 0.45)                       # "Different lines."
add(riser(2.2), T["bill"] - 2.2, 0.6)            # into the bill
add(boom(), T["bill"] + 2.1, 0.5)                # 824 lands
add(riser(3.0), T["neutral"] - 3.0, 0.7)         # into the maps
for k in ("neutral", "best", "worst"):           # map wipes
    add(whoosh(0.9), T[k] + 0.1, 0.9, -0.3)
    add(boom(1.2), T[k] + 1.25, 0.35)            # counter lands
add(riser(3.2), T["gap"] - 3.2, 0.8)             # into the 227
add(boom(2.8), T["gap"] + 0.3, 1.0)              # the big number
for i in range(32):                              # histogram bars ticking up
    add(tick(), T["hist"] + 0.6 + i * 0.018, 0.25, -0.5 + i / 32)
add(whoosh(0.7), T["hist"] + 1.8, 0.6, -0.6)     # gerrymanders shoot out
add(whoosh(0.7), T["hist"] + 2.1, 0.6, 0.6)
for i in range(5):
    add(tick(), T["states"] + 0.5 + i * 0.12, 0.4)
for i in range(3):
    add(whoosh(0.5), T["checks"] + 0.45 + i * 0.15, 0.35, -0.5 + i * 0.5)
add(riser(2.0), T["end"] - 2.0, 0.6)
add(boom(3.5), T["end"] + 0.1, 0.9)              # end card
sfx_L, sfx_R = L.copy(), R.copy()

# ------------------------------------------------------------------ mix and master
mix_L = music_L * 0.8 + sfx_L * 0.7
mix_R = music_R * 0.8 + sfx_R * 0.7
t = t_axis(N)
fade = np.minimum(1, t / 0.05) * np.clip((DUR - t) / 2.5, 0, 1)
mix = np.stack([mix_L, mix_R], axis=1) * fade[:, None]
mix = hp(mix.T, 28).T                            # remove sub-rumble
peak = np.max(np.abs(mix))
mix = np.tanh(mix / peak * 1.6) / np.tanh(1.6) * 0.89  # gentle limiting, peak ~ -1 dBFS
wavfile.write(sys.argv[1] if len(sys.argv) > 1 else "music.wav", SR, (mix * 32767).astype(np.int16))
print("ok", DUR, "s")
