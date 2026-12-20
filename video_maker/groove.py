"""Small synth groove maker: different drums, bass, chords and key per style, so videos don't share one backing loop."""
import numpy as np
from scipy import signal

# chord roots (semitones from the key) per bar, and chord quality
PROG = {
    "pop":   ([0, -4, 3, -2], "min"),
    "dance": ([0, 5, 3, 7], "min"),
    "rap":   ([0, 0, -2, -4], "min"),
    "hype":  ([0, 3, -2, 5], "min"),
    "chill": ([0, 5, 2, 7], "maj7"),
    "mix":   ([0, -4, 3, -2], "min"),
}
CHORD = {"min": (0, 3, 7), "maj7": (0, 4, 7, 11)}


def bed(style, bpm, dur, SR, rng, key=57, lite=False):
    style = style if style in PROG else "pop"
    n = int(dur * SR)
    out = np.zeros(n + SR)
    step = 60 / bpm / 4  # one 16th note
    t = lambda d: np.arange(int(d * SR)) / SR

    def add(at, s, g=1.0):
        i = int(at * SR)
        if i < 0 or i >= n:
            return
        s = s[: len(out) - i]
        out[i:i + len(s)] += s * g

    k = t(.35)
    kick = np.sin(2 * np.pi * (45 * k + 90 * (1 - np.exp(-k * 28)) / 28)) * np.exp(-k * 11)
    k8 = t(.6)
    k808 = np.sin(2 * np.pi * (38 * k8 + 60 * (1 - np.exp(-k8 * 18)) / 18)) * np.exp(-k8 * 4.5)
    sn = t(.22)
    snare = (signal.sosfilt(signal.butter(2, [1200, 6500], "bandpass", fs=SR, output="sos"), rng.standard_normal(len(sn))) * np.exp(-sn * 24)
             + np.sin(2 * np.pi * 185 * sn) * np.exp(-sn * 32) * .5) * .9
    cl = t(.25)
    clap = signal.sosfilt(signal.butter(2, [900, 4500], "bandpass", fs=SR, output="sos"), rng.standard_normal(len(cl)))
    clap = clap * (np.exp(-cl * 28) + .8 * np.exp(-np.clip(cl - .014, 0, None) * 40) * (cl > .014) + .6 * np.exp(-np.clip(cl - .03, 0, None) * 40) * (cl > .03)) * .6
    h = t(.06)
    hat = np.diff(rng.standard_normal(len(h) + 1)) * np.exp(-h * 90) * .5
    oh = t(.25)
    ohat = np.diff(rng.standard_normal(len(oh) + 1)) * np.exp(-oh * 16) * .35
    sh = t(.09)
    shaker = signal.sosfilt(signal.butter(2, [5000, 9000], "bandpass", fs=SR, output="sos"), rng.standard_normal(len(sh))) * np.exp(-sh * 45) * .5

    def note_hz(m):
        return 440 * 2 ** ((m - 69) / 12)

    def sub(m, d, slide=0.0):
        x = t(d)
        f = note_hz(m) * (1 + slide * np.exp(-x * 18))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(x * 90, 1) * np.minimum((d - x) * 40, 1)

    def saw_bass(m, d):
        x = t(d)
        ph = np.cumsum(np.full(len(x), note_hz(m))) / SR % 1
        s = (2 * ph - 1)
        s = signal.sosfilt(signal.butter(2, 420, fs=SR, output="sos"), s)
        return s * np.minimum(x * 90, 1) * np.exp(-x * 3.2)

    def pluck(m, d=.28):
        x = t(d)
        ph = np.cumsum(np.full(len(x), note_hz(m))) / SR % 1
        s = np.abs(4 * ph - 2) - 1
        return s * np.exp(-x * 11) * np.minimum(x * 200, 1)

    def epiano(m, d=1.4):
        x = t(d)
        f = note_hz(m)
        mod = np.sin(2 * np.pi * f * 3 * x) * 1.2 * np.exp(-x * 5)
        return np.sin(2 * np.pi * f * x + mod) * np.exp(-x * 2.2) * np.minimum(x * 120, 1)

    def pad(m, d):
        x = t(d)
        f = note_hz(m)
        s = np.sin(2 * np.pi * f * x) + .5 * np.sin(2 * np.pi * f * 1.004 * x) + .25 * np.sin(4 * np.pi * f * x)
        return s * np.minimum(x * 4, 1) * np.minimum((d - x) * 4, 1)

    roots, qual = PROG[style]
    tones = CHORD[qual]
    bars = int(dur / (step * 16)) + 2
    for bar in range(bars):
        b0 = bar * step * 16
        root = key + roots[bar % 4]
        chord = [root + 12 + o for o in tones]
        P = lambda s_: b0 + s_ * step
        if style in ("pop", "mix"):
            for s_ in (0, 4, 8, 12): add(P(s_), kick, .8)
            for s_ in (4, 12): add(P(s_), clap, .5)
            for s_ in (2, 6, 10, 14): add(P(s_), hat, .5)
            for s_ in range(0, 16, 2): add(P(s_), sub(root - 12, step * 1.8), .55)
            if not lite:
                for j, s_ in enumerate(range(0, 16, 2)): add(P(s_), pluck(chord[j % 3] + 12), .18)
        elif style == "dance":
            for s_ in (0, 4, 8, 12): add(P(s_), kick, .85)
            for s_ in (2, 6, 10, 14): add(P(s_), ohat, .5); add(P(s_), saw_bass(root - 12, step * 2), .5)
            for s_ in (4, 12): add(P(s_), clap, .45)
            if not lite:
                for s_ in (3, 7, 11, 15): add(P(s_), pluck(chord[(s_ // 4) % 3] + 12, .18), .2)
        elif style == "rap":
            for s_ in (0, 7, 10): add(P(s_), kick, .9)
            for s_ in (4, 12): add(P(s_), snare, .7)
            for s_ in range(0, 16, 2): add(P(s_) + (step * .35 if (s_ // 2) % 2 else 0), hat, .45)
            add(P(0), sub(root - 12, step * 6, .3), .7); add(P(10), sub(root - 12 + (0 if bar % 2 else -2), step * 5), .6)
            if not lite and bar % 2 == 0:
                for m_ in chord: add(P(0), epiano(m_ + 12, 1.6), .1)
        elif style == "hype":
            add(P(0), k808, .9); add(P(6), kick, .8); add(P(11), kick, .7)
            add(P(8), snare, .8); add(P(8), clap, .3)
            for s_ in range(16):
                if bar % 4 == 3 and s_ >= 12: add(P(s_) + (s_ - 12) * 0.0, hat, .35)
                elif s_ % 2 == 0: add(P(s_), hat, .4)
            add(P(0), sub(root - 12, step * 5, .6), .6); add(P(11), sub(root - 12 + 3, step * 4, .6), .5)
            if not lite:
                for s_, o in ((2, 0), (5, 7), (9, 3), (13, 7)): add(P(s_), pluck(root + 24 + o, .2), .16)
        elif style == "chill":
            add(P(0), kick, .55); add(P(10), kick, .45); add(P(8), snare, .35)
            for s_ in range(0, 16, 2): add(P(s_), shaker, .45)
            add(P(0), sub(root - 12, step * 8), .5); add(P(8), sub(root - 12 + 7, step * 8), .4)
            for m_ in chord: add(P(0), epiano(m_, 2.4), .13 if not lite else .08)
    sos = signal.butter(2, 14000, fs=SR, output="sos")
    out = signal.sosfilt(sos, out)[:n]
    p = np.abs(out).max()
    return out / p * .5 if p else out
