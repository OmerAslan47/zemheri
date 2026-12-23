"""All effects in ses/efekt. Run: python sfx.py [prefix ...]"""
import sys
from common import *

R = {}
def recipe(fn): R[fn.__name__] = fn; return fn
def out(name, x, kaynak='kayit', loop=False, peak=-3.0):
    if not loop and 'fisilti' not in name:      # no dead air before a one-shot: keep gameplay sync tight
        i = int(np.argmax(np.abs(x) > 0.07 * np.abs(x).max()))
        x = fade(x[max(0, i - n(0.012)):], 0.006, 0.01)
    save('efekt', name, norm(x, peak), loop, kaynak)

def room(x, size=0.25, wet=0.12, seed=3):
    """Very short early reflections only (positional effects stay essentially dry)."""
    ir = make_ir(size, seed, hf=5000, pre=0.004, stereo=False)
    y = fftconvolve(x, ir)
    d = np.zeros(len(y)); d[:len(x)] = x
    return d * (1 - wet) + nz(y) * np.abs(x).max() * wet

def pick(lst, k): 
    """k items spread across the list."""
    idx = np.linspace(0, len(lst) - 1, k).round().astype(int)
    return [lst[i] for i in idx]

def footfalls(x, count, length, spacing, pre=0.04):
    """`count` distinct footfalls of fixed length, picked at the loudest envelope peaks."""
    from scipy.signal import find_peaks
    e = np.convolve(envelope(x), np.ones(12) / 12, 'same')
    pk, pr = find_peaks(e, distance=int(spacing * SR / 220), height=e.max() * 0.12)
    best = sorted(pk[np.argsort(pr['peak_heights'])[::-1]][:count])
    assert len(best) == count, (len(best), count)
    out_ = []
    for p in best:
        a = p * 220
        while a > 0 and e[a // 220] > e[p] * 0.12 and p * 220 - a < n(0.2): a -= 220
        a = max(0, a - n(pre))
        out_.append(fade(x[a:a + n(length)], 0.008, 0.1))
    return out_

def before_peak(x, lead):
    """Start `lead` seconds before the loudest instant."""
    e = np.convolve(x * x, np.ones(441) / 441, 'same')
    return fade(x[max(0, int(np.argmax(e)) - n(lead)):], 0.04 if lead > 0.2 else 0.004, 0.05)

def thump(f0, f1, dur, seed=0, noise=0.3):
    t = np.arange(n(dur)) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 30)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5 / dur)
    y += noise * lp(rng(seed).standard_normal(len(t)), 500) * np.exp(-t * 12 / dur)
    return fade(nz(y), 0.002, 0.03)

# ---------------- footsteps ----------------
@recipe
def adim():
    # wood: leather boot on wooden floor, a board creak under some steps
    st = hits(load('405112'), 0.55, -26, 0.15)
    creak = hits(load('164494'), 0.7, -30, 0.05)
    for k, s in enumerate(pick(st, 6)):
        y = mix((nz(hp(s, 45)), 0, 1.0), (nz(peq(s, 130, 5)), 0, 0.3))
        if k in (1, 3, 4):
            c = pitch(creak[k % len(creak)], [-2, 1, -4][k % 3])[:n(0.45)]
            y = mix((nz(y), 0, 1), (fade(nz(c), 0.02, 0.15), 0.03 + 0.02 * k / 6, [0.22, 0.16, 0.28][k % 3]))
        out(f'adim_ahsap_{k+1}', y, 'karisik' if False else 'kayit')
    # stone / hard floor: heel strike from real hard-floor steps, grit from a second recording on top
    grit_src = [load('223154'), load('166510'), load('422854'), load('353799')]
    base = footfalls(load('353615'), 5, 0.42, 0.45) + footfalls(load('431902'), 1, 0.42, 0.5)
    for k, s in enumerate(base):
        load('353615'); load('431902'); load(['223154', '166510', '422854', '353799'][k % 4])
        g = hp(trim(grit_src[k % 4], -30)[:n(0.16 + 0.02 * k)], 1800)
        heel = thump(190 - 14 * k, 85, 0.07, 40 + k, 0.9)
        s = pitch(s, [0.0, 2.5, -2.0, 1.2, -3.5, 0.0][k])
        y = mix((nz(hp(peq(s, 1700 + 450 * k, 4), 110)), 0, 1.0), (fade(nz(g), 0.002, 0.06), 0.004 + 0.012 * (k % 3), 0.22 + 0.04 * (k % 2)), (heel, 0.004, 0.22))
        out(f'adim_tas_{k+1}', fade(y[:n(0.42)], 0.003, 0.14))
    # snow: whole crunch of each footfall (roll from heel to toe)
    pool = footfalls(load('382275'), 4, 0.5, 0.45) + footfalls(load('262699'), 2, 0.5, 0.5) + footfalls(load('379207'), 2, 0.52, 0.5)
    for k, s in enumerate(pool):
        load('382275'); load('262699'); load('379207')
        y = hp(denoise(s, 10), 90)
        y = mix((nz(y), 0, 1), (thump(110 - 4 * k, 60, 0.12, k, 0.6), 0.04, 0.16))
        out(f'adim_kar_{k+1}', fade(y, 0.012, 0.12), 'karisik')
    # carpet: muffled sole impact plus the pile brushing
    soles = footfalls(load('405114'), 5, 0.34, 0.6)
    pile = footfalls(load('271925'), 5, 0.34, 0.45)
    for k in range(5):
        load('405114'); load('271925')
        y = mix((nz(lp(soles[k], 700 + 90 * k, 2)), 0, 0.85), (nz(lp(hp(denoise(pile[k], 14), 150), 3800, 2)), 0.008, 0.5),
                (thump(100 + 6 * k, 55, 0.09, 45 + k, 0.8), 0.004, 0.3))
        out(f'adim_hali_{k+1}', fade(y[:n(0.34)], 0.006, 0.12))
    # dirt
    pool = footfalls(load('353799'), 3, 0.45, 0.6) + footfalls(load('106115'), 1, 0.48, 0.6) + footfalls(load('422854'), 1, 0.45, 0.35)
    for k, s in enumerate(pool):
        load('353799'); load('106115'); load('422854')
        y = mix((nz(hp(s, 70)), 0, 1.0), (thump(120 - 8 * k, 55, 0.09, 48 + k, 0.8), 0.012, 0.2))
        out(f'adim_toprak_{k+1}', fade(y, 0.005, 0.12))

# ---------------- doors ----------------
def whole(i, semi=0, hpf=45): return trim(hp(pitch(denoise(load(i), 12), semi), hpf), -42, 0.02, 0.2)

@recipe
def kapi():
    out('kapi_ac_1', fade(whole('398746', -3), 0.05, 0.3))
    x = whole('389699', -4); out('kapi_ac_2', fade(x[:n(6.5)], 0.05, 0.4))
    a = whole('273466', -2); b = whole('107121', -5)
    y = mix((nz(a), 0, 1), (fade(nz(b), 0.2, 0.5), 1.6, 0.45)); i = int(np.argmax(np.abs(y) > 0.2 * np.abs(y).max()))
    out('kapi_ac_3', fade(y[max(0, i - n(0.15)):], 0.08, 0.3))
    out('kapi_hizli_1', fade(whole('398749', -1)[:n(2.2)], 0.01, 0.3))
    x = whole('389698', 2); out('kapi_hizli_2', fade(x[:n(1.8)], 0.01, 0.4))
    # closing: creak tail + solid wooden thunk
    k2 = hits(load('402464'), 2.0, -20, 0.3, 0.6)
    out('kapi_kapat_1', before_peak(max(k2, key=lambda s: np.abs(s).sum()), 0.45))
    out('kapi_kapat_2', mix((nz(trim(load('400328'))), 0, 0.5), (nz(pitch(trim(load('421487')), -2))[:n(0.9)], 1.45, 1.0)))
    out('kapi_kapat_3', mix((nz(trim(load('104525'))[:n(2.0)]), 0, 0.6), (nz(pitch(trim(load('164663')), -3)), 1.35, 0.9)))
    s1 = mix((nz(trim(load('421487'))), 0, 1), (nz(pitch(trim(load('413274')), -5)), 0.004, 0.8), (thump(95, 48, 0.55, 1), 0, 0.7))
    out('kapi_carp_1', room(np.tanh(1.6 * nz(s1)), 0.5, 0.16), 'karisik', peak=-2.0)
    s2 = mix((nz(trim(load('164663'))), 0, 1), (nz(pitch(trim(load('421478')), -4)), 0.006, 0.9), (thump(75, 40, 0.7, 2), 0, 0.8),
             (nz(load('364682'))[:n(0.8)], 0.12, 0.25))
    out('kapi_carp_2', room(np.tanh(1.8 * nz(s2)), 0.7, 0.2, 5), 'karisik', peak=-2.0)
    # locked
    x = trim(load('364682')); out('kapi_kilitli_1', x)
    a = trim(load('370732')); out('kapi_kilitli_2', mix((nz(a), 0, 1), (nz(pitch(a, -1.5)), 0.55, 0.85), (thump(130, 80, 0.15, 3), 0.56, 0.3)))
    out('kilit_ac', trim(load('235661'), -38))

@recipe
def vur():
    a = hits(load('399663'), 0.5, -30, 0.1); b = hits(load('399665'), 0.5, -30, 0.1); c = hits(load('399664'), 0.5, -30, 0.1)
    body = sum(np.sin(2 * np.pi * f * np.arange(n(0.35)) / SR) * np.exp(-np.arange(n(0.35)) / SR * d) * g
               for f, d, g in [(96, 14, 1.0), (173, 20, 0.6), (262, 28, 0.35)])
    for v, (src, semi, times, gains) in enumerate([
            (a, 2.0, [0, 0.55, 1.10], [0.85, 0.95, 1.0]),
            (b, 3.0, [0, 0.42, 0.80], [1.0, 0.8, 0.7]),
            (c, 1.0, [0, 0.74, 1.62], [0.7, 0.75, 0.55])]):
        parts = []
        for j, (t, g) in enumerate(zip(times, gains)):
            h = nz(pitch(src[j % len(src)], semi + 0.4 * j))[:n(0.3)]
            parts.append((fade(h, 0.001, 0.1), t + 0.02, g))
        y = mix(*parts)
        thick = fftconvolve(y, body)[:len(y) + n(0.2)]
        y = mix((lp(y, 2400, 2), 0, 0.7), (nz(thick), 0, 0.6))
        out(f'kapi_vur_{v+1}', room(y, 0.35, 0.14, 8 + v), 'karisik')

@recipe
def yumruk():
    bang = load('412857'); slam = trim(load('421478')); thud = load('346692'); k = hits(load('399663'), 0.4, -30, 0.1)
    pat = [[0, .26, .49, .95, 1.14], [0, .19, .37, .56, .73, 1.05], [0, .5, .66, 1.2, 1.34, 1.49], [0, .15, .31, .44, .62, .77, .9, 1.3]]
    for v, times in enumerate(pat):
        load('412857'); load('421478'); load('346692'); load('399663'); load('364682')
        r = rng(20 + v); parts = []
        for j, t in enumerate(times):
            h = mix((nz(pitch(k[(j + v) % len(k)], -6 + r.uniform(-1.5, 1.5))), 0, 0.8),
                    (nz(pitch(slam, -3 + r.uniform(-2, 2)))[:n(0.45)], 0, 0.7),
                    (thump(90 + r.uniform(-15, 15), 45, 0.3, j + 10 * v), 0, 0.8))
            parts.append((fade(h, 0.001, 0.2), t + r.uniform(0, 0.015), r.uniform(0.7, 1.0)))
        y = mix(*parts)
        rat = nz(load('364682')); y = mix((nz(y), 0, 1), (rat[:n(1.5)], 0.08, 0.22))
        out(f'kapi_yumruk_{v+1}', room(np.tanh(1.7 * nz(y)), 0.45, 0.18, 30 + v), 'karisik', peak=-2.0)

@recipe
def kirilma():
    a = trim(load('354104')); b = trim(load('109359')); c = trim(load('183451')); d = trim(load('378292'))
    slam = trim(load('421487')); e = trim(load('354095'))
    y = mix((nz(slam), 0, 0.9), (thump(80, 38, 0.8, 4), 0, 0.9), (nz(pitch(a, -7)), 0.02, 1.0), (nz(pitch(c, -5)), 0.0, 0.9),
            (nz(pitch(b, -6)), 0.14, 0.8), (nz(pitch(d, -3)), 0.35, 0.6), (nz(c), 0.55, 0.4), (nz(pitch(e, -4)), 0.8, 0.45),
            (thump(100, 55, 0.3, 5), 0.62, 0.45))
    out('kapi_kirilma', room(np.tanh(1.5 * nz(y))[:n(3.4)], 0.6, 0.16, 11), 'karisik', peak=-1.5)

# ---------------- bolts, furniture ----------------
def scrape(dur, seed, f=(180, 431, 1130, 2280, 3550), rough=45):
    """Iron on iron friction: stick-slip noise bursts exciting metal resonances."""
    r = rng(seed); N = n(dur)
    exc = r.standard_normal(N) * (0.25 + np.abs(lp(r.standard_normal(N), rough, 2)) * 14)
    exc *= np.sin(np.linspace(0.15, np.pi - 0.1, N)) ** 0.5
    y = sum(bp(exc, q * 0.96, q * 1.04) * g for q, g in zip(f, [1.0, 0.9, 0.7, 0.45, 0.25]))
    return fade(nz(y + 0.12 * hp(lp(exc, 5000), 300)), 0.03, 0.04)

@recipe
def surgu():
    clunk = trim(load('386218')); latch = trim(load('125343'), -36)
    lh = hits(latch, 0.35, -22, 0.08) or [latch[:n(0.3)]]
    c = nz(pitch(clunk, -7)); l = nz(pitch(max(lh, key=lambda s: np.abs(s).max()), -5))
    y = mix((l[:n(0.25)], 0, 0.45), (scrape(0.55, 40), 0.12, 0.6), (c, 0.66, 1.0), (thump(120, 70, 0.25, 6), 0.66, 0.55))
    out('surgu_cek', room(y, 0.3, 0.1), 'karisik')
    load('386218'); load('125343')
    y = mix((scrape(0.42, 41, rough=70), 0, 0.55), (c, 0.40, 0.9), (nz(pitch(c, 3)), 0.47, 0.35), (thump(140, 75, 0.3, 7), 0.40, 0.8), (l[:n(0.3)], 0.62, 0.3))
    out('surgu_it', room(y, 0.3, 0.1), 'karisik')

@recipe
def dolap():
    creak = trim(load('214877')); c2 = trim(load('107117')); door = trim(load('219486'))
    y = mix((nz(door)[:n(0.35)], 0, 0.4), (fade(nz(pitch(c2, -2))[:n(1.3)], 0.08, 0.4), 0.08, 0.5), (nz(creak), 0.35, 0.45))
    out('dolap_ac', y)
    shut = before_peak(load('389674'), 0.04)[:n(0.9)]; creak = trim(load('104525'))
    y = mix((fade(nz(pitch(creak, -2))[:n(0.9)], 0.05, 0.2), 0, 0.35), (nz(shut), 0.75, 1.0), (thump(150, 90, 0.18, 8), 0.76, 0.3))
    out('dolap_kapat', y, 'kayit')

@recipe
def cekmece():
    x = load('413284'); ev = hits(x, 1.6, -26, 0.25, 0.2)
    good = [e for e in ev if len(e) > n(0.35)]
    out('cekmece_ac', good[0]); load('413284'); out('cekmece_kapat', good[1])

@recipe
def sandik():
    cr = trim(load('159645')); lid = load('369988'); latch = trim(load('125343'), -36)
    ev = hits(cr, 1.8, -24, 0.2, 0.2); long = max(ev, key=len)
    y = mix((nz(latch)[:n(0.5)], 0, 0.4), (fade(nz(pitch(long, -8))[:n(2.0)], 0.1, 0.5), 0.35, 0.8),
            (nz(pitch(hits(lid, 0.8, -24)[0], -4))[:n(0.6)], 1.9, 0.45))
    out('sandik_ac', room(y, 0.3, 0.1))

@recipe
def sifre():
    a = trim(load('386203'), -34); h = hits(a, 0.12, -22, 0.03) or [a]
    out('sifre_tik', fade(nz(hp(h[0], 500))[:n(0.09)], 0.001, 0.03))
    l = trim(load('235661'), -36); s = trim(load('386218')); tk = hits(trim(load('386206'), -34), 0.15, -20, 0.03)
    y = mix((nz(tk[0])[:n(0.12)], 0, 0.5), (nz(pitch(s, -2))[:n(0.5)], 0.14, 0.8), (thump(220, 120, 0.12, 9), 0.14, 0.4), (nz(l)[-n(0.9):], 0.3, 0.4))
    out('sifre_acildi', room(y, 0.3, 0.1))

# ---------------- pickups ----------------
@recipe
def al():
    k = load('433669'); h = hits(k, 0.9, -24, 0.25)
    y = mix((nz(trim(load('411179'))), 0, 0.9), (nz(h[0]), 0.06, 0.55))
    out('anahtar_al', fade(y[:n(1.1)], 0.002, 0.3))
    p = trim(load('426816'), -30); ev = hits(p, 0.8, -20, 0.08)
    y = max(ev, key=len) if ev else p
    out('kagit_al', fade(y[:n(0.75)], 0.01, 0.2), peak=-5)
    c = trim(load('396429'), -36); tap = trim(load('366897'))
    y = mix((fade(nz(c)[:n(0.55)], 0.03, 0.2), 0, 0.8), (thump(260, 150, 0.09, 12, 0.8), 0.14, 0.35))
    USED.discard('366897')
    out('nesne_al', y, 'karisik', peak=-5)

@recipe
def kaset():
    b = hits(load('202909'), 0.3, -26, 0.15); r = hits(trim(load('386206'), -34), 0.2, -20, 0.03); tg = hits(load('249931'), 0.3, -24, 0.1)
    slide = bp(rng(50).standard_normal(n(0.22)), 900, 4200) * np.sin(np.linspace(0, np.pi, n(0.22)))
    y = mix((fade(nz(slide), 0.02, 0.03), 0, 0.22), (nz(pitch(r[0], -4)), 0.2, 0.8), (thump(300, 170, 0.1, 13, 0.7), 0.21, 0.5),
            (nz(pitch(b[0], -5)), 0.52, 1.0), (nz(pitch(tg[0], -7)), 0.53, 0.6))
    out('kaset_tak', room(y, 0.2, 0.08), 'karisik')
    load('202909'); load('249931')
    y = mix((nz(pitch(b[1 % len(b)], -4)), 0, 1.0), (nz(pitch(tg[-1], -6)), 0.012, 0.7), (thump(210, 110, 0.12, 14, 0.5), 0.01, 0.6))
    out('kaset_tus', y, 'karisik')
    # tape transport: motor hum, capstan flutter, hiss (exact loop)
    N = n(8.0); t = np.arange(N) / SR
    hiss = chp(clp(rng(51).standard_normal(N), 7500), 1200)
    flut = 1 + 0.12 * np.sin(2 * np.pi * 37 / 8 * t) + 0.08 * smooth_lfo(N, 60, 52, -1, 1)
    motor = sum(g * np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * 45 / 8 * t)) for f, g in [(100, 0.5), (200, 0.18), (300, 0.1), (475, 0.05)])
    rumb = clp(rng(53).standard_normal(N), 180)
    y = hiss / hiss.std() * 0.05 * flut + motor * 0.05 + rumb / rumb.std() * 0.025
    r = rng(54)
    for k in range(int(8 * 1.9)):  # capstan tick once per revolution
        tick = bp(r.standard_normal(n(0.008)), 1500, 4000) * np.exp(-np.arange(n(0.008)) / n(0.002))
        cadd(y, tick, n(k * 8 / 15), 0.09)
    save('efekt', 'kaset_vizilti_loop', norm(y, -9), True, 'sentez')

@recipe
def fener():
    h = hits(load('366897'), 0.16, -30, 0.05, minpk=0.04)
    out('fener_ac', mix((nz(h[0]), 0, 1), (thump(420, 260, 0.04, 15, 0.8), 0.004, 0.25)))
    load('366897'); out('fener_kapat', nz(pitch(h[1], -2)))

# ---------------- electricity, glass, stones ----------------
def mains_buzz(N, seed, f0=100.0):
    t = np.arange(N) / SR; L = N / SR
    f = lambda q: round(q * L) / L
    y = sum(np.sin(2 * np.pi * f(f0 * k) * t + k * k) / k ** 0.8 for k in range(1, 30))
    return y / np.abs(y).max()

@recipe
def sigorta():
    r = hits(trim(load('386206'), -34), 0.2, -20, 0.03); b = hits(load('202909'), 0.3, -26, 0.15)
    hum = mains_buzz(n(1.3), 1) * np.clip(np.linspace(0, 3, n(1.3)), 0, 1) * np.exp(-np.linspace(0, 2.5, n(1.3)))
    y = mix((nz(pitch(r[0], -6)), 0, 0.7), (nz(r[0]), 0.28, 0.6), (nz(pitch(b[0], -8)), 0.5, 1.0), (thump(230, 130, 0.1, 16, 0.6), 0.5, 0.6), (hum, 0.55, 0.18))
    out('sigorta_tak', y, 'karisik')
    tg = hits(load('249931'), 0.3, -24, 0.1); cl = trim(load('386218'))
    hum = mains_buzz(n(1.8), 2) * np.minimum(1, np.linspace(0, 8, n(1.8))) * np.exp(-np.linspace(0, 3, n(1.8)))
    y = mix((scrape(0.16, 42, (300, 820, 1900, 3100, 4200)), 0, 0.25), (nz(pitch(tg[0], -10)), 0.15, 1.0), (nz(pitch(cl, -8))[:n(0.7)], 0.155, 0.7),
            (thump(130, 60, 0.35, 17), 0.15, 0.9), (hum, 0.18, 0.2))
    out('salter', room(y, 0.4, 0.14), 'karisik')

def zaps(dur, seed, density=28):
    r = rng(seed); N = n(dur); y = np.zeros(N)
    for _ in range(int(dur * density)):
        m = n(r.uniform(0.001, 0.014)); at = int(r.integers(0, N - m))
        y[at:at + m] += r.standard_normal(m) * np.exp(-np.arange(m) / (m / 3)) * r.uniform(0.2, 1) ** 2
    return nz(hp(y, 900))

@recipe
def elektrik():
    e = load('396240'); ev = max(hits(e, 1.4, -20, 0.15), key=len)
    b = load('341609')[n(1.0):n(2.1)]
    env = np.exp(-np.linspace(0, 3, n(1.1)))
    y = mix((nz(ev)[:n(1.2)], 0, 0.8), (zaps(0.9, 60) * np.exp(-np.linspace(0, 3, n(0.9))), 0, 0.8), (nz(b) * env, 0.0, 0.35), (thump(300, 90, 0.12, 18, 1.0), 0, 0.5))
    out('elektrik_kivilcim', fade(y, 0.001, 0.2), 'karisik')
    g = trim(load('378289')); s = trim(load('126465')[:n(8)], -30); sh = hits(s, 1.2, -18, 0.3)
    y = mix((thump(900, 120, 0.09, 19, 1.5), 0, 0.9), (zaps(0.25, 61, 90) * np.exp(-np.linspace(0, 3, n(0.25))), 0, 0.6),
            (nz(g)[:n(1.8)], 0.012, 0.9), (nz(sh[0]) if sh else nz(g), 0.03, 0.6))
    out('ampul_patla', room(y, 0.3, 0.1), 'karisik', peak=-2)
    N = n(6.0); buzz = mains_buzz(N, 3)
    am = 0.8 + 0.2 * smooth_lfo(N, 40, 62)
    am *= 1 - 0.7 * (smooth_lfo(N, 90, 63) > 0.86)
    am = clp(am, 60, 2)
    fz = chp(np.clip(buzz * 3, -1, 1), 1500) * 0.35 + clp(buzz, 900) * 0.8
    y = fz * am
    for k, t in enumerate(rng(64).uniform(0, 6, 7)):
        cadd(y, zaps(0.05, 65 + k, 120), n(t), 0.25)
    save('efekt', 'ampul_vizilti_loop', norm(y, -12), True, 'sentez')

@recipe
def sise():
    for k, (i, semi) in enumerate([('401619', 0), ('378285', 0), ('164539', -1)]):
        x = load(i); ev = events(x, -20, 0.6)
        big = max(ev, key=lambda e: np.abs(x[n(e[0]):n(e[1])]).sum())
        y = x[max(0, n(big[0] - 0.01)):n(big[1] + 0.3)][:n(1.2)]
        out(f'sise_kir_{k+1}', fade(hp(pitch(y, semi), 150), 0.001, 0.4))

@recipe
def tas():
    for k in range(3):
        st = load(['422762', '422756', '166509'][k]); h = hits(load('389692'), 0.35, -24, 0.1)
        r = rng(70 + k)
        a = nz(pitch(h[k * 2 % len(h)], -10 - 2 * k))[:n(0.25)]
        y = mix((fade(a, 0.001, 0.12), 0, 0.6), (nz(trim(st, -30))[:n(0.25)], 0, 0.7), (thump(260 - 40 * k, 110, 0.1, k, 1.0), 0, 0.8),
                (fade(a * 0.7, 0.001, 0.1), 0.16 + 0.05 * k, 0.35), (nz(trim(st, -30))[:n(0.2)], 0.27 + 0.08 * k, 0.2))
        out(f'tas_carp_{k+1}', room(y, 0.25, 0.1), 'karisik')

@recipe
def firlat():
    for k, i in enumerate(['389458', '395342']):
        w = trim(load(i), -30); c = trim(load('396429'), -36)
        y = mix((fade(nz(c)[:n(0.3)], 0.02, 0.15), 0, 0.35), (nz(pitch(w, -2 + 3 * k)), 0.09, 1.0))
        out(f'firlat_{k+1}', y, peak=-5)

# ---------------- radio ----------------
def radio_band(x): return hp(lp(x, 3400, 6), 380, 6)

@recipe
def telsiz():
    b = hits(load('202909'), 0.15, -26, 0.1)
    click = nz(b[0])[:n(0.06)]
    r = rng(80)
    def burst(d, decay):
        e = np.exp(-np.linspace(0, decay, n(d)))
        return np.tanh(2.5 * nz(radio_band(r.standard_normal(n(d))))) * e
    beep = np.sin(2 * np.pi * 1750 * np.arange(n(0.07)) / SR)
    y = mix((click, 0, 1.0), (burst(0.22, 2.5), 0.04, 0.55), (fade(beep, 0.004, 0.01), 0.07, 0.18))
    out('telsiz_ac', fade(y, 0.001, 0.05), 'karisik')
    load('202909')
    y = mix((burst(0.28, 1.2), 0, 0.75), (click, 0.25, 0.9))
    out('telsiz_kapat', fade(y, 0.001, 0.02), 'karisik')
    N = n(12.0); w = chp(clp(rng(81).standard_normal(N), 3400, 6), 420, 6); w /= w.std()
    am = 0.55 + 0.45 * smooth_lfo(N, 55, 82)
    y = w * am * 0.16
    t = np.arange(N) / SR
    wh = np.sin(2 * np.pi * (round(950 * 12) / 12) * t + 40 * np.sin(2 * np.pi * 2 / 12 * t))
    y += wh * smooth_lfo(N, 7, 83, 0, 1, 4) * 0.05
    r = rng(84)
    for k in range(110):
        m = n(r.uniform(0.001, 0.006)); c = r.standard_normal(m) * np.exp(-np.arange(m) / (m / 2))
        cadd(y, radio_band(c), r.integers(0, N), r.uniform(0.2, 0.9))
    save('efekt', 'telsiz_cizirti_loop', norm(np.tanh(y * 1.3), -8), True, 'sentez')

# ---------------- car ----------------
@recipe
def araba():
    x = load('387983'); ev = events(x, -26, 0.25)
    out('araba_kapi_ac', fade(x[max(0, n(ev[0][0] - 0.02)):n(min(ev[0][1] + 0.25, ev[0][0] + 1.2))], 0.005, 0.15))
    out('araba_kapi_kapat', trim(load('404300')[n(0):], -30)[:0] if False else max(hits(load('411526'), 1.0, -18, 0.2, 0.3), key=lambda s: np.abs(s).sum()))
    x = trim(load('380716'), -34)
    out('motor_calis', fade(hp(x[:n(5.5)], 30), 0.02, 0.8))
    x = load('385929'); x = hp(lp(x, 5000, 2), 28)
    save('efekt', 'motor_loop', norm(xloop(x[n(0.3):-n(0.2)], 1.0), -3), True, 'kayit')
    idle = load('401550'); idle = idle[n(0.1):-n(0.1)]
    two = xloop(idle, 0.5)
    N = n(20.0); y = np.zeros(N); step = len(two) - n(0.6)
    # tile the short idle with overlapping windows on a circular buffer
    cnt = int(np.ceil(N / step)); step = N / cnt; L = int(step) + n(0.6)
    ramp = n(0.6); w = np.ones(L); w[:ramp] = np.sin(np.linspace(0, np.pi / 2, ramp)); w[-ramp:] = np.cos(np.linspace(0, np.pi / 2, ramp))
    src = np.tile(idle, 4)
    r = rng(90)
    for k in range(cnt):
        a = int(r.integers(0, len(src) - L)); cadd(y, src[a:a + L] * w, k * step)
    y = y / y.std() * 0.11
    fan = clp(chp(rng(91).standard_normal(N), 90), 900, 2); y += fan / fan.std() * 0.03
    wind = clp(rng(92).standard_normal(N), 420, 3); y += wind / wind.std() * 0.05 * smooth_lfo(N, 8, 93, 0.3, 1.2)
    save('efekt', 'araba_ici_loop', norm(y, -6), True, 'karisik')

@recipe
def cam():
    a = trim(load('389793')); b = trim(load('199906'))
    out('cam_kirilma', mix((nz(a), 0, 1.0), (nz(b), 0.01, 0.6), (thump(180, 70, 0.2, 21), 0, 0.3)), peak=-2)
    for k, i in enumerate(['182899', '182919', '182921']):
        x = hp(load(i), 60); ev = events(x, -16, 0.5)
        big = max(ev, key=lambda e: np.abs(x[n(e[0]):n(e[1])]).sum())
        c = x[max(0, n(big[0] - 0.15)):n(min(big[1] + 0.3, big[0] + 3.0))]
        t = np.arange(len(c)) / SR; r = rng(95 + k)
        # loose pane buzzing in its frame, following the gust
        env = lp(np.abs(c), 6, 2); env = np.clip(nz(env), 0, 1)
        rat = np.zeros(len(c)); pos = 0.0
        while pos < len(c) / SR - 0.05:
            m = n(0.03); tt = np.arange(m) / SR
            tick = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * 180) for f in (1180 + 90 * k, 2730, 4100 - 120 * k))
            s = n(pos); rat[s:s + m] += tick * env[s] ** 1.5 * r.uniform(0.4, 1)
            pos += r.uniform(0.028, 0.06)
        out(f'cam_titreme_{k+1}', fade(nz(c) * 0.7 + nz(rat) * 0.45, 0.1, 0.3), 'karisik')

# ---------------- stairs, cloth, body ----------------
@recipe
def merdiven():
    a = load('265754'); h = hits(a, 1.0, -26, 0.15, 0.3)
    h = sorted(h, key=len, reverse=True)[:8]
    fb = load('164494'); b = hits(fb, 1.1, -30, 0.1, 0.3)
    pool = [h[0], h[1], h[2], max(b, key=len)]
    for k, s in enumerate(pool):
        load('265754' if k < 3 else '164494')
        out(f'merdiven_gicirti_{k+1}', fade(hp(pitch(s, [-2, -4, -1, -3][k]), 60), 0.01, 0.2))

@recipe
def kumas():
    x = load('381656'); h = [s for s in hits(x, 0.8, -20, 0.12, 0.2, minpk=0.06) if len(s) > n(0.3)]
    for k, s in enumerate(pick(h, 5)[1:4]):
        load('381656')
        out(f'kumas_{k+1}', fade(hp(denoise(s, 12), 120), 0.03, 0.2), peak=-6)

@recipe
def dusme():
    for k in range(2):
        body = trim(load('346692'), -36); thud = trim(load(['146977', '235929'][k]), -30)
        if k: thud = max(hits(load('235929'), 0.7, -20, 0.2), key=lambda s: np.abs(s).sum())
        c = trim(load('396429'), -36)
        y = mix((fade(nz(c)[:n(0.3)], 0.02, 0.1), 0, 0.3), (nz(pitch(body, -2 - 2 * k)), 0.16, 1.0), (nz(thud)[:n(0.8)], 0.17 + 0.09 * k, 0.6),
                (thump(85 - 15 * k, 40, 0.35, 22 + k), 0.17, 0.7))
        out(f'dusme_{k+1}', room(y, 0.3, 0.1), 'karisik')

@recipe
def engel():
    for k in range(2):
        c = load('381656'); h = [s for s in hits(c, 0.8, -20, 0.12, 0.2, minpk=0.06) if len(s) > n(0.3)]
        step = hits(load('405112'), 0.5, -26, 0.15)
        hand = trim(load('193854' if k == 0 else '395282'), -30)
        y = mix((fade(nz(h[(len(h) // 3) * (k + 1) % len(h)])[:n(0.6)], 0.05, 0.2), 0.05, 0.55), (nz(pitch(hand, -4))[:n(0.25)], 0, 0.35),
                (nz(step[2 + 3 * k]), 0.55 + 0.08 * k, 0.9), (nz(step[3 + 3 * k]), 0.72 + 0.08 * k, 0.6), (thump(100, 55, 0.2, 24 + k), 0.55 + 0.08 * k, 0.45))
        out(f'engel_as_{k+1}', y, 'karisik')

if __name__ == '__main__':
    for name, fn in R.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        USED.clear(); print(name, flush=True); fn()
