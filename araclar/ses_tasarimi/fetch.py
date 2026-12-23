"""Re-download every source used (CC0 only). python fetch.py ; then fetch_vsco.py inside the data dir."""
import os, json, re, urllib.request
from common import DATA
HF = 'https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/'
UA = {'User-Agent': 'game-asset-fetch/1.0'}
def get(url, path):
    if os.path.exists(path): return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read())
for s in ('dev', 'eval'):
    get(HF + f'metadata/{s}_clips_info_FSD50K.json', f'{DATA}/meta/{s}_clips_info_FSD50K.json')
    get(HF + f'labels/{s}.csv', f'{DATA}/meta/{s}.csv')
here = os.path.dirname(os.path.abspath(__file__))
ids = set(re.findall(r"'(\d{3,6})'", open(here + '/sfx.py').read() + open(here + '/voice.py').read() + open(here + '/amb.py').read()))
info = {}
for s in ('dev', 'eval'):
    info.update({k: s for k in json.load(open(f'{DATA}/meta/{s}_clips_info_FSD50K.json', encoding='utf-8'))})
for i in sorted(ids):
    if i in info: get(HF + f'clips/{info[i]}/{i}.wav', f'{DATA}/raw/{i}.wav')
get('https://api.github.com/repos/sgossner/VSCO-2-CE/git/trees/master?recursive=1', DATA + '/vsco.json')
