"""Shared DSP helpers. Data dir (raw downloads) comes from env ZEMHERI_SES or ~/zemheri_gecici."""
import os, json, subprocess, tempfile
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly, stft, istft, fftconvolve

SR = 44100
ROOT = os.path.expanduser('~/Desktop/Oyun/proje').replace("\\", "/")
OUT = ROOT + '/ses'
DATA = os.environ.get('ZEMHERI_SES', os.path.expanduser('~/zemheri_gecici/ses_tasarimi').replace("\\", "/"))
META = DATA + '/_meta_out'
os.makedirs(META, exist_ok=True)

def n(sec): return int(round(sec * SR))
def rng(seed): return np.random.default_rng(seed)

USED = set()  # source ids loaded since the last save()

def load(i, stereo=False, path=None):
    USED.add(os.path.basename(path) if path else str(i))
    x, sr = sf.read(path or f'{DATA}/raw/{i}.wav', dtype='float64', always_2d=True)
    if not stereo: x = x.mean(1)
    elif x.shape[1] == 1: x = np.repeat(x, 2, 1)
    else: x = x[:, :2]
    if sr != SR: x = resample_poly(x, SR, sr, axis=0)
    x = x - x.mean(0)
    m = np.abs(x).max()
    return x / m if m > 0 else x

def filt(x, kind, f, order=4, zero=False):
    sos = butter(order, f, kind, fs=SR, output='sos')
    return (sosfiltfilt if zero else sosfilt)(sos, x, axis=0)
def lp(x, f, o=4): return filt(x, 'lowpass', f, o)
def hp(x, f, o=2): return filt(x, 'highpass', f, o)
def bp(x, a, b, o=2): return filt(x, 'bandpass', [a, b], o)

def peq(x, f0, gain_db, q=1.0):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + al * A, -2 * c, 1 - al * A]); a = np.array([1 + al / A, -2 * c, 1 - al / A])
    from scipy.signal import lfilter
    return lfilter(b / a[0], a / a[0], x, axis=0)

def pitch(x, semi):
    """Tape-style pitch shift: down = slower and longer."""
    r = 2 ** (semi / 12)
    idx = np.arange(0, len(x) - 1, r)
    if r > 1: x = lp(x, min(20000, SR / 2 / r * 0.95), 6)
    if x.ndim == 1: return np.interp(idx, np.arange(len(x)), x)
    return np.stack([np.interp(idx, np.arange(len(x)), x[:, k]) for k in range(x.shape[1])], 1)

def stretch(x, factor, win=0.08, seed=0):
    """Overlap-add time stretch with best-correlation grain alignment (factor>1 = longer)."""
    w = n(win); hop = w // 4; tol = hop // 2
    out = np.zeros(int(len(x) * factor) + w); norm = np.zeros_like(out); win_f = np.hanning(w)
    prev = None
    for o in range(0, len(out) - w, hop):
        c = int(o / factor)
        c = min(max(c, 0), len(x) - w - 1)
        if prev is not None and c > tol and prev + hop + w < len(x):
            ref = x[prev + hop:prev + hop + w]
            seg = x[c - tol:min(c + tol + w, len(x))]
            if len(seg) >= w:
                cc = fftconvolve(seg, ref[::-1], 'valid')
                c = c - tol + int(np.argmax(cc))
        g = x[c:c + w]
        if len(g) < w: break
        out[o:o + w] += g * win_f; norm[o:o + w] += win_f; prev = c
    return out[:int(len(x) * factor)] / np.maximum(norm[:int(len(x) * factor)], 1e-3)

def db(v): return 10 ** (v / 20)
def norm(x, peak_db=-3.0): return x * (db(peak_db) / (np.abs(x).max() + 1e-12))
def nz(x): return x / (np.abs(x).max() + 1e-12)

def fade(x, fin=0.003, fout=0.02):
    x = x.copy(); a = min(n(fin), len(x)); b = min(n(fout), len(x))
    sh = (-1,) + (1,) * (x.ndim - 1)
    if a: x[:a] *= (np.sin(np.linspace(0, np.pi / 2, a)) ** 2).reshape(sh)
    if b: x[-b:] *= (np.cos(np.linspace(0, np.pi / 2, b)) ** 2).reshape(sh)
    return x

def trim(x, thr_db=-46, pre=0.008, post=0.05):
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    w = np.sqrt(np.convolve(m * m, np.ones(220) / 220, 'same'))
    on = np.where(w > w.max() * db(thr_db))[0]
    if len(on) == 0: return x
    return x[max(0, on[0] - n(pre)):on[-1] + n(post)]

def denoise(x, amount=18.0, noise_pct=8):
    """Spectral gate; noise profile = quietest frames of the clip."""
    f, t, Z = stft(x, SR, nperseg=2048, noverlap=1536)
    mag = np.abs(Z); e = mag.sum(0)
    quiet = mag[:, e <= np.percentile(e[e > 0], noise_pct)]
    if quiet.size == 0: return x
    prof = np.median(quiet, 1, keepdims=True) * 1.8
    g = np.clip((mag - prof) / (mag + 1e-12), db(-amount), 1)
    from scipy.ndimage import uniform_filter
    g = uniform_filter(g, (3, 5))
    _, y = istft(Z * g, SR, nperseg=2048, noverlap=1536)
    y = y[:len(x)]
    return np.pad(y, (0, len(x) - len(y)))

def envelope(x, h=220):
    return np.sqrt(np.convolve(x * x, np.ones(441) / 441, 'same'))[::h] + 1e-9

def events(x, thr_db=-28, gap=0.12, mind=0.03):
    h = 220; e = envelope(x, h); d = 20 * np.log10(e / e.max()); floor = np.percentile(d, 10)
    on = d > max(thr_db, floor + 8)
    ev = []; s = None; last = 0
    for k, v in enumerate(on):
        if v:
            if s is None: s = k
            last = k
        elif s is not None and (k - last) * h / SR > gap:
            ev.append((s * h / SR, (last + 1) * h / SR)); s = None
    if s is not None: ev.append((s * h / SR, (last + 1) * h / SR))
    return [(a, b) for a, b in ev if b - a >= mind]

def hits(x, maxlen=0.6, thr_db=-24, gap=0.1, tail=0.15, pre=0.012, minpk=0.12):
    """Slice a recording into separate events, strongest-first order preserved in time."""
    ev = events(x, thr_db, gap); out = []
    for k, (a, b) in enumerate(ev):
        s = max(0, n(a - pre)); e = min(n(a + maxlen), n(b + tail))
        if k + 1 < len(ev): e = min(e, n(ev[k + 1][0] - 0.02))
        c = x[s:e]
        if len(c) > n(0.05) and np.abs(c).max() > minpk: out.append(fade(c, 0.004, min(0.08, len(c) / SR / 3)))
    return out

def cut(x, a, b=None, fin=0.005, fout=0.04):
    return fade(x[n(a):None if b is None else n(b)], fin, fout)

def mix(*parts):
    """parts: (signal, offset_seconds, gain). Signals may be mono or stereo (all same layout)."""
    L = max(n(o) + len(s) for s, o, g in parts)
    out = np.zeros((L,) + parts[0][0].shape[1:])
    for s, o, g in parts: out[n(o):n(o) + len(s)] += s * g
    return out

# ---------------- circular (seamless) tools ----------------
def cadd(buf, s, at, gain=1.0):
    """Add signal into a circular buffer at sample position `at` (wraps)."""
    N = len(buf); idx = (np.arange(len(s)) + int(at)) % N
    np.add.at(buf, idx, s * gain)

def cfilt(x, fn):
    """Zero-phase circular filtering: fn(freqs)->gain."""
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR); H = fn(f)
    return np.fft.irfft(X * H.reshape((-1,) + (1,) * (x.ndim - 1)), len(x), axis=0)
def clp(x, f, o=4): return cfilt(x, lambda q: 1 / np.sqrt(1 + (q / f) ** (2 * o)))
def chp(x, f, o=4): return cfilt(x, lambda q: 1 / np.sqrt(1 + (f / np.maximum(q, 1e-3)) ** (2 * o)))

def smooth_lfo(N, cycles, seed, lo=0.0, hi=1.0, power=1.0):
    """Periodic random curve: exactly loops over N samples. cycles = highest number of cycles per loop."""
    r = rng(seed); t = np.arange(N) / N; y = np.zeros(N)
    for k in range(1, cycles + 1):
        y += r.normal() / k ** 0.6 * np.cos(2 * np.pi * k * t + r.uniform(0, 2 * np.pi))
    y = (y - y.min()) / (y.max() - y.min())
    return lo + (hi - lo) * y ** power

def shaped_noise(N, seed, shape, nfft=4096):
    """Noise with time-varying spectrum, perfectly loopable. shape(f, frac) -> gain array [freq, frames]."""
    frames = max(1, int(round(N / (nfft // 4))))
    r = rng(seed); w = np.hanning(nfft); f = np.fft.rfftfreq(nfft, 1 / SR)
    H = shape(f, np.arange(frames) / frames)
    out = np.zeros(N); weight = np.zeros(N)
    noise = r.standard_normal(N)
    for k in range(frames):              # frames spread evenly around the circle
        idx = (np.arange(nfft) + (k * N) // frames) % N
        Z = np.fft.rfft(noise[idx] * w) * H[:, k]
        np.add.at(out, idx, np.fft.irfft(Z, nfft) * w)
        np.add.at(weight, idx, w * w)
    return out / np.maximum(weight, 1e-6)

def make_ir(seconds, seed, hf=6000, pre=0.02, stereo=True):
    """Synthetic reverb impulse response: decaying noise, darker over time."""
    N = n(seconds); r = rng(seed); t = np.arange(N) / SR
    out = []
    for ch in range(2 if stereo else 1):
        x = r.standard_normal(N) * np.exp(-6.9 * t / seconds)
        dark = lp(x, hf / 5, 2); bright = lp(x, hf, 2)
        k = np.exp(-4 * t / seconds)
        y = bright * k + dark * (1 - k)
        y[:n(pre)] *= 0.0
        for d, g in zip(r.uniform(0.004, pre + 0.04, 8), r.uniform(0.2, 0.7, 8)):
            y[n(d)] += g * r.choice([-1, 1]) * 6
        out.append(y / np.sqrt((y * y).sum()))
    return np.stack(out, 1) if stereo else out[0]

def reverb(x, ir, wet=0.25, circular=False):
    """x mono or stereo, ir stereo -> stereo."""
    if x.ndim == 1: x = np.stack([x, x], 1)
    N = len(x)
    y = np.stack([fftconvolve(x[:, k], ir[:, k]) for k in range(2)], 1)
    if circular:
        w = np.zeros((N, 2))
        for s in range(0, len(y), N):
            seg = y[s:s + N]; w[:len(seg)] += seg
        return x * (1 - wet) + w * wet
    d = np.zeros((len(y), 2)); d[:N] = x
    return d * (1 - wet) + y * wet

def xloop(x, xf):
    """Turn a non-periodic recording into a loop with an equal-power crossfade."""
    k = n(xf); y = x[:len(x) - k].copy()
    t = np.linspace(0, np.pi / 2, k).reshape((-1,) + (1,) * (x.ndim - 1))
    y[:k] = y[:k] * np.sin(t) + x[len(x) - k:] * np.cos(t)
    return y

def lufs(x):
    import pyloudnorm as pyln
    return pyln.Meter(SR).integrated_loudness(x)
def to_lufs(x, target, ceil_db=-1.5):
    x = x * db(target - lufs(x))
    c = db(ceil_db)
    if np.abs(x).max() > c:  # soft-knee limiter only on the rare peaks
        k = c * 0.6; a = np.abs(x); over = a > k
        x = np.where(over, np.sign(x) * (k + (c - k) * np.tanh((a - k) / (c - k))), x)
    return x

def save(folder, name, x, loop, kaynak):
    """Write OGG Vorbis q6 via ffmpeg and record metadata."""
    os.makedirs(f'{OUT}/{folder}', exist_ok=True)
    x = np.asarray(x, dtype='float64')
    assert np.isfinite(x).all(), name
    x = x - x.mean(0)
    if not loop: x = fade(x, 0.002, 0.012)
    path = f'{OUT}/{folder}/{name}.ogg'
    with tempfile.TemporaryDirectory() as d:
        sf.write(d + '/a.wav', x, SR, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', d + '/a.wav', '-c:a', 'libvorbis', '-q:a', '6', '-ar', str(SR), path], check=True)
    meta = {'yol': f'ses/{folder}/{name}.ogg', 'saniye': round(len(x) / SR, 3), 'loop': bool(loop), 'kaynak': kaynak, '_src': sorted(USED)}
    USED.clear()
    json.dump(meta, open(f'{META}/{name}.json', 'w'))
