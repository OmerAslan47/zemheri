"""Instruments: CC0 VSCO-2-CE orchestral samples + physical-model baglama + synthesized ney."""
import os, re, glob, functools
import numpy as np
from scipy.signal import lfilter, fftconvolve
from common import *

VS = DATA + '/vsco/'
NAMES = {'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
BANKS = {
    'cello': 'Strings__Cello Section__susvib__susvib_*_v1_1.wav',
    'cello_f': 'Strings__Cello Section__susvib__susvib_*_v3_1.wav',
    'cello_trem': 'Strings__Cello Section__trem__trem_*_v2_1.wav',
    'cello_spic': 'Strings__Cello Section__spic__spic_*_v2_RR1.wav',
    'bass': 'Strings__Solo Contrabass__SusNV__*_v1_rr1.wav',
    'bass_f': 'Strings__Solo Contrabass__SusNV__*_v3_rr1.wav',
    'bass_trem': 'Strings__Solo Contrabass__Trem__*_v2_rr1.wav',
    'viola': 'Strings__Viola Section__susvib__*_v1_1.wav',
    'viola_trem': 'Strings__Viola Section__trem__*_v2_rr1.wav',
    'violin': 'Strings__Violin Section__susVib__*_v1.wav',
    'violin_f': 'Strings__Violin Section__susVib__*_v2.wav',
    'violin_trem': 'Strings__Violin Section__Trem__*_v2.wav',
}

def midi_hz(m): return 440 * 2 ** ((m - 69) / 12)

def f0_of(x, lo, hi):
    s = x[len(x)//4:len(x)//4 + 32768]
    X = np.fft.rfft(s, 65536); ac = np.fft.irfft(np.abs(X) ** 2)
    a, b = int(SR / hi), int(SR / lo) + 1
    return SR / (a + np.argmax(ac[a:b]))

@functools.lru_cache(None)
def bank(name):
    files = sorted(glob.glob(VS + glob.escape(BANKS[name]).replace('[*]', '*')))
    out = []
    for p in files:
        m = re.search(r'_([A-G]#?)(\d)_', os.path.basename(p))
        out.append([NAMES[m[1]] + 12 * (int(m[2]) + 1), p])
    assert out, name
    # filename octave convention differs between libraries: measure it
    offs = []
    for midi, p in out[::max(1, len(out)//6)]:
        hz = midi_hz(midi)
        cands = [(np.abs(np.log2(f0_of(load(None, path=p), hz * 2**(o - 0.4), hz * 2**(o + 0.4)) / (hz * 2**o))), o) for o in (0,)]
        f = f0_of(load(None, path=p), hz * 0.45, hz * 2.3)
        offs.append(round(np.log2(f / hz)))
    off = int(np.median(offs)) * 12
    return tuple((m + off, p) for m, p in out)

@functools.lru_cache(maxsize=64)
def raw_sample(p):
    x = load(None, stereo=True, path=p)
    return trim(x, -36, 0.005, 0.1)

def note(name, hz, dur, att=0.3, rel=0.6, offset=0.0):
    """Stereo sustained/short note from a sample bank, extended by crossfade looping if needed."""
    m = 69 + 12 * np.log2(hz / 440)
    midi, p = min(bank(name), key=lambda t: abs(t[0] - m))
    USED.add(os.path.basename(p))
    x = raw_sample(p)
    x = pitch(x, m - midi)[n(offset):]
    need = n(dur + rel)
    if len(x) < need and 'spic' not in name:
        body = x[int(len(x) * 0.18):int(len(x) * 0.82)]
        xf = min(n(0.6), len(body) // 3); t = np.linspace(0, np.pi / 2, xf)[:, None]
        y = x[:int(len(x) * 0.82)].copy()
        while len(y) < need:
            y[-xf:] = y[-xf:] * np.cos(t) + body[:xf] * np.sin(t)
            y = np.concatenate([y, body[xf:]])
        x = y
    x = x[:need]
    x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * 0.1
    env = np.ones(len(x))
    a = min(n(att), len(x)); env[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    r = min(n(rel), len(x)); env[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return x * env[:, None]

def oneshot(path, semi=0, dur=None):
    x = raw_sample(VS + path)
    USED.add(path)
    x = pitch(x, semi)
    if dur: x = fade(x[:n(dur)], 0.002, min(1.0, dur / 3))
    return x / (np.abs(x).max() + 1e-9)

# ---------------- baglama (extended Karplus-Strong) ----------------
def _string(hz, dur, t60, seed, bright, pick_pos=0.13):
    s = 0.18                              # loop lowpass weight (brightness decay)
    D = SR / hz - s
    L = int(D); d = D - L
    g = 10 ** (-3 / (t60 * hz))
    taps = np.convolve([1 - d, d], [1 - s, s]) * g
    a = np.zeros(L + 3); a[0] = 1; a[L:L + 3] -= taps
    r = rng(seed)
    exc = np.zeros(n(dur))
    m = int(SR / hz)
    burst = lp(r.standard_normal(m + 8), bright, 2)[8:]
    burst -= burst.mean()
    k = max(1, int(m * pick_pos))
    burst[k:] -= burst[:-k].copy()        # pick position comb
    exc[:m] = burst
    exc[:n(0.004)] += r.standard_normal(n(0.004)) * np.linspace(1, 0, n(0.004)) * 0.5   # plectrum click
    return lfilter([1.0], a, exc)

BODY = [(190, 0.035, 1.0), (355, 0.025, 0.7), (610, 0.018, 0.5), (1150, 0.012, 0.35), (2400, 0.006, 0.3), (3900, 0.004, 0.18)]
def _body_ir():
    t = np.arange(n(0.12)) / SR
    y = sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t / tau) for f, tau, g in BODY)
    return y / np.abs(y).sum() * 6

def baglama(hz, dur, vel=0.8, seed=0, mute=None):
    """Three-wire course (two unison + one a few cents off), plectrum pluck, wooden body."""
    bright = 2500 + 6000 * vel
    t60 = 3.2 * (220 / hz) ** 0.4
    y = sum(_string(hz * 2 ** (c / 1200), dur, t60, seed * 7 + i, bright) * g
            for i, (c, g) in enumerate([(0, 1.0), (3.5, 0.8), (-2.8, 0.7)]))
    y = y + 0.9 * fftconvolve(y, _body_ir())[:len(y)]
    y = hp(y, 90)
    y = y / (np.abs(y).max() + 1e-9) * vel
    return fade(y, 0.0008, min(0.25, dur / 3))

def tremolo(hz, dur, vel=0.6, rate=13, seed=0):
    r = rng(seed); out = np.zeros(n(dur) + n(0.6)); t = 0.0; k = 0
    while t < dur:
        sw = 0.6 + 0.4 * np.sin(np.pi * t / dur)
        s = baglama(hz, 0.4, vel * sw * (1.0 if k % 2 == 0 else 0.75), seed + k % 5)
        cadd_lin(out, s[:n(0.4)], t)
        t += r.uniform(0.92, 1.08) / rate; k += 1
    return out

def cadd_lin(buf, s, at):
    i = n(at); m = min(len(s), len(buf) - i)
    if m > 0: buf[i:i + m] += s[:m]

# ---------------- ney ----------------
def ney(notes, seed=0, breath=1.0):
    """Legato phrase. notes = [(start_s, dur_s, hz, vel)], one continuous breath."""
    r = rng(seed)
    end = max(a + d for a, d, h, v in notes) + 0.5
    N = n(end); t = np.arange(N) / SR
    cents = np.zeros(N); amp = np.zeros(N); vib_depth = np.zeros(N)
    base = notes[0][2]
    prev = 1200 * np.log2(notes[0][2] / base) - 90          # scoop into the first note
    for a, d, h, v in notes:
        i, j = n(a), n(a + d)
        c = 1200 * np.log2(h / base)
        g = n(min(0.14, d * 0.4))
        cents[i:] = c
        cents[i:i + g] = prev + (c - prev) * (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, g)))
        prev = c
        e = np.ones(j - i)
        k = min(n(0.12), len(e)); e[:k] = np.linspace(0.55, 1, k)
        e *= 0.85 + 0.15 * np.sin(np.linspace(0, np.pi, len(e)))
        amp[i:j] = e * v
        if d > 0.8:
            vib_depth[i + n(0.45):j] = np.linspace(0, 22, j - i - n(0.45))
    first = n(notes[0][0]); k = n(0.25); amp[first:first + k] *= np.linspace(0, 1, k) ** 1.5
    amp = lp(amp, 7, 2); amp = np.clip(amp, 0, None)
    drift = lp(r.standard_normal(N), 3, 2); drift = drift / drift.std() * 6
    vib = np.sin(2 * np.pi * np.cumsum(5.0 + 0.4 * np.sin(2 * np.pi * 0.3 * t)) / SR) * lp(vib_depth, 4, 2)
    f = base * 2 ** ((cents + drift + vib) / 1200)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = (np.sin(ph) + 0.42 * np.sin(2 * ph + 0.7) * (0.5 + amp) + 0.16 * np.sin(3 * ph + 1.9) * amp
            + 0.07 * np.sin(4 * ph + 0.4) * amp + 0.03 * np.sin(5 * ph))
    nb = lp(r.standard_normal(N), 90, 2); nb /= nb.std()
    nb2 = lp(r.standard_normal(N), 200, 2); nb2 /= nb2.std()
    pitched_noise = nb * np.sin(ph) * 0.17 + nb2 * np.sin(2 * ph) * 0.09    # breath colouring the partials
    air = bp(r.standard_normal(N), 1200, 4200) * 0.04
    onset = np.zeros(N)
    for a, d, h, v in notes:
        i = n(a); m = min(n(0.11), N - i)
        onset[i:i + m] += np.sin(np.linspace(0, np.pi, m)) * v
    y = tone * (1 + 0.06 * vib / 22) * amp + (pitched_noise * amp + air * (amp ** 0.7 + onset * 1.4)) * breath
    return y / (np.abs(y).max() + 1e-9)
