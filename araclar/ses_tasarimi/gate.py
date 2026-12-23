"""Quality gate + veri/sesler.json + source list. Run after the builders."""
import os, json, glob, subprocess, re, sys, itertools
import numpy as np, soundfile as sf, pyloudnorm as pyln
from common import *

def rng_names(p, k): return [f'{p}_{i}' for i in range(1, k + 1)]
EF = []
for p, k in [('adim_ahsap',6),('adim_tas',6),('adim_kar',8),('adim_hali',5),('adim_toprak',5),('kapi_ac',3),('kapi_hizli',2),('kapi_kapat',3),('kapi_carp',2),
             ('kapi_kilitli',2),('kapi_vur',3),('kapi_yumruk',4),('sise_kir',3),('tas_carp',3),('firlat',2),('cam_titreme',3),('merdiven_gicirti',4),('kumas',3),
             ('dusme',2),('engel_as',2),('oyuncu_irkilme',3),('oyuncu_aci',2),('yaratik_adim',6),('yaratik_hirilti',4),('yaratik_ciglik',3),('yaratik_merak',3),
             ('yaratik_kemik',5),('yaratik_fisilti',4),('kopek_havla',5),('kopek_uzak',3),('kopek_inle',3),('kopek_hirla',2)]:
    EF += rng_names(p, k)
EF += '''kapi_kirilma kilit_ac surgu_cek surgu_it dolap_ac dolap_kapat cekmece_ac cekmece_kapat sandik_ac sifre_tik sifre_acildi anahtar_al kagit_al nesne_al
kaset_tak kaset_tus kaset_vizilti_loop fener_ac fener_kapat sigorta_tak salter elektrik_kivilcim ampul_patla ampul_vizilti_loop telsiz_ac telsiz_kapat
telsiz_cizirti_loop araba_kapi_ac araba_kapi_kapat motor_calis motor_loop araba_ici_loop cam_kirilma oyuncu_nefes_yorgun_loop oyuncu_nefes_korku_loop
oyuncu_nefes_tut oyuncu_nefes_birak kalp_yavas_loop kalp_hizli_loop yaratik_nefes_loop yaratik_yakala'''.split()
AMB = 'ruzgar_dis_loop firtina_agir_loop ruzgar_ic_loop soba_loop kiler_loop tunel_loop ahir_loop orman_gece_loop'.split()
AMB1 = rng_names('ev_gicirti', 8) + rng_names('ust_kat_adim', 4) + rng_names('uzak_ugultu', 3)
MUS = 'ana_tema_loop gerilim_1_loop gerilim_2_loop kovalama_loop itiraf esik_loop sabah zemheri_sonu radyo_turku_loop'.split() + rng_names('sting', 4) + rng_names('kesif', 2)
WANT = {**{k: 'efekt' for k in EF}, **{k: 'ortam' for k in AMB + AMB1}, **{k: 'muzik' for k in MUS}}
STEREO = set(AMB + MUS + rng_names('uzak_ugultu', 3))
DUR = {**{k: (45, 90) for k in AMB}, 'ana_tema_loop': (85, 95), 'kovalama_loop': (55, 65), 'itiraf': (95, 108), 'sabah': (85, 96), 'zemheri_sonu': (55, 66)}

def read(p):
    x, sr = sf.read(p, always_2d=True)
    return x, sr

def seam(x):
    """Compare the wrap point with the rest of the file: sample jump, level step, spectral step."""
    m = x.mean(1)
    d = np.abs(np.diff(m)); jump = abs(m[0] - m[-1]) / (np.percentile(d, 99.5) + 1e-9)
    def spec_db(a):
        a = a * np.hanning(len(a)); P = np.abs(np.fft.rfft(a)) ** 2
        edges = np.geomspace(40, 12000, 25); f = np.fft.rfftfreq(len(a), 1 / SR)
        return np.array([10 * np.log10(P[(f >= lo) & (f < hi)].sum() + 1e-9) for lo, hi in zip(edges, edges[1:])])
    w = n(0.25)
    def step(at): return np.mean(np.abs(spec_db(np.roll(m, -at)[-w:]) - spec_db(np.roll(m, -at)[:w])))
    ref = [step(int(k)) for k in np.linspace(len(m) * 0.05, len(m) * 0.95, 40)]
    return jump, step(0), np.percentile(ref, 97)

def features(x):
    m = x.mean(1); m = m / (np.abs(m).max() + 1e-9)
    N = 1 << int(np.ceil(np.log2(max(len(m), 4096))))
    return m

def similarity(a, b):
    from scipy.signal import fftconvolve
    c = fftconvolve(a, b[::-1], 'full')
    return np.abs(c).max() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)

def main():
    fails, warns, table, loaded = [], [], {}, {}
    meter = pyln.Meter(SR)
    for name, folder in WANT.items():
        p = f'{OUT}/{folder}/{name}.ogg'
        if not os.path.exists(p): fails.append(f'{name}: missing'); continue
        info = sf.info(p); x, sr = read(p); loaded[name] = x
        dur = len(x) / sr
        if sr != 44100 or info.subtype != 'VORBIS': fails.append(f'{name}: format {sr} {info.subtype}')
        want_ch = 2 if name in STEREO else 1
        if x.shape[1] != want_ch: fails.append(f'{name}: channels {x.shape[1]} want {want_ch}')
        pk = 20 * np.log10(np.abs(x).max() + 1e-12)
        if pk > -0.3 or (np.abs(x) >= 0.999).sum() > 0: fails.append(f'{name}: clipping/hot peak {pk:.2f} dB')
        if pk < -30: fails.append(f'{name}: nearly silent {pk:.1f}')
        if np.abs(x.mean(0)).max() > 0.003: fails.append(f'{name}: DC {x.mean(0)}')
        if dur < 0.04: fails.append(f'{name}: too short {dur}')
        if name in DUR and not DUR[name][0] <= dur <= DUR[name][1]: fails.append(f'{name}: duration {dur:.1f} outside {DUR[name]}')
        row = {'sn': round(dur, 2), 'pk': round(pk, 1)}
        if dur > 3: row['lufs'] = round(meter.integrated_loudness(x), 1)
        if name.endswith('_loop'):
            j, s, ref = seam(x); row['seam'] = (round(float(j), 2), round(float(s), 1), round(float(ref), 1))
            if j > 1.5: fails.append(f'{name}: seam sample jump {j:.1f}x p99.5')
            if s > ref * 1.15 + 0.5: warns.append(f'{name}: seam spectral step {s:.1f} dB vs typical p97 {ref:.1f}')
        elif np.abs(x[:20]).max() > 0.05 or np.abs(x[-20:]).max() > 0.02: fails.append(f'{name}: click at edge')
        table[name] = row
    groups = {}
    for name in loaded:
        m = re.match(r'(.*)_(\d+)$', name)
        if m: groups.setdefault(m[1], []).append(name)
    worst = {}
    for g, names in groups.items():
        fs = {k: features(loaded[k]) for k in names}
        sims = [(similarity(fs[a], fs[b]), a, b) for a, b in itertools.combinations(names, 2)]
        top = max(sims); worst[g] = round(float(top[0]), 2)
        if top[0] > 0.85: fails.append(f'{g}: variations too similar {top[1]} {top[2]} r={top[0]:.2f}')
    extra = [p for p in glob.glob(f'{OUT}/*/*.ogg') if os.path.basename(p)[:-4] not in WANT]
    # veri/sesler.json
    meta, used = {}, {}
    for name in WANT:
        f = f'{META}/{name}.json'
        if name in loaded and os.path.exists(f):
            d = json.load(open(f)); used[name] = d.pop('_src'); d['saniye'] = round(len(loaded[name]) / SR, 3); meta[name] = d
    os.makedirs(ROOT + '/veri', exist_ok=True)
    json.dump(meta, open(ROOT + '/veri/sesler.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'table': table, 'similarity': worst, 'used': used}, open(DATA + '/gate_report.json', 'w'), indent=0)
    print(f'wanted {len(WANT)} present {len(loaded)} extra {len(extra)} json {len(meta)}')
    print('FAIL', len(fails)); print('\n'.join(fails))
    print('WARN', len(warns)); print('\n'.join(warns))
    print('max similarity by group:', sorted(worst.items(), key=lambda t: -t[1])[:8])
    for k in AMB + MUS + [k for k in EF if k.endswith('_loop')]:
        if k in table: print(k, table[k])
    return 1 if fails else 0

if __name__ == '__main__': sys.exit(main())
