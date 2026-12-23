"""Player, creature and dog sounds. Run: python voice.py [group ...]"""
import sys
from common import *
from sfx import recipe as _r, out, thump, room, pick

R = {}
def recipe(fn): R[fn.__name__] = fn; return fn

def quiet_points(x):
    e = envelope(x); q = np.where(e < np.percentile(e, 12))[0] * 220
    return q / SR

def quiet_loop(x, a, b, xf=0.12):
    """Cut [a,b] snapped to the quietest instants nearby, then short crossfade."""
    e = envelope(x)
    def snap(t):
        i = int(t * SR / 220); lo = max(0, i - 80); hi = min(len(e), i + 80)
        return (lo + int(np.argmin(e[lo:hi]))) * 220 / SR
    a, b = snap(a), snap(b)
    return xloop(x[n(a):n(b) + n(xf)], xf)

# ---------------- player (adult man) ----------------
@recipe
def oyuncu():
    x = hp(lp(load('345464'), 9000), 90)
    y = quiet_loop(pitch(x, -2), 0.3, len(pitch(x, -2)) / SR - 0.35)
    save('efekt', 'oyuncu_nefes_yorgun_loop', norm(y, -6), True, 'kayit')
    x = hp(denoise(load('434548'), 10), 90); x = pitch(x, -1)
    y = quiet_loop(x, 0.2, len(x) / SR - 0.4)
    save('efekt', 'oyuncu_nefes_korku_loop', norm(y, -7), True, 'kayit')
    # hold: one sharp inhale, cut dead, tiny lip/throat closure
    a = trim(load('65620'), -34)
    y = mix((fade(nz(pitch(a, -1))[:n(0.9)], 0.02, 0.09), 0, 1.0), (lp(thump(190, 120, 0.05, 30, 1.0), 900), 0.9, 0.12))
    out('oyuncu_nefes_tut', hp(y, 80), peak=-5)
    x = load('389998'); ev = events(x, -30, 0.25)
    out('oyuncu_nefes_birak', fade(hp(pitch(x[max(0, n(ev[0][0] - 0.03)):n(min(ev[0][1], ev[0][0] + 2.4))], -1), 80), 0.02, 0.5), peak=-5)
    for k, (i, semi, L) in enumerate([('344415', 0, 1.0), ('318077', -1, 1.1), ('414213', -2, 1.0)]):
        out(f'oyuncu_irkilme_{k+1}', fade(hp(trim(pitch(load(i), semi), -36)[:n(L)], 80), 0.004, 0.15))
    g = hits(load('427972'), 0.9, -20, 0.2, 0.15)
    out('oyuncu_aci_1', hp(pitch(g[1], -1), 80))
    a = hits(load('399626'), 1.6, -24, 0.3, 0.2)
    out('oyuncu_aci_2', hp(pitch(max(a, key=len), -1), 80))

def beat(f0, f1, dur, seed):
    t = np.arange(n(dur)) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 28)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 26) * np.minimum(1, t / 0.008)
    y += 0.35 * lp(rng(seed).standard_normal(len(t)), 160) * 6 * np.exp(-t * 35) * np.minimum(1, t / 0.008)
    return y

@recipe
def kalp():
    for name, bpm, beats, gap, peak in [('kalp_yavas_loop', 64, 8, 0.33, -6), ('kalp_hizli_loop', 126, 16, 0.22, -4)]:
        period = n(60 / bpm); y = np.zeros(period * beats); r = rng(bpm)
        for k in range(beats):
            t = k * period + n(0.03) + int(r.normal(0, 0.006) * SR)
            g = r.uniform(0.88, 1.0)
            cadd(y, beat(92, 46, 0.22, k), t, g)
            cadd(y, beat(118, 62, 0.16, k + 99), t + n(gap), g * 0.66)
        y = np.tanh(2.0 * nz(y))  # harmonics so it survives laptop speakers
        y = clp(y, 420, 2)
        save('efekt', name, norm(y, peak), True, 'sentez')

# ---------------- creature ----------------
def varispeed(x, curve):
    """curve: semitone offsets spread over the output -> gliding pitch."""
    r = 2 ** (np.interp(np.linspace(0, 1, len(x)), np.linspace(0, 1, len(curve)), curve) / 12)
    idx = np.cumsum(r); idx = idx[idx < len(x) - 1]
    return np.interp(idx, np.arange(len(x)), x)

def clicks(dur, seed, rate0=34, rate1=12, formants=(420, 1150, 2400)):
    """Wet throat clicking: irregular glottal pulses through mouth resonances."""
    r = rng(seed); N = n(dur); p = np.zeros(N); t = 0.0
    while t < dur:
        i = n(t)
        if i < N: p[i] = r.uniform(0.4, 1.0)
        rate = rate0 + (rate1 - rate0) * t / dur
        t += r.uniform(0.7, 1.45) / rate
    y = sum(bp(p, f * 0.85, f * 1.18) * g for f, g in zip(formants, (1.0, 0.7, 0.3)))
    return nz(y) * np.sin(np.linspace(0.05, np.pi, N)) ** 0.6

def part(i, semi=0, L=None, thr=-30, off=0.0):
    x = trim(load(i), thr)
    x = x[n(off):]
    x = pitch(x, semi)
    return nz(x if L is None else fade(x[:n(L)], 0.02, min(0.3, L / 3)))

@recipe
def nefes():
    src = hp(denoise(load('426229'), 12), 70)
    ev = [e for e in events(src, -22, 0.12) if e[1] - e[0] > 0.5]
    br = [fade(nz(src[n(a):n(b + 0.08)]), 0.09, 0.2) for a, b in ev]
    under = trim(load('185069'), -30); wet_ = hp(load('388507'), 150)
    r = rng(100); plan = []; t = 0.0; k = 0
    while t < 16.0:                      # irregular sequence; loop length = end of the last breath
        s = pitch(br[int(r.integers(len(br)))], -5 + r.uniform(-2.5, 1.0))
        plan.append((t, s, r.uniform(0.55, 1.0)))
        t += len(s) / SR + r.uniform(-0.12, 0.3); k += 1
    N = n(t); y = np.zeros(N); envl = np.zeros(N)
    for k, (t, s, g) in enumerate(plan):
        cadd(y, s, n(t), g)
        cadd(envl, clp(np.abs(s), 5, 2), n(t), g)
        if k % 3 == 1:
            cadd(y, clicks(r.uniform(0.5, 0.9), 101 + k, 24, 9), n(t + len(s) / SR * 0.7), 0.2)
    envl = nz(np.clip(envl, 0, None))
    low = clp(np.resize(pitch(under, -7), N), 500); gur = np.resize(pitch(wet_, -9), N)
    y = nz(y) + clp(rng(102).standard_normal(N), 260, 3) * 0.05 + nz(low) * (0.04 + 0.2 * envl) + nz(gur) * 0.2 * envl
    save('efekt', 'yaratik_nefes_loop', norm(np.tanh(1.3 * nz(y)), -6), True, 'karisik')

@recipe
def yadim():
    st = hits(load('369638'), 0.3, -22, 0.08, 0.08) + hits(load('403600'), 0.4, -22, 0.08, 0.08)
    st = sorted(st, key=lambda s: -np.abs(s).max())[:14]
    boards = hits(load('164494'), 0.9, -30, 0.05)
    for k in range(6):
        load('369638'); load('403600')
        r = rng(110 + k)
        s = nz(pitch(st[(k * 2 + 1) % len(st)], -5 - (k % 3)))[:n(0.35)]
        parts = [(fade(s, 0.002, 0.1), 0.02, 0.9), (thump(105 - 6 * k, 38, 0.3, 120 + k, 0.5), 0.022, 0.85)]
        for j in range(3 + k % 2):  # nails hit and drag
            m = n(r.uniform(0.006, 0.014)); c = bp(r.standard_normal(m), 2200 + 300 * j, 6500) * np.exp(-np.arange(m) / (m / 4))
            parts.append((nz(c), 0.005 + r.uniform(0, 0.09), r.uniform(0.14, 0.3)))
        drag = bp(r.standard_normal(n(0.12)), 1800, 5200) * np.abs(lp(r.standard_normal(n(0.12)), 90, 2)) * 12
        parts.append((fade(nz(drag), 0.02, 0.05), 0.13, 0.1 if k % 2 else 0.04))
        if k in (1, 4):
            load('164494')
            parts.append((fade(nz(pitch(boards[k % len(boards)], -4))[:n(0.5)], 0.03, 0.2), 0.05, 0.3))
        out(f'yaratik_adim_{k+1}', room(mix(*parts), 0.25, 0.1, 130 + k), 'karisik', peak=-2.5)

@recipe
def hirilti():
    specs = [
        [('410343', -3, 0, 1.0), ('395921', -10, 0, 0.55), ('185069', -4, 0.1, 0.4)],
        [('253945', -7, 0, 0.8), ('337167', -8, 0.1, 0.8)],
        [('377337', -8, 0, 0.7), ('185069', -9, 0, 0.8)],
        [('395921', -13, 0, 1.0), ('261336', -5, 0.3, 0.7), ('426229', -9, 0, 0.5)],
    ]
    Ls = [3.0, 2.6, 3.6, 2.2]
    for k, sp in enumerate(specs):
        parts = []
        for i, semi, at, g in sp:
            x = part(i, semi, None, -26)
            if i == '337167': x = x[n(3.6):]
            parts.append((fade(x[:n(Ls[k])], 0.12, 0.6), at, g))
        parts.append((clicks(Ls[k] * 0.8, 140 + k, 40, 22, (260, 700, 1600)), 0.1, 0.18))
        y = mix(*parts)
        out(f'yaratik_hirilti_{k+1}', room(np.tanh(1.6 * nz(hp(y, 45))), 0.4, 0.14, 141 + k), 'karisik')

@recipe
def ciglik():
    specs = [
        # (id, semitones, delay, gain, glide)
        [('222545', -4, 0.00, 0.8, (-2, 0, 0, -3)), ('169628', -2, 0.02, 0.9, (0, 1, -1, -5)), ('395736', -7, 0.05, 0.8, (0, 0)), ('384213', 2, 0.04, 0.5, (0, 2, -2)), ('410343', 0, 0.0, 0.5, (0, 0))],
        [('104035', -3, 0.00, 0.9, (-5, 1, 0, -2)), ('241592', -5, 0.03, 1.0, (0, 0, -4)), ('110141', -1, 0.00, 0.6, (0, 0)), ('219665', -9, 0.08, 0.7, (1, -1, -6)), ('377337', -2, 0.0, 0.45, (0, 0))],
        [('169810', -6, 0.00, 1.0, (-3, 0, 2, -1)), ('104030', -8, 0.00, 0.9, (0, 0)), ('222545', 1, 0.12, 0.45, (3, 0, -7)), ('169628', -10, 0.0, 0.8, (0, -3)), ('315828', -4, 0.3, 0.6, (0, 0))],
    ]
    for k, sp in enumerate(specs):
        Ld = [2.6, 3.0, 3.3][k]
        parts = []
        for j, (i, semi, at, g, glide) in enumerate(sp):
            x = part(i, semi, None, -30)
            x = varispeed(x, glide)[:n(Ld - j * 0.11)]
            # roughness: each voice flutters at its own rate (torn vocal folds)
            t = np.arange(len(x)) / SR
            x = x * (1 - 0.35 * (0.5 + 0.5 * np.sin(2 * np.pi * (31 + 9 * j) * t + 3 * np.sin(2 * np.pi * 3.1 * t))))
            parts.append((fade(x / (np.sqrt(np.mean(x[np.abs(x) > 0.05 * np.abs(x).max()] ** 2)) + 1e-9) * 0.2, 0.015 + 0.01 * j, 0.5), at, g))
        y = mix(*parts)
        y = np.tanh(2.6 * nz(hp(y, 110)))
        y = peq(y, 2900, 3, 1.2)
        y = mix((y, 0.0, 1.0), (zapsnap(k), 0.0, 0.25))
        out(f'yaratik_ciglik_{k+1}', room(y, 0.7, 0.2, 150 + k), 'karisik', peak=-1.5)

def zapsnap(k):
    return bp(rng(160 + k).standard_normal(n(0.12)), 900, 6000) * np.exp(-np.arange(n(0.12)) / n(0.025))

@recipe
def merak():
    a = part('261336', -4)
    y = mix((clicks(0.9, 170, 9, 36), 0, 0.8), (varispeed(a, (-3, -2, 5))[:n(0.9)], 0.75, 0.75))
    out('yaratik_merak_1', room(y, 0.35, 0.12, 171), 'karisik', peak=-4)
    b = part('426229', -4, None, -26)
    ev = events(load('426229'), -22, 0.15)
    seg = pitch(load('426229')[n(ev[1][0]):n(ev[1][1])], -4)
    y = mix((fade(nz(varispeed(seg, (-2, 0, 6))), 0.05, 0.15), 0, 0.8), (clicks(0.6, 172, 40, 14, (600, 1500, 3000)), 0.9, 0.7), (varispeed(part('261336', 0), (0, 3))[:n(0.35)], 1.55, 0.35))
    out('yaratik_merak_2', room(y, 0.35, 0.12, 173), 'karisik', peak=-4)
    c = part('146968', -3, None, -20); d = part('410343', -5, None, -22)
    y = mix((clicks(1.6, 174, 24, 7, (330, 900, 2000)), 0, 0.8), (fade(varispeed(d[:n(1.1)], (-4, 2)), 0.2, 0.3), 0.5, 0.45), (fade(c[:n(1.0)], 0.2, 0.3), 1.0, 0.35))
    out('yaratik_merak_3', room(y, 0.35, 0.12, 175), 'karisik', peak=-4)

@recipe
def kemik():
    a = hits(load('249811'), 0.6, -22, 0.1, 0.12, minpk=0.08)
    k_ = trim(load('269117'), -36)
    egg = trim(load('395423'), -36); br = trim(load('354095'), -34)
    specs = [
        [(a[0], -5, 0, 1.0), (egg, -6, 0.07, 0.7)],
        [(k_[:n(0.9)], -4, 0, 1.0), (a[1 % len(a)], -8, 0.45, 0.6)],
        [(a[2 % len(a)], -7, 0, 0.9), (a[3 % len(a)], -5, 0.22, 1.0), (br[:n(0.5)], -6, 0.21, 0.35)],
        [(k_[n(0.55):], -6, 0, 1.0), (egg, -10, 0.6, 0.8)],
        [(br, -5, 0, 0.7), (egg, -3, 0.05, 0.8), (a[-1], -9, 0.3, 1.0), (k_[:n(0.5)], 3, 0.55, 0.7)],
    ]
    for k, sp in enumerate(specs):
        load('249811'); load('269117'); load('395423'); load('354095')
        parts = [(fade(nz(pitch(s, semi)), 0.001, 0.08), at, g) for s, semi, at, g in sp]
        parts.append((thump(170, 90, 0.08, 180 + k, 1.2), 0.0, 0.25))
        out(f'yaratik_kemik_{k+1}', room(mix(*parts), 0.25, 0.1, 181 + k), 'karisik')

def whisper_layer(i, semi, start, dur, rev=False):
    x = load(i)
    x = trim(x, -30)
    x = hp(denoise(x, 10), 250)
    x = pitch(x, semi)
    a = n(start) % max(1, len(x) - n(dur))
    s = x[a:a + n(dur)]
    if rev: s = s[::-1]
    return fade(nz(s), 0.35, 0.6)

@recipe
def fisilti():
    specs = [
        (3.6, [('193808', -2, 1.0, 0, 1.0, False), ('193812', -6, 0.5, 0.2, 0.7, True), ('429331', -3, 0, 0.5, 0.6, True)]),
        (3.0, [('193815', 0, 4.0, 0, 0.9, True), ('271634', -5, 1.0, 0.1, 0.8, True), ('193808', -8, 6.0, 0.0, 0.6, False)]),
        (4.2, [('264051', -4, 1.5, 0, 0.8, True), ('193812', 2, 3.0, 0.3, 0.8, False), ('343094', -7, 1.0, 0.6, 0.7, True), ('193815', -4, 9.0, 0, 0.5, False)]),
        (2.6, [('120654', -3, 0, 0, 0.9, True), ('120662', -6, 0, 0.35, 0.9, True), ('193808', 1, 9.0, 0.0, 0.7, True), ('120663', 0, 0, 0.9, 0.6, False)]),
    ]
    for k, (L, sp) in enumerate(specs):
        parts = [(whisper_layer(i, semi, st, L - at, rv), at, g) for i, semi, st, at, g, rv in sp]
        parts.append((fade(nz(lp(pitch(trim(load('426229'), -26), -6)[:n(L)], 900)), 0.5, 0.8), 0, 0.2))
        y = mix(*parts)
        out(f'yaratik_fisilti_{k+1}', room(peq(y, 5500, -3), 0.5, 0.18, 190 + k), 'kayit', peak=-4)

@recipe
def yakala():
    y = mix((thump(120, 34, 0.9, 200, 0.6), 0.0, 1.0),
            (nz(pitch(trim(load('381656')[n(3.0):n(6.0)], -30), -2))[:n(0.7)], 0, 0.5),
            (varispeed(part('222545', -5), (3, 0, -4))[:n(2.0)], 0.03, 0.75),
            (part('169628', -6, 2.3), 0.05, 0.8),
            (part('395921', -12, 2.6), 0.1, 0.8),
            (part('241591', 1, 1.2, -30), 0.0, 0.5),
            (part('249811', -6, 1.6), 0.45, 0.6))
    y = np.tanh(2.4 * nz(hp(y, 35)))
    out('yaratik_yakala', room(fade(y, 0.002, 0.4), 0.6, 0.18, 201), 'karisik', peak=-1.0)

# ---------------- dog (Karabas, a big shepherd) ----------------
def barkset(): 
    return hits(load('418156'), 0.7, -26, 0.07, 0.12)

@recipe
def havla():
    h = barkset()
    big = sorted(h, key=lambda s: -np.abs(s).max())
    extra = [trim(load('413544')), trim(load('420448'), -36)]
    seqs = [
        [(big[0], 0, 0)],
        [(big[1], 0, 0), (big[2], 0, 0.38)],
        [(big[3], -0.7, 0), (big[4], 0, 0.30), (big[5], -0.4, 0.66)],
        [(extra[0][:n(0.5)], -4, 0)],
        [(extra[1], -4, 0), (big[6], 0.5, 0.42)],
    ]
    for k, sq in enumerate(seqs):
        load('418156')
        if k >= 3: load('413544' if k == 3 else '420448')
        y = mix(*[(nz(pitch(s, semi - 1)), at, 1.0 - 0.08 * j) for j, (s, semi, at) in enumerate(sq)])
        out(f'kopek_havla_{k+1}', room(y, 0.25, 0.08, 210 + k))

@recipe
def uzak():
    h = barkset()
    for k, sq in enumerate([[(0, 0), (1, 0.45), (2, 1.5)], [(5, 0), (6, 0.34), (7, 0.7), (3, 1.9)], [(9, 0), (10, 1.1)]]):
        load('418156')
        y = mix(*[(nz(pitch(h[i % len(h)], -1.5)), at, 1.0) for i, at in sq])
        if k == 2:
            load('155315'); how = nz(pitch(trim(load('155315'), -30), -4))
            y = mix((y, 0, 0.7), (fade(how, 0.1, 0.5), 2.0, 0.8))
        y = lp(hp(y, 180), 1500 - 200 * k, 3)
        ir = make_ir(2.2 + 0.4 * k, 220 + k, hf=2200, pre=0.07, stereo=False)
        wet = fftconvolve(y, ir)
        d = np.zeros(len(wet)); d[:len(y)] = y
        # slap off the mountainside
        echo = np.zeros(len(wet)); e = n(0.31 + 0.07 * k); echo[e:e + len(y)] = lp(y, 900)
        out(f'kopek_uzak_{k+1}', trim(nz(d) * 0.5 + nz(wet) * 0.55 + nz(echo) * 0.25, -48, 0.02, 0.2), 'kayit', peak=-6)

@recipe
def inle():
    a = load('276085'); ev = events(a, -26, 0.15)
    out('kopek_inle_1', fade(hp(pitch(a[n(ev[-1][0] - 0.02):n(ev[-1][1] + 0.1)], -2), 120), 0.01, 0.1), peak=-4)
    b = load('118967'); h = hits(b, 0.8, -16, 0.2, 0.15)
    out('kopek_inle_2', hp(pitch(mix((h[-2], 0, 1), (h[-1], len(h[-2]) / SR + 0.15, 0.9)), -3), 120), peak=-4)
    out('kopek_inle_3', fade(hp(pitch(trim(load('155322'), -34), -3), 120), 0.02, 0.2), peak=-4)

@recipe
def hirla():
    x = pitch(load('337167'), -2)
    out('kopek_hirla_1', fade(hp(x[n(3.3):n(6.0)], 60), 0.12, 0.3))
    y = pitch(load('395921'), -3)
    out('kopek_hirla_2', fade(hp(y[n(5.6):n(8.4)], 60), 0.1, 0.35))

if __name__ == '__main__':
    for name, fn in R.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        USED.clear(); print(name, flush=True); fn()
