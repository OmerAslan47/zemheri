"""Write tasarim/kaynak_ses_tasarimi.md from the sources the builders actually loaded."""
import json, glob, os
from common import DATA, ROOT
used = json.load(open(DATA + '/gate_report.json'))['used']
info = {}
for s in ('dev', 'eval'):
    d = json.load(open(f'{DATA}/meta/{s}_clips_info_FSD50K.json', encoding='utf-8'))
    info.update({k: (s, v) for k, v in d.items()})
fs, vs = {}, {}
for name, src in used.items():
    for i in src:
        if i in info: fs.setdefault(i, []).append(name)
        elif i != 'None': vs.setdefault(os.path.basename(i), []).append(name)
L = ['# Ses kaynaklari (ses_tasarimi)', '',
     'Hepsi CC0 1.0 (kamu mali). Atif zorunlu degil; yine de kayit altinda.', '',
     '## FSD50K klipleri (Freesound kaynakli; Hugging Face aynasindan indirildi)',
     'Ayna: https://huggingface.co/datasets/Fhrozen/FSD50k  |  Her klibin lisansi FSD50K metadata dosyasinda tek tek kontrol edildi: yalniz CC0 secildi.',
     'Klip sayfasi: https://freesound.org/s/<id>/  (indirme oradan yapilmadi)', '',
     '| Dosya (clips/..) | Baslik | Yazar | Lisans | Kullanildigi sesler |', '|---|---|---|---|---|']
for i in sorted(fs, key=int):
    s, v = info[i]
    assert 'publicdomain/zero' in v['license'], i
    title = v['title'].replace('|', '/').replace('\n', ' ')
    L.append(f"| {s}/{i}.wav | {title} | {v.get('uploader','?')} | CC0 | {', '.join(sorted(fs[i]))} |")
L += ['', '## VSCO 2 Community Edition (orkestra ornekleri)', 'https://github.com/sgossner/VSCO-2-CE  |  Versilian Studios (Sam Gossner) ve katkicilar  |  CC0 1.0 (depodaki LICENSE)', '']
for f in sorted(vs): L.append(f"- {f.replace('__', '/')} -> {', '.join(sorted(set(vs[f])))}")
L += ['', '## Kendi uretimimiz (indirme yok)', 'Baglama (Karplus-Strong fiziksel model), ney (toplamali sentez + nefes gurultusu), ruzgar yataklari, ugultular, kalp atisi, telsiz ve elektrik sesleri, yankilar (sentetik impulse response).', '']
open(os.path.dirname(ROOT) + '/tasarim/kaynak_ses_tasarimi.md', 'w', encoding='utf-8').write('\n'.join(L))
print(len(fs), 'fsd clips,', len(vs), 'vsco files')
