"""validate every GLB (structure, textures, pivots) and write proje/veri/ozel_esya.json
usage: python manifest.py"""
import json, struct, os, io, math
from PIL import Image

OUT = os.path.expanduser("~/Desktop/Oyun/proje/modeller/ozel").replace("\\", "/")
SC = os.path.expanduser("~/zemheri_gecici/ozel_esya").replace("\\", "/")
DEST = os.path.expanduser("~/Desktop/Oyun/proje/veri/ozel_esya.json").replace("\\", "/")


def quat(q, v):
    x, y, z, w = q
    u = (x, y, z)
    cr = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    t = [2 * c for c in cr(u, v)]
    return [v[i] + w * t[i] + cr(u, t)[i] for i in range(3)]


res, problems, maxtex = {}, [], {}
names = sorted(f[:-5] for f in os.listdir(SC + "/info") if f.endswith(".json"))
for name in names:
    info = json.load(open(f"{SC}/info/{name}.json", encoding="utf-8"))
    data = open(f"{OUT}/{name}.glb", "rb").read()
    magic, ver, length = struct.unpack("<4sII", data[:12])
    jl = struct.unpack("<I", data[12:16])[0]
    g = json.loads(data[20:20 + jl])
    bin_ = data[20 + jl + 8:]
    assert magic == b"glTF" and length == len(data), name
    for im in g.get("images", []):
        bv = g["bufferViews"][im["bufferView"]]
        s = Image.open(io.BytesIO(bin_[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]])).size
        maxtex[name] = max(maxtex.get(name, 0), *s)
    for m in g.get("meshes", []):
        for p in m["primitives"]:
            if "TEXCOORD_0" not in p["attributes"]:
                problems.append(f"{name}: {m['name']} without UV")
    nodes = g["nodes"]
    piv = {}

    def walk(i, pos, rot, parent):
        n = nodes[i]
        t = n.get("translation", [0, 0, 0])
        q = n.get("rotation", [0, 0, 0, 1])
        wp = [pos[k] + quat(rot, t)[k] for k in range(3)]
        a, b = rot, q
        r = [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
             a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]]
        e = {"ebeveyn": parent, "konum": [round(v, 3) for v in wp]}
        if "scale" in n and any(abs(v - 1) > 1e-3 for v in n["scale"]):
            problems.append(f"{name}: {n['name']} scaled")
        if abs(q[3]) < 0.99999:
            ang = 2 * math.degrees(math.acos(max(-1, min(1, q[3]))))
            s = math.sqrt(max(1e-9, 1 - q[3] ** 2))
            e["donus_eksen_aci"] = [round(q[0] / s, 2), round(q[1] / s, 2), round(q[2] / s, 2), round(ang, 1)]
        piv[n["name"]] = e
        for c in n.get("children", []):
            walk(c, wp, r, n["name"])

    for i in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(i, [0, 0, 0], [0, 0, 0, 1], None)
    info["dugumler"] = list(piv)
    info["malzemeler"] = [m["name"] for m in g.get("materials", [])]
    info["pivotlar"] = piv
    info["doku_max"] = maxtex.get(name, 0)
    info["dosya_mb"] = round(len(data) / 1e6, 2)
    res[name] = info

json.dump(res, open(DEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(res), "models,", sum(v["ucgen"] for v in res.values()), "tris,", round(sum(v["dosya_mb"] for v in res.values()), 1), "MB")
print("max texture", max(maxtex.values()), "problems:", problems[:10])
