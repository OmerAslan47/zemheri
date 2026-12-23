"""Score. Run: python music.py [name ...]. Tonic D; usak-like scale with a lowered 2nd (koma)."""
import sys
from common import *
from inst import *

R = {}
def recipe(fn): R[fn.__name__] = fn; return fn

D4 = 293.665
USAK = [0, 165, 294, 498, 702, 792, 996]      # cents
RAST = [0, 204, 386, 498, 702, 906, 1088]     # warm (sabah)
def hz(deg, scale=USAK, oct=0):
    o, k = divmod(deg, 7)
    return D4 * 2 ** ((scale[k] / 1200) + o + oct)
def st(semi): return D4 * 2 ** (semi / 12)    # semitones from D4

# 8-bar theme in 4/4, (degree, beats)
THEME = [[(4,1.5),(5,.5),(4,1),(3,1)], [(4,2),(2,1),(3,1)], [(3,1.5),(4,.5),(3,1),(2,1)], [(1,1),(2,.5),(1,.5),(0,2)],
         [(4,1),(6,1),(7,1.5),(6,.5)], [(5,1),(6,.5),(5,.5),(4,2)], [(3,1),(4,.5),(3,.5),(2,1),(1,1)], [(0,4)]]

class Song:
    def __init__(self, seconds, loop):
        self.loop = loop; self.N = n(seconds)
        self.bus = {}
    def add(self, s, at, gain=1.0, pan=0.5, bus='main'):
        if bus not in self.bus: self.bus[bus] = np.zeros((self.N, 2))
        b = self.bus[bus]
        if s.ndim == 1: s = np.stack([s * np.cos(pan * np.pi / 2), s * np.sin(pan * np.pi / 2)], 1) * 1.414
        else: s = s * np.array([min(1, 2 - 2 * pan), min(1, 2 * pan)])
        i = n(at) % self.N if self.loop else max(0, n(at))
        if self.loop:
            idx = (np.arange(len(s)) + i) % self.N
            np.add.at(b, idx, s * gain)
        else:
            m = min(len(s), self.N - i)
            if m > 0: b[i:i + m] += s[:m] * gain
    def mix(self, rev=None):
        """rev: {bus: wet}; reverb tails wrap around in loops, so seams stay clean."""
        rev = rev or {}
        out = np.zeros((self.N, 2))
        ir = make_ir(3.2, 777, hf=5000, pre=0.028)
        for k, b in self.bus.items():
            w = rev.get(k, 0.28)
            if self.loop: out += reverb(b, ir, w, circular=True)
            else: out += reverb(b, ir, w)[:self.N]
        out = chp(out, 30, 4) if self.loop else hp(out, 30, 4)
        return out

def finish(name, y, kaynak, loop, target=-23.0):
    if not loop: y = fade(y, 0.02, 2.5)
    save('muzik', name, to_lufs(y, target), loop, kaynak)

def drone(S, f, gain, bank_='bass', step=7.0, overlap=3.0, bus='pad', start=0.0, end=None, pan=0.5, seed=1):
    end = end if end is not None else S.N / SR
    count = max(1, int(round((end - start) / step))); step = (end - start) / count
    r = rng(seed)
    for k in range(count):
        s = note(bank_, f, step + overlap * 0.5, att=overlap * 0.8, rel=overlap, offset=r.uniform(0, 0.3))
        S.add(s, start + k * step - (overlap * 0.4 if (S.loop or k) else 0), gain * r.uniform(0.85, 1.05), pan, bus)

def sub(S, f, gain, bus='pad', wob=0.07):
    N = S.N; t = np.arange(N) / SR; L = N / SR
    q = lambda v: round(v * L) / L
    y = np.sin(2 * np.pi * q(f) * t) + 0.3 * np.sin(2 * np.pi * q(f * 2) * t) + 0.5 * np.sin(2 * np.pi * q(f + wob) * t)
    y *= smooth_lfo(N, 5, int(f * 10), 0.55, 1.0)
    S.add(y / 2, 0, gain, 0.5, bus)

def phrase(S, bars, t0, beat, scale=USAK, oct=0, vel=0.75, gain=0.5, pan=0.42, bus='saz', trem=1.6, seed=0, human=0.012, strum_root=False):
    r = rng(seed); t = t0; k = 0
    for bi, bar in enumerate(bars):
        for j, (deg, b) in enumerate(bar):
            d = b * beat; f = hz(deg, scale, oct)
            v = vel * (1.0 if j == 0 else r.uniform(0.7, 0.9))
            at = t + r.normal(0, human)
            if d >= trem:
                S.add(baglama(f, min(d, 1.2), v, seed + k), at, gain, pan, bus)
                S.add(tremolo(f, d - 0.35, v * 0.55, 11.5, seed + k + 3), at + 0.35, gain, pan, bus)
            else:
                if b >= 1 and r.random() < 0.4:   # grace note from above
                    S.add(baglama(hz(deg + 1, scale, oct), 0.3, v * 0.5, seed + k + 50), at - 0.07, gain, pan, bus)
                S.add(baglama(f, d + 0.9, v, seed + k), at, gain, pan, bus)
            if j == 0 and strum_root:             # open drone course
                S.add(baglama(D4 / 2, 3.0, 0.35, seed + k + 9), at + 0.015, gain, pan + 0.12, bus)
            t += d; k += 1

def neyline(bars, beat, scale=USAK, oct=0, vel=0.8, breathe_every=2):
    """Split theme into breaths of N bars -> list of (start, notes) for ney()."""
    out = []; t = 0.0
    for b0 in range(0, len(bars), breathe_every):
        notes = []; rel = 0.0
        flat = [x for bar in bars[b0:b0 + breathe_every] for x in bar]
        for i, (deg, b) in enumerate(flat):
            d = b * beat
            if i == len(flat) - 1: d -= 0.45
            notes.append((rel, d, hz(deg, scale, oct), vel * (0.8 + 0.2 * np.sin(np.pi * (i + 0.5) / len(flat)))))
            rel += b * beat
        out.append((t, notes)); t += rel
    return out

# ---------------------------------------------------------------
@recipe
def ana_tema_loop():
    beat = 60 / 64; bar = 4 * beat; S = Song(24 * bar, True)
    sub(S, D4 / 4, 0.045)
    drone(S, D4 / 4, 0.55, 'bass', 7.5, seed=2)
    drone(S, D4 / 2 * 2 ** (7 / 12), 0.22, 'cello', 8.0, 3.5, start=2.0, end=2.0 + 24 * bar, seed=3, pan=0.6)
    # intro: single hesitant notes
    for at, deg, v in [(0.4, 0, .7), (2.6, 4, .55), (4.4, 3, .5), (6.0, 4, .6), (8.6, 2, .5), (10.3, 1, .55), (11.4, 0, .65), (13.4, -3, .5)]:
        S.add(baglama(hz(deg), 3.0, v, int(at * 10)), at, 0.5, 0.42, 'saz')
    phrase(S, THEME, 4 * bar, beat, seed=10)
    for t, notes in neyline(THEME, beat, vel=0.85):
        S.add(ney(notes, seed=20 + int(t)), 12 * bar + t, 0.27, 0.58, 'ney')
    # arpeggio + low strings under the ney
    for k, (root, fifth, octv) in enumerate([(0,4,7), (0,4,7), (-2,2,5), (0,4,7), (3,7,10), (5,9,12), (-1,3,6), (0,4,7)]):
        t = (12 + k) * bar
        for j, deg in enumerate([root, fifth, octv, fifth, root + 7, fifth, octv, fifth]):
            S.add(baglama(hz(deg, oct=-1), 1.6, 0.38 if j % 4 == 0 else 0.24, 100 + k * 8 + j), t + j * beat / 2, 0.42, 0.3, 'saz')
        S.add(note('cello', hz(root, oct=-1), bar, att=1.2, rel=1.6), t, 0.55, 0.65, 'pad')
    S.add(ney([(0, 3.4, hz(3), 0.5), (3.4, 5.0, hz(4), 0.6)], seed=33), 20.3 * bar, 0.2, 0.6, 'ney')
    for at, deg in [(21 * bar, 4), (21.6 * bar, 3), (22.2 * bar, 1), (22.8 * bar, 0)]:
        S.add(baglama(hz(deg), 3.5, 0.5, int(at)), at, 0.5, 0.42, 'saz')
    finish('ana_tema_loop', S.mix({'saz': 0.3, 'ney': 0.4, 'pad': 0.3}), 'karisik', True)

# gerilim 1 + 2 share: 60 bpm, 16 bars of 4 = 64 s, D pedal
def tick_pizz(S, at, semi, g, seed):
    S.add(oneshot(f'Strings__Cello Section__spic__spic_D2_v2_RR1.wav', semi, 0.5), at, g, 0.3 + 0.4 * rng(seed).random(), 'main')

def timp(S, at, g, semi=-3, bus='main'):
    S.add(oneshot('P1__drums__bass__bdrum2_pp_1.wav', semi), at, g, 0.5, bus)

@recipe
def gerilim_1_loop():
    S = Song(64, True)
    drone(S, D4 / 4, 0.8, 'bass', 8.0, 4.0, seed=4)
    sub(S, D4 / 8, 0.05)
    # slow cello that leans on the flat second and falls back
    for at, f, d, g in [(4, st(-12), 9, 0.4), (16, st(-11), 6, 0.45), (22, st(-12), 7, 0.35), (34, st(-7), 8, 0.35), (44, st(-11), 7, 0.45), (52, st(-6), 5, 0.4), (58, st(-12), 8, 0.4)]:
        S.add(note('cello', f, d, att=d * 0.5, rel=d * 0.45), at, g, 0.62, 'pad')
    for k in range(32):    # heartbeat-like pizz pulse on every other second
        tick_pizz(S, k * 2 + 0.0, 0, 0.11 if k % 8 else 0.17, k)
        if k % 4 == 3: tick_pizz(S, k * 2 + 0.34, 0, 0.07, k + 100)
    for at, g in [(0, 0.5), (15.5, 0.25), (16, 0.55), (32, 0.45), (47.5, 0.25), (48, 0.6)]: timp(S, at, g)
    for at, deg in [(11, 4), (27.5, 1), (43, 5), (59, 0)]:
        S.add(baglama(hz(deg, oct=-1), 4.0, 0.45, at.__hash__() % 97), at, 0.3, 0.25, 'saz')
    finish('gerilim_1_loop', S.mix({'saz': 0.5, 'pad': 0.35}), 'karisik', True, -24)

@recipe
def gerilim_2_loop():
    S = Song(64, True)
    for k, (at, semi, g) in enumerate([(0, 12, .25), (6, 13, .2), (16, 12, .3), (21, 18, .22), (32, 13, .3), (38, 19, .24), (48, 12, .28), (53, 13, .3), (57, 18, .24)]):
        S.add(note('violin_trem', st(semi), 9, att=5, rel=3.5), at, g, 0.2 + 0.6 * (k % 2), 'str')
    for at, semi in [(8, 1), (24, 6), (40, 1), (56, 7)]:
        S.add(note('viola_trem', st(semi - 12), 7, att=4.5, rel=2.0), at, 0.4, 0.7, 'str')
    drone(S, st(-11), 0.2, 'cello_trem', 8.0, 4.0, bus='str', seed=12)   # floor so the layer never drops out
    r = rng(12)
    for bar in range(16):                      # nervous 16th ostinato that comes and goes
        if bar % 4 in (2, 3):
            for j in range(16):
                semi = [0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 3, 1, 0, 0, 1, 0][j]
                lvl = 0.05 + 0.08 * ((bar % 4 - 2) * 16 + j) / 32
                S.add(oneshot('Strings__Cello Section__spic__spic_D2_v2_RR1.wav', semi, 0.22), bar * 4 + j * 0.25 + r.normal(0, 0.006), lvl * (1.4 if j % 4 == 0 else 1), 0.65, 'main')
    for at, i in [(14.0, 1), (30.5, 3), (46.0, 2), (61.0, 1)]:
        s = lp(oneshot(f'P1__varMetal__Cymbals__susp__susp_FX_scrape_{i}.wav', -9), 3800)
        S.add(fade(s, 0.5, 0.8), at, 0.14, 0.15 if i % 2 else 0.85, 'str')
    for bar in (7, 15):
        rev = oneshot('P1__varMetal__Gong__gong_hit_mf.wav', -5)[:n(3.5)][::-1]
        S.add(fade(rev, 0.5, 0.05), bar * 4 + 0.5, 0.16, 0.5, 'str')
    finish('gerilim_2_loop', S.mix({'str': 0.38, 'main': 0.3}), 'kayit', True, -25)

@recipe
def kovalama_loop():
    bpm = 160; beat = 60 / bpm; bar = 4 * beat; bars = 40; S = Song(bars * bar, True)
    r = rng(5)
    big = [f'P1__drums__other__ethnic__giant__mallet__EthnicLargeMallet_hit_{x}.wav' for x in ('ff_1', 'ff_2', 'f_1')]
    hand = [f'P1__drums__other__ethnic__giant__hand__EthnicLargeHand_hit_{x}.wav' for x in ('f_1', 'f_2', 'ff_1', 'ff_2', 'mp_1', 'mp_2')]
    for b in range(bars):
        t = b * bar
        for j in range(8):                       # 3+3+2 accents over driving eighths
            acc = j in (0, 3, 6)
            at = t + j * beat / 2 + r.normal(0, 0.004)
            if acc: S.add(oneshot(big[(b + j) % 3], -2, 1.0), at, 0.62, 0.5, 'perc')
            S.add(oneshot(hand[(b * 8 + j) % 6], -3 if acc else 0, 0.6), at, 0.34 if acc else 0.19, 0.3 if j % 2 else 0.7, 'perc')
        if b % 2 == 0: timp(S, t, 0.55, -2, 'perc')
        if b % 8 == 7:
            for j in range(8): S.add(oneshot(hand[j % 6], 1, 0.4), t + 2 * beat + j * beat / 4, 0.12 + j * 0.04, 0.5, 'perc')
        root = [0, 0, 0, 1, 0, 0, 3, 1][b % 8]
        riff = [0, 0, 1, 0, 0, 3, 0, 1]
        for j in range(8):
            g = 0.5 if j in (0, 3, 6) else 0.3
            S.add(oneshot('Strings__Cello Section__spic__spic_D2_v2_RR1.wav', root + riff[j], 0.3), t + j * beat / 2, g, 0.38, 'str')
            if b >= 16: S.add(oneshot('Strings__Cello Section__spic__spic_D2_v2_RR1.wav', root + riff[j] + 12, 0.2), t + j * beat / 2, g * 0.45, 0.68, 'str')
    drone(S, D4 / 4, 0.55, 'bass_f', bars * bar / 10, 1.5, seed=6)
    # cluster swells, one every 4 bars, rising over the loop
    for k in range(10):
        t = k * 4 * bar; lift = [0, 1, 0, 3, 1, 6, 0, 7, 6, 8][k]
        for j, semi in enumerate([12, 13, 18]):
            S.add(note('violin_trem', st(semi + lift - 1), 3 * bar, att=2.2 * bar, rel=0.25), t + bar, 0.19, [0.15, 0.5, 0.85][j], 'str')
        S.add(note('cello_trem', st(-12 + (k % 2)), 2 * bar, att=0.05, rel=1.0), t, 0.55, 0.5, 'str')
        if k % 2 == 1:
            S.add(note('violin_f', st(24 + lift % 3), 1.2, att=0.02, rel=0.6), t, 0.22, 0.3, 'str')
            S.add(note('violin_f', st(25 + lift % 3), 1.2, att=0.02, rel=0.6), t, 0.22, 0.7, 'str')
            S.add(oneshot('P1__varMetal__Gong__gong_hit_f.wav', -7, 3.0), t, 0.2, 0.5, 'perc')
    S.bus['perc'] *= 1.6
    y = S.mix({'perc': 0.1, 'str': 0.22, 'pad': 0.18})
    y = np.tanh(y / (4.0 * y.std())) * 4.0 * y.std()
    finish('kovalama_loop', y, 'kayit', True, -20)

@recipe
def itiraf():
    beat = 60 / 48; S = Song(102, False)
    drone(S, D4 / 4, 0.35, 'bass', 10.0, 5.0, end=100, seed=8)
    chords = [(0, -12, -5, 3), (10, -14, -7, 2), (20, -19, -12, -4), (30, -17, -10, -2), (40, -12, -5, 3), (50, -14, -7, 0),
              (60, -16, -9, 0), (70, -19, -12, -4), (80, -17, -10, -5), (88, -12, -5, 0)]
    for at, a, b, c in chords:
        for j, semi in enumerate((a, b, c)):
            S.add(lp(note('cello' if j < 2 else 'viola', st(semi), 9.5, att=4.0, rel=4.0), 1400), at + j * 0.4, 0.36 - 0.07 * j, [0.35, 0.65, 0.5][j], 'pad')
    # the theme, broken apart and slow
    for t0, bars in [(6, THEME[0:2]), (26, THEME[2:4]), (52, THEME[4:6]), (74, THEME[6:8])]:
        phrase(S, bars, t0, beat, vel=0.5, gain=0.3, pan=0.3, trem=99, seed=int(t0), human=0.04)
    S.add(ney([(0, 4.0, hz(4, oct=-1), 0.4), (4.0, 2.5, hz(3, oct=-1), 0.45), (6.5, 5.0, hz(0, oct=-1) * 1.0, 0.35)], seed=44, breath=0.8), 90, 0.11, 0.65, 'ney')
    finish('itiraf', S.mix({'saz': 0.45, 'ney': 0.5, 'pad': 0.4}), 'karisik', False, -25)

@recipe
def esik_loop():
    S = Song(64, True)
    sub(S, D4 / 8, 0.09, wob=0.25)
    drone(S, D4 / 4, 0.3, 'bass_trem', 8.0, 4.0, seed=14)
    for k, (at, semi) in enumerate([(0, 24), (13, 25), (27, 24), (38, 30), (51, 25)]):
        S.add(lp(note('violin_trem', st(semi), 14, att=8, rel=6), 6000), at, 0.075, 0.15 + 0.7 * (k % 2), 'str')
    N = S.N; t = np.arange(N) / SR
    q = lambda v: round(v * 64) / 64
    thin = (np.sin(2 * np.pi * q(1174.7) * t) + np.sin(2 * np.pi * q(1178.2) * t)) * smooth_lfo(N, 4, 15, 0, 1, 2.5)
    S.add(thin, 0, 0.008, 0.5, 'str')
    for k in range(16):                        # slow muffled pulse, felt more than heard
        timp(S, k * 4.0, 0.14 + 0.06 * (k % 4 == 0), -7, 'pad')
        timp(S, k * 4.0 + 0.55, 0.07, -7, 'pad')
    for at in (19.0, 45.5):
        s = lp(oneshot('P1__varMetal__Gong__gong_scrape_2.wav', -12), 2000)[:n(5)]
        S.add(fade(s, 2.0, 2.0), at, 0.06, 0.8 if at < 30 else 0.2, 'str')
    finish('esik_loop', S.mix({'str': 0.45, 'pad': 0.35}), 'karisik', True, -27)

@recipe
def sabah():
    beat = 60 / 64; bar = 4 * beat; S = Song(92, False)
    prog = [(-12,-5,4), (-7,0,9), (-12,-5,4), (-5,2,11), (-12,-5,4), (-3,4,12), (-7,0,9), (-12,-5,4), (-5,2,11), (-12,-5,4), (-12,-5,4)]
    for k, ch in enumerate(prog):
        t = k * 2 * bar
        for j, semi in enumerate(ch):
            S.add(note(['cello', 'viola', 'violin'][j], st(semi), min(2 * bar, 90 - t), att=2.2 if k else 4.0, rel=2.5), t, 0.34 - 0.06 * j, [0.6, 0.4, 0.55][j], 'pad')
        if 1 <= k <= 9:
            arp = [ch[0], ch[1], ch[0] + 12, ch[2], ch[1] + 12, ch[2], ch[0] + 12, ch[1]]
            for j, semi in enumerate(arp):
                p = f'Strings__Harp__KSHarp_'
                S.add(baglama(st(semi), 2.2, 0.26 if j else 0.36, 200 + k * 8 + j), t + j * beat, 0.34, 0.25 + 0.06 * j, 'saz')
    drone(S, D4 / 4, 0.3, 'bass', 9.0, 4.0, end=90, seed=16)
    # theme recalled in the bright mode: baglama first, ney carries it home
    phrase(S, THEME[:4], 2 * bar, beat, RAST, vel=0.65, gain=0.42, pan=0.4, seed=60, strum_root=True)
    for t, notes in neyline(THEME, beat, RAST, vel=0.8):
        S.add(ney(notes, seed=70 + int(t), breath=0.75), 8 * bar + t, 0.24, 0.55, 'ney')
    phrase(S, THEME[4:], 12 * bar, beat, RAST, oct=-1, vel=0.45, gain=0.3, pan=0.3, seed=80)
    S.add(ney([(0, 3.5, hz(2, RAST), 0.55), (3.5, 6.5, hz(0, RAST, 1), 0.6)], seed=90, breath=0.7), 17 * bar, 0.2, 0.55, 'ney')
    for j, semi in enumerate([-12, -5, 0, 4, 7, 12]):
        S.add(baglama(st(semi), 6.0, 0.55, 300 + j), 20.5 * bar + j * 0.07, 0.42, 0.3 + 0.08 * j, 'saz')
    finish('sabah', S.mix({'saz': 0.3, 'ney': 0.4, 'pad': 0.38}), 'karisik', False, -22)

@recipe
def zemheri_sonu():
    S = Song(62, False)
    drone(S, D4 / 4, 0.5, 'bass', 10.0, 5.0, end=58, seed=18)
    sub(S, D4 / 8, 0.035)
    for at, semi, d in [(2, 24, 18), (18, 25, 16), (32, 24, 14), (44, 13, 14)]:
        S.add(note('violin', st(semi), d, att=7, rel=6), at, 0.075, 0.7, 'str')
    S.add(note('viola', st(-11), 20, att=9, rel=9), 36, 0.2, 0.3, 'str')   # the flat second never resolves
    for at, deg, v in [(5, 4, .6), (7.4, 5, .45), (9.0, 4, .55), (11.6, 3, .5), (19, 4, .55), (22.5, 2, .45), (30, 3, .5), (33.8, 2, .4), (41, 1, .55)]:
        S.add(baglama(hz(deg) * 0.994, 4.5, v, int(at * 7)), at, 0.45, 0.35, 'saz')
    S.add(ney([(0, 3.0, hz(3), 0.4), (3.0, 2.0, hz(2), 0.4), (5.0, 6.0, hz(1), 0.45)], seed=99, breath=1.6), 46, 0.14, 0.6, 'ney')
    w = whistle_bed(62); S.add(w, 0, 0.05, 0.5, 'str')
    finish('zemheri_sonu', S.mix({'saz': 0.5, 'str': 0.45, 'ney': 0.55, 'pad': 0.35}), 'karisik', False, -24)

def whistle_bed(sec):
    from amb import wind, whistles
    N = n(sec)
    y = wind(N, 91, 8, (300, 800), hiss=0.3, rumble=0.2)
    return y / y.std() * 0.3 + whistles(N, 92, [587, 880], q=0.02, cyc=5, sharp=5) * 0.12

@recipe
def radyo_turku_loop():
    beat = 60 / 96; bar = 4 * beat; S = Song(20 * bar, True)
    A = [[(4,1),(4,.5),(5,.5),(6,1),(5,1)], [(4,1.5),(3,.5),(4,2)], [(5,1),(4,.5),(3,.5),(4,1),(3,1)], [(2,1),(3,.5),(2,.5),(1,2)],
         [(2,1),(3,1),(4,1),(2,.5),(3,.5)], [(2,1),(1,.5),(0,.5),(1,2)], [(2,.5),(3,.5),(2,.5),(1,.5),(0,1),(1,1)], [(0,3),(0,1)]]
    B = [[(7,1),(7,.5),(6,.5),(7,2)], [(8,1),(7,.5),(6,.5),(5,2)], [(6,1),(5,.5),(4,.5),(5,1),(4,.5),(3,.5)], [(4,3),(4,1)]]
    bars = A + B + A[4:] + A[4:]
    phrase(S, bars, 0, beat, vel=0.85, gain=0.6, trem=1.5, seed=400, human=0.008, strum_root=True)
    open_ = [f'P1__drums__other__ethnic__giant__hand__EthnicLargeHand_hit_{x}.wav' for x in ('mp_1', 'mp_3')]
    tek = [f'P1__drums__other__ethnic__giant__hand__EthnicLargeHand_hit_{x}.wav' for x in ('pp_1', 'pp_3')]
    for b in range(20):
        for j, (pos, kind, g) in enumerate([(0, 0, .5), (1, 1, .25), (1.5, 1, .22), (2, 0, .38), (3, 1, .3)]):
            S.add(oneshot((open_ if kind == 0 else tek)[(b + j) % 2], 4 if kind == 0 else 12, 0.35), b * bar + pos * beat, g, 0.5, 'main')
    drone(S, D4 / 2, 0.22, 'cello', 5.0, 1.5, seed=20)
    y = S.mix({'saz': 0.15, 'main': 0.12, 'pad': 0.2}).mean(1)
    N = len(y); t = np.arange(N) / SR; L = N / SR
    y = y / y.std() * 0.2
    y = cfilt(y, lambda f: 1 / np.sqrt(1 + (420 / np.maximum(f, 1)) ** 6) / np.sqrt(1 + (f / 2600) ** 8) * (1 + 1.2 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 1300) / 0.6) ** 2)))
    y = np.tanh(2.2 * y) / 1.6                                   # overdriven little speaker
    fadeq = smooth_lfo(N, 17, 401, 0.3, 1.0, 0.6)                # AM fading
    y *= fadeq
    r = rng(402)
    static = cfilt(r.standard_normal(N), lambda f: (f > 350) * (f < 3000) * 1.0); static /= static.std()
    y += static * 0.015 * (1.3 - fadeq) * 2
    y += 0.008 * np.sin(2 * np.pi * (round(2150 * L) / L) * t + 25 * np.sin(2 * np.pi * 3 / L * t)) * smooth_lfo(N, 9, 403, 0, 1, 3)
    for k in range(70):
        m = n(r.uniform(0.001, 0.008)); c = r.standard_normal(m) * np.exp(-np.arange(m) / (m / 2))
        cadd(y, c, r.integers(0, N), r.pareto(3) * 0.08)
    y = cfilt(y, lambda f: 1 / np.sqrt(1 + (300 / np.maximum(f, 1)) ** 8) / np.sqrt(1 + (f / 3400) ** 10))
    finish('radyo_turku_loop', np.stack([y, y], 1), 'karisik', True)

# ---------------- stings & discovery ----------------
def sting(name, S, wet=0.3):
    y = S.mix({'main': wet, 'str': wet})
    y = fade(y, 0.001, 1.0)
    y = np.tanh(1.4 * nz(y))
    save('muzik', name, norm(y, -1.0), False, 'kayit')

@recipe
def sting_1():   # shrieking string cluster
    S = Song(3.6, False)
    for k in range(5):
        S.add(note('violin_trem', st([23, 24, 25, 30, 31][k]), 2.0, att=0.012, rel=1.2), 0.004 * k, 1.0, k / 4, 'str')
    S.add(note('violin_f', st(29), 1.4, att=0.01, rel=1.0), 0, 0.8, 0.5, 'str')
    S.add(oneshot('P1__drums__bass__bdrum2_pp_1.wav', 2), 0, 1.2)
    S.add(oneshot('P1__drums__other__ethnic__giant__mallet__EthnicLargeMallet_hit_ff_1.wav', 0), 0, 1.0)
    sting('sting_1', S)

@recipe
def sting_2():   # low braam
    S = Song(4.5, False)
    for k, (b, semi) in enumerate([('bass_f', -24), ('bass_f', -23), ('cello_f', -12), ('cello_f', -11), ('cello_f', -6)]):
        S.add(np.tanh(note(b, st(semi), 2.2, att=0.02, rel=1.8) * 5) / 3, 0, 1.0, 0.3 + 0.1 * k, 'str')
    S.add(oneshot('P1__varMetal__Gong__gong_hit_ff_hard.wav', -5, 4.0), 0, 0.9)
    t = np.arange(n(2.5)) / SR
    boom = np.sin(2 * np.pi * np.cumsum(36 + 60 * np.exp(-t * 14)) / SR) * np.exp(-t * 1.8)
    S.add(fade(boom, 0.003, 0.4), 0, 1.0)
    sting('sting_2', S)

@recipe
def sting_3():   # reverse swell, cut, hit
    S = Song(3.8, False)
    g = oneshot('P1__varMetal__Gong__gong_hit_ff.wav', 2)[:n(1.5)][::-1]
    S.add(fade(g, 0.6, 0.004), 0.0, 1.0, 0.5, 'str')
    for k, semi in enumerate([11, 13, 18]):
        x = note('violin_trem', st(semi), 1.45, att=1.4, rel=0.05); S.add(x, 0.0, 0.6, k / 2, 'str')
    S.add(oneshot('P1__drums__other__ethnic__giant__mallet__EthnicLargeMallet_hit_ff_2.wav', -5), 1.56, 1.2)
    S.add(oneshot('P1__varMetal__Cymbals__clash__crash_hit_ff_verytight.wav', -4, 1.2) if False else oneshot('P1__varMetal__Cymbals__susp__susp_FX_scrape_2.wav', 3, 1.6), 1.56, 0.7)
    for semi in (-24, -23):
        S.add(note('bass_f', st(semi), 0.9, att=0.005, rel=1.0), 1.56, 1.6, 0.5, 'str')
    sting('sting_3', S, 0.26)

@recipe
def sting_4():   # snap and scrape
    S = Song(2.6, False)
    for k, semi in enumerate([6, 7, 12, 13]):
        S.add(oneshot('Strings__Cello Section__spic__spic_D4_v2_RR1.wav', semi - 12, 0.7), 0.003 * k, 1.0, k / 3, 'str')
    S.add(oneshot('P1__varMetal__Cymbals__susp__susp_FX_scrape_1.wav', 7, 1.5), 0.0, 0.8, 0.5, 'str')
    S.add(oneshot('P1__drums__other__ethnic__giant__hand__EthnicLargeHand_hit_ff_2.wav', -4, 1.0), 0.0, 1.0)
    x = note('violin_trem', st(31), 0.5, att=0.01, rel=1.2); S.add(x, 0.05, 0.6, 0.5, 'str')
    sting('sting_4', S, 0.34)

@recipe
def kesif():
    S = Song(5.0, False)
    for j, (deg, at) in enumerate([(4, 0.05), (7, 0.45), (8, 0.95)]):
        S.add(baglama(hz(deg), 3.0, 0.45, 500 + j), at, 0.5, 0.35 + 0.15 * j, 'main')
    S.add(note('viola', st(-5), 2.5, att=1.2, rel=1.8), 0.2, 0.25, 0.5, 'str')
    y = S.mix({'main': 0.42, 'str': 0.4}); save('muzik', 'kesif_1', norm(fade(y, 0.002, 1.5), -8), False, 'karisik')
    S = Song(5.5, False)
    S.add(ney([(0.05, 0.9, hz(3), 0.6), (0.95, 2.4, hz(4), 0.55)], seed=501), 0, 0.3, 0.55, 'main')
    S.add(baglama(D4 / 2, 3.5, 0.4, 502), 0.95, 0.4, 0.35, 'main')
    y = S.mix({'main': 0.45}); save('muzik', 'kesif_2', norm(fade(y, 0.002, 1.8), -8), False, 'karisik')

if __name__ == '__main__':
    for name, fn in R.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        USED.clear(); print(name, flush=True); fn()
