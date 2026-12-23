"""Ambiences (circular = mathematically seamless) and house one-shots. Run: python amb.py [name ...]"""
import sys
from common import *

R = {}
def recipe(fn): R[fn.__name__] = fn; return fn

def amb(name, y, kaynak, lu=-30.0):
    y = chp(y, 28, 4)
    save('ortam', name, to_lufs(y, lu), True, kaynak)

def lg(f, fc, octw):
    """log-gaussian bump; fc may be an array over frames."""
    fc = np.atleast_1d(fc)
    return np.exp(-0.5 * (np.log2(np.maximum(f, 10)[:, None] / fc[None, :]) / octw) ** 2)

def curve(fr, cycles, seed, lo, hi, power=1.0):
    return smooth_lfo(len(fr), cycles, seed, lo, hi, power)

def wind(N, seed, gust_cyc=14, body=(260, 620), hiss=0.3, rumble=0.8, strength=1.0):
    out = []
    for ch in range(2):
        def shape(f, fr):
            g = curve(fr, gust_cyc, seed, 0.15, 1.0, 1.6)
            g2 = 0.75 * g + 0.25 * curve(fr, gust_cyc * 3, seed + 10 + ch, 0, 1)
            fc = body[0] * (body[1] / body[0]) ** g2
            tilt = 1 / np.sqrt(1 + (f / 250) ** 1.6)
            H = lg(f, fc, 0.9) * g2 * 1.0
            H += lg(f, fc * 2.6, 0.7) * (g2 ** 2) * 0.28
            H += lg(f, 3800 + 1500 * g, 0.8) * (g ** 2.5) * hiss * 0.22
            H += lg(f, 70, 1.0) * (0.3 + g) * rumble
            return (H + 0.04 * g2[None, :] * np.ones((len(f), 1))) * tilt[:, None] * strength
        out.append(shaped_noise(N, seed * 7 + ch, shape))
    y = np.stack(out, 1)
    return y / y.std()

def whistles(N, seed, freqs, q=0.035, cyc=9, sharp=5.0, glide=0.12):
    """Narrow howling resonances that swell and slide (wind through gaps)."""
    out = np.zeros((N, 2))
    for k, f0 in enumerate(freqs):
        def shape(f, fr, f0=f0, k=k):
            fc = f0 * 2 ** (curve(fr, cyc * 2, seed + k, -glide, glide) * 1.6)
            a = curve(fr, cyc, seed + 40 + k, 0, 1, sharp)
            return lg(f, fc, q) * a[None, :] + lg(f, fc * 2.01, q * 0.7) * a[None, :] * 0.18
        y = shaped_noise(N, seed * 11 + k, shape, 8192)
        y /= np.abs(y).max() + 1e-9
        pan = rng(seed + k).uniform(0.2, 0.8)
        out[:, 0] += y * np.cos(pan * np.pi / 2); out[:, 1] += y * np.sin(pan * np.pi / 2)
    return out / (out.std() + 1e-9)

def tile(N, src, seed, seg=(4.0, 8.0), ov=1.0, level=True):
    """Cover a circular buffer with random overlapping excerpts of a recording (stereo, decorrelated)."""
    r = rng(seed); out = np.zeros((N, 2)); o = n(ov)
    for ch in range(2):
        pos = 0; first = True
        while pos < N:
            L = min(n(r.uniform(*seg)), len(src) - 1)
            step = min(L - o, N - pos)
            if N - (pos + step) < n(seg[0]) - o: step = N - pos
            L = min(step + o, len(src) - 1)
            a = int(r.integers(0, len(src) - L))
            s = src[a:a + L].copy()
            if level: s /= (s.std() + 1e-9) ** 0.5 * (np.abs(src).std() + 1e-9) ** 0.5
            t = np.linspace(0, np.pi / 2, o)
            s[:o] *= np.sin(t); s[-o:] *= np.cos(t)
            cadd(out[:, ch], s, pos); pos += step
    return out / (out.std() + 1e-9)

def grains(N, seed, rate, dur, band, amp_curve=None):
    r = rng(seed); out = np.zeros((N, 2))
    for _ in range(int(rate * N / SR)):
        at = int(r.integers(0, N)); m = n(r.uniform(*dur))
        g = bp(r.standard_normal(m), *band) * np.exp(-np.arange(m) / (m / 4))
        a = r.pareto(2.5) * (amp_curve[at] if amp_curve is not None else 1)
        pan = r.uniform(0, 1)
        cadd(out[:, 0], g, at, a * np.cos(pan * np.pi / 2)); cadd(out[:, 1], g, at, a * np.sin(pan * np.pi / 2))
    return out / (out.std() + 1e-9)

def place(N, s, at, gain, pan=0.5):
    y = np.zeros((N, 2))
    cadd(y[:, 0], s, n(at), gain * np.cos(pan * np.pi / 2)); cadd(y[:, 1], s, n(at), gain * np.sin(pan * np.pi / 2))
    return y

def room_noise(N, seed, f):
    return np.stack([clp(rng(seed + c).standard_normal(N), f, 3) for c in range(2)], 1) / np.sqrt(f / (SR / 2))

# ---------------------------------------------------------------
@recipe
def ruzgar_dis_loop():
    N = n(75)
    y = wind(N, 3, 13, (240, 640), hiss=0.45, rumble=0.7)
    y += whistles(N, 5, [520, 780], q=0.06, cyc=8, sharp=4) * 0.16
    y += grains(N, 6, 45, (0.002, 0.012), (2500, 9000), smooth_lfo(N, 14, 3, 0, 1, 3)) * 0.05
    amb('ruzgar_dis_loop', y, 'sentez')

@recipe
def firtina_agir_loop():
    N = n(80)
    g = smooth_lfo(N, 22, 21, 0, 1, 2)
    y = wind(N, 21, 22, (300, 950), hiss=1.1, rumble=1.3)
    y += wind(N, 22, 31, (150, 420), hiss=0.0, rumble=1.0) * 0.6
    y += whistles(N, 23, [430, 610, 890, 1240], q=0.045, cyc=12, sharp=4) * 0.3
    y += grains(N, 24, 260, (0.002, 0.01), (2000, 9000), 0.15 + g) * 0.12
    y *= (0.72 + 0.5 * g)[:, None]
    y = np.tanh(y / 3.5) * 3.5
    amb('firtina_agir_loop', y, 'sentez', -28)

@recipe
def ruzgar_ic_loop():
    N = n(84)
    outside = clp(wind(N, 31, 12, (170, 420), hiss=0.0, rumble=0.9), 480, 3)
    y = outside / outside.std()
    y += whistles(N, 33, [388, 517, 734, 1030], q=0.022, cyc=7, sharp=7, glide=0.09) * 0.2
    y += whistles(N, 35, [146, 221], q=0.05, cyc=6, sharp=4, glide=0.16) * 0.28   # moans
    r = rng(36)
    for k, (i, at) in enumerate([('422865', 9.0), ('422866', 33.0), ('422864', 52.0), ('422863', 70.5)]):
        w = load(i); w = pitch(hp(denoise(w, 14), 200), r.uniform(-4, -1))
        y += place(N, fade(nz(w), 1.2, 1.8), at + r.uniform(-1, 1), 0.9, r.uniform(0.15, 0.85))
    pane = trim(load('182898')); pane = hp(pane, 90)
    for at, pan in [(17.3, 0.8), (44.9, 0.15), (63.2, 0.7)]:
        y += place(N, fade(nz(pane), 0.8, 1.5), at, 0.55, pan)
    y += grains(N, 37, 6, (0.002, 0.01), (1500, 6000), smooth_lfo(N, 12, 31, 0, 1, 4)) * 0.06  # snow on glass
    y += room_noise(N, 38, 220) * 0.12
    ir = make_ir(0.7, 39, hf=3500, pre=0.012)
    y = reverb(y, ir, 0.22, circular=True)
    amb('ruzgar_ic_loop', y, 'karisik')

@recipe
def soba_loop():
    N = n(62)
    y = np.zeros((N, 2))
    for i, g, s in [('394754', 0.55, 41), ('370938', 1.0, 42), ('418274', 0.75, 43), ('203173', 0.35, 44)]:
        x = hp(load(i), 70)
        x = np.tanh(x / (6 * x.std())) * 6 * x.std()   # tame single loud pops
        y += tile(N, x, s, (5, 11), 1.2) * g
    y /= y.std()
    roar = room_noise(N, 45, 260) * smooth_lfo(N, 26, 46, 0.5, 1.2)[:, None]
    y += roar * 0.45
    y = peq(y, 700, 3, 0.8)            # iron stove body
    y = clp(y, 7500, 2)
    amb('soba_loop', y, 'karisik', -30)

@recipe
def kiler_loop():
    N = n(66)
    vent = lp(load('362429'), 700); vent = hp(vent, 50)
    y = tile(N, vent, 51, (6, 12), 2.0) * 0.6
    y += room_noise(N, 52, 140) * 0.45 * smooth_lfo(N, 7, 53, 0.6, 1.2)[:, None]
    w = clp(wind(N, 54, 9, (150, 330), hiss=0, rumble=0.3), 320, 3); y += w / w.std() * 0.3
    drips = hits(load('388507'), 0.5, -24, 0.08, 0.1); r = rng(55)
    d = np.zeros((N, 2)); t = 2.0
    while t < 64:
        d += place(N, nz(pitch(drips[int(r.integers(len(drips)))], r.uniform(-4, 3))), t, r.uniform(0.25, 1.0) * 1.6, r.uniform(0.1, 0.9))
        t += r.uniform(1.4, 6.5)
    y += reverb(d, make_ir(1.6, 56, hf=4200), 0.55, circular=True) * 1.6
    for at in [11.4, 29.0, 47.7]:  # tiny settling ticks
        y += place(N, grains(n(0.4), int(at), 20, (0.004, 0.02), (500, 2500))[:, 0], at, 0.06, r.uniform(0.2, 0.8))
    amb('kiler_loop', y, 'karisik', -31)

@recipe
def tunel_loop():
    N = n(72)
    cave = hp(denoise(load('392668'), 10), 300)
    y = reverb(tile(N, cave, 61, (6, 10), 2.0, level=False), make_ir(3.0, 62, hf=3200, pre=0.04), 0.4, circular=True)
    y = y / y.std() * 0.45
    y += room_noise(N, 63, 95) * 0.8 * smooth_lfo(N, 9, 64, 0.5, 1.25)[:, None]
    y += whistles(N, 65, [97, 131, 196], q=0.04, cyc=6, sharp=3, glide=0.07) * 0.4
    y += whistles(N, 66, [463, 587], q=0.018, cyc=5, sharp=9) * 0.07
    a = wind(N, 67, 8, (220, 380), hiss=0, rumble=0) ; y += reverb(a, make_ir(2.4, 68, hf=2000), 0.6, circular=True) / a.std() * 0.22
    amb('tunel_loop', y, 'karisik', -31)

@recipe
def ahir_loop():
    N = n(70)
    y = wind(N, 71, 15, (220, 700), hiss=0.12, rumble=0.5)
    y = clp(y, 2600, 2); y /= y.std()
    y += whistles(N, 73, [342, 655, 912], q=0.025, cyc=8, sharp=6) * 0.18
    r = rng(74)
    chair = trim(load('159645')); ev = hits(chair, 1.4, -24, 0.2, 0.2)
    board = hits(load('164494'), 0.9, -30, 0.05)
    cr = np.zeros((N, 2))
    for k, at in enumerate([6.1, 15.8, 22.4, 36.9, 41.2, 55.6, 63.3]):
        s = ev[int(r.integers(len(ev)))] if k % 2 == 0 else board[int(r.integers(len(board)))]
        cr += place(N, fade(nz(lp(pitch(s, r.uniform(-11, -6)), 2200)), 0.15, 0.4), at + r.uniform(-1, 1), r.uniform(0.35, 0.9), r.uniform(0.1, 0.9))
    y += reverb(cr, make_ir(1.1, 75, hf=3800), 0.4, circular=True) * 1.1
    straw = hits(load('426815'), 1.5, -20, 0.2)
    for at in [19.0, 48.5]:
        y += place(N, fade(nz(lp(straw[0], 4000)), 0.3, 0.5), at, 0.22, r.uniform(0.2, 0.8))
    amb('ahir_loop', y, 'karisik')

@recipe
def orman_gece_loop():
    N = n(88)
    out = []
    for ch in range(2):
        def shape(f, fr):
            g = curve(fr, 11, 81, 0.2, 1.0, 1.7)
            g2 = 0.7 * g + 0.3 * curve(fr, 40, 82 + ch, 0, 1)
            return (lg(f, 2100 + 900 * g2, 1.1) * g2 * 0.16 + lg(f, 380, 1.0) * g2 * 0.35 + lg(f, 80, 1.2) * 0.5) * (1 / np.sqrt(1 + (f / 500) ** 1.4))[:, None]
        out.append(shaped_noise(N, 83 + ch, shape))
    y = np.stack(out, 1); y /= y.std()
    r = rng(85)
    cracks = [trim(load('144890'))[:n(0.5)], trim(load('354095'))[:n(0.5)], hits(load('183453'), 0.5, -20, 0.05)[0]]
    d = np.zeros((N, 2))
    for k, at in enumerate([12.7, 38.2, 51.9, 74.4]):
        d += place(N, nz(lp(pitch(cracks[k % 3], r.uniform(-5, -2)), 2600)), at, r.uniform(0.5, 1.0), r.uniform(0.05, 0.95))
    owl = fade(nz(lp(trim(load('398734')), 1400)), 0.3, 0.6)
    d += place(N, owl, 63.0, 0.55, 0.82)
    y += reverb(d, make_ir(2.6, 86, hf=2600, pre=0.08), 0.6, circular=True) * 2.0
    amb('orman_gece_loop', y, 'karisik', -33)

# --------------------------- one shots ---------------------------
def shot(name, y, kaynak, peak, folder='ortam'):
    save(folder, name, norm(trim(y, -52, 0.02, 0.2) if y.ndim == 1 else y, peak), False, kaynak)

def dry_room(x, sec, seed, wet, hf=3000):
    ir = make_ir(sec, seed, hf=hf, pre=0.01, stereo=False)
    y = fftconvolve(x, ir); d = np.zeros(len(y)); d[:len(x)] = x
    return d * (1 - wet) + nz(y) * wet * np.abs(x).max()

@recipe
def ev_gicirti():
    st = sorted(hits(load('265754'), 1.0, -26, 0.15, 0.3), key=len)
    ch = hits(load('159645'), 1.6, -24, 0.2, 0.2)
    fl = hits(load('164494'), 1.1, -30, 0.1, 0.3)
    specs = [
        ('164494', lambda: pitch(max(fl, key=len), -7), 2200),
        ('159645', lambda: pitch(ch[0], -10), 2600),
        ('107117', lambda: pitch(trim(load('107117'))[:n(2.0)], -11), 2400),
        ('265754', lambda: pitch(st[-1], -8), 2000),
        ('159645', lambda: pitch(ch[len(ch) // 2], -13), 1800),
        ('389698', lambda: stretch(pitch(trim(load('389698'))[:n(1.6)], -9), 1.3), 2200),
        ('265754', lambda: np.concatenate([pitch(st[-2], -5), np.zeros(n(0.35)), pitch(st[-3], -9)]), 2400),
        ('400328', lambda: stretch(pitch(trim(load('400328')), -12), 1.2), 1700),
    ]
    for k, (src, fn, cut_f) in enumerate(specs):
        load(src)
        x = fade(nz(lp(hp(fn(), 60), cut_f * 1.6, 2)), 0.08, 0.35)
        x = mix((x, 0, 1.0), (bp(rng(300 + k).standard_normal(n(0.05)), 200, 1200) * np.exp(-np.arange(n(0.05)) / n(0.01)), len(x) / SR * 0.6, 0.12))
        shot(f'ev_gicirti_{k+1}', dry_room(x, 0.9, 310 + k, 0.3, cut_f), 'kayit', -6)

@recipe
def ust_kat_adim():
    st = hits(load('405112'), 0.55, -26, 0.15); bd = hits(load('164494'), 1.0, -30, 0.05)
    plans = [[0, .9, 1.85, 2.75], [0, 1.2, 2.3, 3.6, 4.6], [0, .75, 1.5, 3.1, 3.55], [0, 1.6, 3.4]]
    for k, times in enumerate(plans):
        load('405112'); load('164494'); load('159645')
        r = rng(320 + k); parts = []
        for j, t in enumerate(times):
            g = r.uniform(0.7, 1.0) * (1 if j % 2 == 0 else 0.8)
            parts.append((fade(nz(lp(pitch(st[(j + k) % len(st)], -8), 650, 3)), 0.004, 0.2), t + 0.05, g))
            parts.append((thump(78 + r.uniform(-8, 8), 42, 0.3, 330 + j, 0.8), t + 0.055, g * 0.8))
            if j % 2 == 1 or k == 3:
                c = fade(nz(lp(pitch(bd[(j + k) % len(bd)], -8), 1100, 2)), 0.1, 0.3)
                parts.append((c, t + 0.15, 0.3))
        y = mix(*parts)
        y = peq(peq(y, 110, 4, 1.2), 240, 3, 2.0)
        shot(f'ust_kat_adim_{k+1}', dry_room(y, 0.8, 340 + k, 0.35, 900), 'karisik', -5)

def thump(f0, f1, dur, seed, noise):
    from sfx import thump as t
    return t(f0, f1, dur, seed, noise)

@recipe
def uzak_ugultu():
    for k, (L, f0) in enumerate([(9.0, 58), (11.0, 73), (8.0, 46)]):
        N = n(L); t = np.arange(N) / SR
        env = np.sin(np.pi * np.clip(t / L, 0, 1)) ** 1.6
        glide = 1 + [-0.10, 0.12, -0.18][k] * np.sin(np.pi * t / L) + 0.008 * np.sin(2 * np.pi * 0.7 * t)
        ph = 2 * np.pi * np.cumsum(f0 * glide) / SR
        tone = sum(np.sin(ph * m * d + m) / m ** 1.3 for m in (1, 2, 3, 4, 5) for d in (1.0, 1.006))
        src = {0: ('398430', -14), 1: ('398430', -9), 2: ('410343', -12)}[k]
        howl = pitch(trim(load(src[0])), src[1])
        howl = lp(howl, 700)[:N]; howl = fade(nz(howl), 1.0, 2.0)
        gr = load(None, path=DATA + '/vsco/P1__varMetal__Gong__gong_roll_long_f.wav')
        gr = lp(pitch(gr, -12), 300); gr = fade(nz(gr[:N]), 1.5, 2.0)
        y = nz(tone) * 0.5 * env
        y[:len(howl)] += howl * 0.45
        y[:len(gr)] += gr * 0.35 * env[:len(gr)]
        y += nz(lp(rng(350 + k).standard_normal(N), 130, 3)) * 0.4 * env
        s = reverb(y, make_ir(3.5, 360 + k, hf=1500, pre=0.09), 0.6)
        s = fade(chp(s, 28), 0.3, 2.0)
        save('ortam', f'uzak_ugultu_{k+1}', norm(s, -8), False, 'karisik')

if __name__ == '__main__':
    for name, fn in R.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        USED.clear(); print(name, flush=True); fn()
