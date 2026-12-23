"""Light DSP: whisperisation, tremor, tempo, trim, loudness, OGG export."""
import subprocess, tempfile, os
import numpy as np, soundfile as sf, librosa, pyworld as pw, pyloudnorm as pyln
from scipy.signal import butter, sosfiltfilt

def whisperize(y, sr, keep_voice=0.0):
    """Noise-excited resynthesis: same formants and timing, no vocal-fold pitch."""
    x = y.astype(np.float64)
    f0, t = pw.harvest(x, sr, frame_period=5.0)
    env = pw.cheaptrick(x, f0, t, sr)
    ap = pw.d4c(x, f0, t, sr)
    w = pw.synthesize(np.zeros_like(f0), env, np.ones_like(ap), sr, 5.0)[:len(x)]
    w = np.pad(w, (0, len(x) - len(w)))
    w = sosfiltfilt(butter(2, 250, "hp", fs=sr, output="sos"), w)
    w *= np.sqrt(np.mean(x**2) / (np.mean(w**2) + 1e-12))
    return ((1 - keep_voice) * w + keep_voice * x).astype(np.float32)

def tremor(y, sr, depth=1.0, seed=0):
    """Shivering: irregular 6-9 Hz pitch and level wobble."""
    rng = np.random.default_rng(seed)
    n = len(y); t = np.arange(n) / sr
    rate = 7.2 + np.interp(t, np.arange(0, t[-1] + 0.5, 0.25),
                           rng.uniform(-1.3, 1.3, len(np.arange(0, t[-1] + 0.5, 0.25))))
    ph = 2 * np.pi * np.cumsum(rate) / sr
    dev = 0.018 * depth                      # peak pitch deviation (ratio)
    delay = dev / (2 * np.pi * 7.2) * sr * np.sin(ph)
    z = np.interp(np.arange(n) + delay, np.arange(n), y)
    return (z * (1 + 0.13 * depth * np.sin(ph + 1.1))).astype(np.float32)

def tempo(y, sr, factor):
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
        sf.write(a, y, sr, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-af", f"atempo={factor}",
                        "-c:a", "pcm_f32le", b], check=True)
        return sf.read(b, dtype="float32")[0]

def trim(y, sr, pad=0.06, db=-42):
    """Cut leading/trailing silence, leave `pad` seconds, fade the edges."""
    hop = int(sr * 0.005); win = int(sr * 0.02)
    rms = librosa.feature.rms(y=y, frame_length=win, hop_length=hop)[0]
    on = np.where(rms > max(rms.max() * 10 ** (db / 20), 1e-4))[0]
    if len(on):
        a = max(on[0] * hop - int(0.01 * sr), 0); b = min(on[-1] * hop + int(0.03 * sr), len(y))
        y = y[a:b]
    f = int(0.012 * sr)
    y = y.copy(); y[:f] *= np.linspace(0, 1, f) ** 2; y[-f:] *= np.linspace(1, 0, f) ** 2
    z = np.zeros(int(pad * sr), np.float32)
    return np.concatenate([z, y, z])

def lufs(y, sr):
    block = min(0.4, max(0.1, len(y) / sr * 0.5))
    return pyln.Meter(sr, block_size=block).integrated_loudness(y.astype(np.float64))

def limit(y, sr, ceil=0.89):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    g = np.minimum(1.0, ceil / (np.abs(y) + 1e-9))
    w = int(sr * 0.004)
    g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w)
    return (y * g).astype(np.float32)

def master(y, sr, target, out_sr=44100):
    y = y - np.mean(y)
    y = sosfiltfilt(butter(2, 55, "hp", fs=sr, output="sos"), y).astype(np.float32)
    y = librosa.resample(y, orig_sr=sr, target_sr=out_sr, res_type="soxr_vhq")
    y = trim(y, out_sr)
    for _ in range(3):
        y = limit(y * 10 ** ((target - lufs(y, out_sr)) / 20), out_sr)
    return y, out_sr

def save_ogg(path, y, sr):
    with tempfile.TemporaryDirectory() as d:
        a = os.path.join(d, "a.wav")
        sf.write(a, y, sr, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-ac", "1", "-ar", str(sr),
                        "-c:a", "libvorbis", "-q:a", "6", str(path)], check=True)
