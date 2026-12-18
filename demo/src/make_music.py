"""Procedural soundtrack for the CS440 demo "EVERY BODY DANCES" (numpy only).

112.5 BPM: beat = 16 frames @30 fps, bar = 64 frames; 43 bars = 2752 frames = 91.733 s.
Chord loop F - Dm - Bb - C, final bar resolves to F major.
Structure follows the picture: light intro (bars 0-2), groove (3-6), full + arp (7-16),
dark half-time (17-22), impact + full (23-41), big final hit (42).

Writes demo_music.wav (16-bit stereo, 44.1 kHz) next to this file.
"""
import os
import time
import wave

import numpy as np

SR = 44100
FPS = 30.0
BEAT = 16.0 / FPS
BAR = 64.0 / FPS
ST = BAR / 16.0  # one 16th = 4 frames
BARS = 43
N = int(round(BARS * BAR * SR))  # 4,045,440 samples

rng = np.random.default_rng(440)
L = np.zeros(N, dtype=np.float32)
R = np.zeros(N, dtype=np.float32)


def midi(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def tvec(dur):
    return (np.arange(int(dur * SR), dtype=np.float32) / SR).astype(np.float32)


# ------------------------------------------------------------------ instruments
def kick(amp=1.0):
    t = tvec(0.42)
    f = 46.0 + 120.0 * np.exp(-t / 0.026)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.12)
    click = np.sin(2 * np.pi * 1500 * t) * np.exp(-t / 0.004) * 0.35
    return (np.tanh(1.7 * (body + click)) * 0.62 * amp).astype(np.float32)


def clap(amp=1.0):
    t = tvec(0.30)
    x = rng.standard_normal(len(t)).astype(np.float32)
    x = np.diff(x, prepend=0.0)
    env = np.exp(-t / 0.065)
    for d in (0.0, 0.011, 0.023):
        m = t >= d
        env[m] += 0.8 * np.exp(-(t[m] - d) / 0.012)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.5
    return ((x * env * 0.30 + tone * 0.25) * amp).astype(np.float32)


def hat(open_=False, amp=1.0):
    dur = 0.28 if open_ else 0.06
    t = tvec(dur)
    x = rng.standard_normal(len(t)).astype(np.float32)
    x = np.diff(np.diff(x, prepend=0.0), prepend=0.0)
    env = np.exp(-t / (0.085 if open_ else 0.016))
    return ((x * env * 0.16) * amp).astype(np.float32)


def bass(m, dur, amp=1.0):
    t = tvec(dur)
    f = midi(m)
    sig = np.zeros(len(t), dtype=np.float32)
    for k, w in ((1, 1.0), (2, 0.5), (3, 0.28), (4, 0.16), (5, 0.1)):
        sig += w * np.sin(2 * np.pi * k * f * t) * np.exp(-t * (2.0 + 2.5 * k))
    att = 1 - np.exp(-t / 0.004)
    return (np.tanh(1.4 * sig * att * 1.3) * 0.42 * amp).astype(np.float32)


def subbass(m, dur, amp=1.0):
    t = tvec(dur)
    f = midi(m)
    sig = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t) + 0.15 * np.sin(2 * np.pi * 3 * f * t)
    env = (1 - np.exp(-t / 0.05)) * np.clip((dur - t) / 0.25, 0, 1)
    return (sig * env * 0.34 * amp).astype(np.float32)


def pluck(m, dur=0.34, amp=1.0):
    t = tvec(dur)
    f = midi(m)
    sig = np.zeros(len(t), dtype=np.float32)
    for k, w in ((1, 1.0), (2, 0.42), (3, 0.22), (4, 0.12), (6, 0.05)):
        sig += w * np.sin(2 * np.pi * k * f * t) * np.exp(-t * (1.0 + k * 5.5))
    att = 1 - np.exp(-t / 0.002)
    return (sig * att * 0.20 * amp).astype(np.float32)


def lead(m, dur=0.30, amp=1.0):
    t = tvec(dur)
    f = midi(m)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    sig = np.sin(ph) + 0.35 * np.sin(3 * ph) * np.exp(-t / 0.08) + 0.15 * np.sin(2 * ph)
    env = (1 - np.exp(-t / 0.004)) * np.exp(-t / 0.16)
    return (sig * env * 0.17 * amp).astype(np.float32)


def pad(notes, dur, amp=1.0):
    t = tvec(dur + 0.35)
    pl = np.zeros(len(t), dtype=np.float32)
    pr = np.zeros(len(t), dtype=np.float32)
    for m in notes:
        f = midi(m)
        for det, side in ((1.0035, 1), (0.9965, -1)):
            ph0 = rng.uniform(0, 2 * np.pi)
            s = np.zeros(len(t), dtype=np.float32)
            for k in range(1, 6):
                s += (1.0 / k ** 1.4) * np.sin(2 * np.pi * k * f * det * t + ph0 * k)
            pl += s * (0.62 if side > 0 else 0.38)
            pr += s * (0.38 if side > 0 else 0.62)
    env = np.minimum(t / 0.12, 1.0) * np.clip((dur + 0.35 - t) / 0.30, 0.0, 1.0)
    g = 0.05 * amp
    return (pl * env * g).astype(np.float32), (pr * env * g).astype(np.float32)


def riser(dur, amp=1.0):
    t = tvec(dur)
    x = rng.standard_normal(len(t)).astype(np.float32)
    x = np.diff(x, prepend=0.0)
    env = (t / dur) ** 2.2
    f = 220.0 * (2.0 ** (2.2 * t / dur))
    sweep = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    return ((x * 0.22 + sweep) * env * 0.34 * amp).astype(np.float32)


def impact(amp=1.0, low=44.0, dur=1.6):
    t = tvec(dur)
    f = low + 70.0 * np.exp(-t / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-t / 0.45)
    x = rng.standard_normal(len(t)).astype(np.float32)
    x = np.diff(x, prepend=0.0)
    crash = x * np.exp(-t / 0.40) * 0.28
    return ((np.tanh(2.0 * sub) * 0.55 + crash) * 0.55 * amp).astype(np.float32)


# ------------------------------------------------------------------ mixer
def add(sig, t0, gain=1.0, pan=0.0):
    i0 = int(round(t0 * SR))
    if i0 >= N:
        return
    n = min(len(sig), N - i0)
    gl = float(np.cos((pan + 1.0) * np.pi / 4.0) * gain)
    gr = float(np.sin((pan + 1.0) * np.pi / 4.0) * gain)
    L[i0:i0 + n] += sig[:n] * gl
    R[i0:i0 + n] += sig[:n] * gr


def add_lr(sl, sr, t0, gain=1.0):
    i0 = int(round(t0 * SR))
    if i0 >= N:
        return
    n = min(len(sl), N - i0)
    L[i0:i0 + n] += sl[:n] * gain
    R[i0:i0 + n] += sr[:n] * gain


# ------------------------------------------------------------------ harmony
CH = {
    "F": (41, [53, 57, 60, 65]),
    "Dm": (38, [50, 53, 57, 60]),
    "Bb": (34, [46, 50, 53, 58]),
    "C": (36, [48, 52, 55, 58]),
    "Fbig": (29, [53, 57, 60, 65, 69]),
}
PROG = ["F", "Dm", "Bb", "C"]
PENTA = [65, 67, 69, 72, 74, 77, 79, 81]
LEAD_A = [(0, 2), (1, 4), (2, 3), (4, 2), (5, 1), (6, 2), (8, 4), (9, 5), (10, 4), (12, 3), (14, 2)]
LEAD_B = [(0, 1), (1, 2), (2, 4), (3, 3), (4, 2), (6, 1), (8, 2), (10, 4), (11, 3), (12, 2), (14, 0)]
ARP_IDX = (0, 1, 2, 1, 0, 1, 2, 3, 0, 1, 2, 1, 0, 2, 3, 2)
BASS_PAT = ((0, 0, 1.7), (3, 0, 1.1), (6, 0, 1.6), (8, 0, 1.6), (11, 12, 0.9), (14, 7, 1.3))

IMPACTS = [(3, 0.55), (7, 0.8), (12, 0.9), (17, 1.0), (23, 1.1), (25, 0.95), (31, 1.0), (37, 1.0)]
RISERS = [(2, 1, 0.55), (6, 1, 0.7), (11, 1, 0.75), (16, 1, 0.85), (21, 2, 0.9),
          (24, 1, 0.7), (30, 1, 0.75), (36, 1, 0.8), (41, 1, 0.9)]


def chord_of(b):
    if b == 41:
        return "C"
    if b == 42:
        return "Fbig"
    return PROG[b % 4]


def bar_type(b):
    if b <= 2:
        return "intro"
    if b <= 6:
        return "groove"
    if b <= 16:
        return "full"
    if b <= 22:
        return "dark"
    if b == 42:
        return "finale"
    return "full"


def build():
    for b, g in IMPACTS:
        add(impact(g), b * BAR)
    for b0, nb, g in RISERS:
        add(riser(nb * BAR - 0.02, g), b0 * BAR + 0.02)

    for b in range(BARS):
        tb = b * BAR
        name = chord_of(b)
        root, notes = CH[name]
        typ = bar_type(b)

        if typ == "intro":
            pL, pR = pad(notes, BAR, amp=1.05 if b == 0 else 0.9)
            add_lr(pL, pR, tb)
            if b >= 1:
                add(kick(0.7), tb)
                add(kick(0.7), tb + 8 * ST)
            for st in range(0, 16, 2):
                add(hat(False, 0.7 if st % 4 == 0 else 0.45), tb + st * ST, pan=0.22)
            if b >= 1:
                arp_notes = [n + 12 for n in notes]
                for k, ai in enumerate(range(8)):
                    m = arp_notes[ai % len(arp_notes)]
                    add(pluck(m, 0.32, 0.6), tb + (k * 2) * ST, pan=0.3 if k % 2 == 0 else -0.3)
            if b == 2:
                add(subbass(root, BAR, 0.55), tb)

        elif typ == "groove":
            for st in (0, 4, 8, 12):
                add(kick(0.85), tb + st * ST)
            add(clap(0.8), tb + 4 * ST, pan=0.04)
            add(clap(0.8), tb + 12 * ST, pan=-0.04)
            for st in range(0, 16, 2):
                add(hat(False, 0.9 if st % 4 == 0 else 0.55), tb + st * ST, pan=0.22)
            for st, off, dl in BASS_PAT:
                add(bass(root + off, dl * ST + 0.05), tb + st * ST)
            pL, pR = pad(notes, BAR, 0.85)
            add_lr(pL, pR, tb)

        elif typ == "full":
            for st in (0, 4, 8, 12):
                add(kick(1.0), tb + st * ST)
            add(clap(1.0), tb + 4 * ST, pan=0.04)
            add(clap(1.0), tb + 12 * ST, pan=-0.04)
            for st in range(0, 16, 2):
                add(hat(False, 1.0 if st % 4 == 0 else 0.62), tb + st * ST, pan=0.22)
            add(hat(True, 0.75), tb + 6 * ST, pan=-0.15)
            add(hat(True, 0.75), tb + 14 * ST, pan=-0.15)
            for st, off, dl in BASS_PAT:
                off2 = off if st != 14 else (7 if b % 2 else 0)
                add(bass(root + off2, dl * ST + 0.05), tb + st * ST)
            pL, pR = pad(notes, BAR, 0.85)
            add_lr(pL, pR, tb)
            arp_notes = [n + 12 for n in notes]
            for k, ai in enumerate(ARP_IDX):
                vel = 1.0 if k % 4 == 0 else 0.72
                add(pluck(arp_notes[ai % len(arp_notes)], 0.30, vel), tb + k * ST, pan=0.35 if k % 2 == 0 else -0.35)
            if 25 <= b <= 41:
                motif = LEAD_A if b % 2 == 0 else LEAD_B
                for st, deg in motif:
                    m = PENTA[deg % len(PENTA)]
                    add(lead(m, 0.30, 0.95), tb + st * ST, pan=0.18 if st % 2 == 0 else -0.18)
                    add(lead(m, 0.30, 0.34), tb + st * ST + 3 * ST, pan=-0.18 if st % 2 == 0 else 0.18)

        elif typ == "dark":
            add(kick(0.95), tb)
            if b != 22:
                add(kick(0.95), tb + 8 * ST)
                add(clap(0.7), tb + 8 * ST, pan=0.05)
                for st in (2, 6, 10, 14):
                    add(hat(False, 0.5), tb + st * ST, pan=0.3)
            if b == 21:
                add(clap(0.85), tb + 8 * ST)
            pL, pR = pad([n - 12 for n in notes], BAR, 1.35)
            add_lr(pL, pR, tb)
            add(subbass(root, BAR * 0.97, 0.9), tb)

        elif typ == "finale":
            add(impact(1.25, low=40.0, dur=2.1), tb)
            add(kick(1.0), tb)
            add(clap(1.0), tb)
            add(hat(True, 1.0), tb, pan=0.2)
            pL, pR = pad([53, 57, 60, 65, 69, 72], 2.0, 1.9)
            add_lr(pL, pR, tb)
            add(subbass(41, 1.9, 0.9), tb)
            add(bass(41, 0.5, 1.0), tb)
            for i, m in enumerate([65, 69, 72, 77, 81, 84]):
                add(pluck(m, 0.5, 1.0), tb + i * ST * 0.5, pan=-0.3 + 0.12 * i)


def main():
    global L, R
    t0 = time.time()
    build()
    print("synthesised in %.1fs" % (time.time() - t0), flush=True)

    # per-section RMS report
    for name, a, b in (("S0", 0, 3), ("S1", 3, 7), ("S2", 7, 12), ("S3", 12, 17),
                       ("S4", 17, 23), ("S5", 23, 25), ("S6", 25, 31), ("S7", 31, 37), ("S8", 37, 43)):
        i0, i1 = int(a * BAR * SR), min(N, int(b * BAR * SR))
        rms = float(np.sqrt(np.mean(L[i0:i1] ** 2 + R[i0:i1] ** 2) * 0.5))
        print("  %s bars %2d-%2d  rms %.4f  peak %.3f" % (name, a, b - 1, rms, float(np.abs(L[i0:i1]).max())), flush=True)

    peak = float(max(np.abs(L).max(), np.abs(R).max()))
    g = 0.89 / peak
    L *= g
    R *= g
    fi = int(0.03 * SR)
    ramp = np.linspace(0.0, 1.0, fi, dtype=np.float32)
    L[:fi] *= ramp
    R[:fi] *= ramp
    fo = int(0.45 * SR)
    ramp = np.linspace(1.0, 0.0, fo, dtype=np.float32) ** 1.5
    L[-fo:] *= ramp
    R[-fo:] *= ramp

    _here = os.path.dirname(os.path.abspath(__file__))
    _audio = os.path.join(os.path.dirname(_here), "assets", "audio")
    out = os.path.join(_audio if os.path.isdir(_audio) else _here, "demo_music.wav")
    pcm = np.empty((N, 2), dtype=np.int16)
    pcm[:, 0] = np.clip(L * 32767.0, -32768, 32767).astype(np.int16)
    pcm[:, 1] = np.clip(R * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("wrote %s  %d samples = %.3fs  (gain %.3f)" % (out, N, N / float(SR), g))


if __name__ == "__main__":
    main()
