"""Download Poly Haven glTF packages listed in model_liste.py, each into its own directory."""
import sys
from ortak import *
from model_liste import M

def one(row):
    ad, i, res = row[:3]
    f = S.get(f"https://api.polyhaven.com/files/{i}", timeout=60).json()
    g = f["gltf"][res]["gltf"]
    d = f"{RAW}/models/{i}"
    fetch(g["url"], f"{d}/model.gltf")
    for rel, v in g["include"].items():
        if ".." in rel or rel.startswith("/") or ":" in rel: raise ValueError(rel)
        fetch(v["url"], f"{d}/{rel}")
    info = S.get(f"https://api.polyhaven.com/info/{i}", timeout=60).json()
    return i, ", ".join(info.get("authors", {}))

if __name__ == "__main__":
    p = f"{RAW}/model_yazar.json"
    au = json.load(open(p)) if os.path.exists(p) else {}
    errs = []
    def safe(r):
        try: return one(r)
        except Exception as e: errs.append((r[1], repr(e)[:200]))
    with ThreadPoolExecutor(6) as ex:
        for x in ex.map(safe, M):
            if x: au[x[0]] = x[1]
    json.dump(au, open(p, "w"), indent=1)
    print("ok", len(au), "errors", errs)
