"""Download CC0 PBR sets (Poly Haven / ambientCG), grade them, pack renk/normal/arm/yukseklik."""
import sys, zipfile
import numpy as np
from ortak import *

# ad: (source, id, {opts})
SPEC = {
 "zemin_tahta":      ("ph","old_planks_02", {"gain":(1.05,0.98,0.9)}),
 "zemin_tahta_koyu": ("ph","dark_wooden_planks", {}),
 "duvar_siva":       ("ph","cracked_concrete_wall", {"sat":0.55,"gain":(1.06,1.03,0.95),"lift":0.06}),
 "duvar_siva_yesil": ("ph","blue_plaster_weathered", {"sat":0.55,"gain":(0.82,0.86,0.80)}),
 "duvar_ahsap":      ("ph","weathered_brown_planks", {"sat":0.8,"gain":(0.85,0.82,0.8)}),
 "lambri":           ("ph","green_rough_planks", {"rot":1,"sat":0.75,"gain":(0.95,0.96,0.92)}),
 "tas_duvar":        ("ph","old_stone_wall", {"sat":0.6,"gain":(0.86,0.87,0.9)}),
 "tas_zemin":        ("ph","monastery_stone_floor", {"sat":0.55,"gain":(0.9,0.9,0.92)}),
 "toprak_zemin":     ("ph","dirt", {"sat":0.8}),
 "kar":              ("acg","Snow006", {"gain":(0.95,0.97,1.0)}),
 "kar_ezik":         ("acg","Snow009A", {"gain":(0.88,0.9,0.95)}),
 "ahsap_kiris":      ("ph","rough_wood", {"rot":1,"sat":0.8,"gain":(0.55,0.48,0.42)}),
 "kapi_ahsap":       ("ph","brown_planks_03", {"sat":1.1,"gain":(0.72,0.6,0.5)}),
 "tavan_tahta":      ("ph","planks_brown_10", {"sat":0.8,"gain":(0.75,0.7,0.66)}),
 "metal_pasli":      ("ph","rusty_metal_04", {"metal":True}),
 "metal_boyali":     ("ph","green_metal_rust", {"sat":0.8}),
 "dokme_demir":      ("ph","rust_coarse_01", {"sat":0.18,"gain":(0.55,0.57,0.6),"rough_mul":0.8,"metal_const":0.75}),
 "kumas_kaba":       ("ph","hessian_230", {"sat":0.8}),
 "yun_battaniye":    ("ph","wool_boucle", {"sat":0.8,"gain":(0.9,0.82,0.76)}),
 "perde":            ("ph","rough_linen", {"sat":0.0,"gain":(0.92,0.86,0.72),"lum_norm":0.74}),
 "mutfak_karo":      ("acg","Tiles101", {"sat":0.65,"gain":(0.88,0.86,0.8)}),
 "cati":             ("ph","roof_slates_02", {"sat":0.6,"gain":(0.82,0.82,0.85)}),
 "agac_kabuk":       ("ph","pine_bark", {"sat":0.75,"gain":(0.85,0.83,0.82)}),
 "buz":              ("acg","Ice002", {"sat":0.3,"gain":(0.93,1.0,1.07),"contrast":0.45,"lift":0.22,"rough_mul":0.7}),
}
N = 2048

def grade(img, o):
    a = np.asarray(img.convert("RGB"), np.float32) / 255
    lum = (a * [0.2126, 0.7152, 0.0722]).sum(-1, keepdims=True)
    if "lum_norm" in o:
        a = np.clip(a * (o["lum_norm"] / max(float(lum.mean()), 1e-3)), 0, 1)
        lum = (a * [0.2126, 0.7152, 0.0722]).sum(-1, keepdims=True)
    a = lum + (a - lum) * o.get("sat", 1.0)
    mean = a.mean((0, 1)); a = mean + (a - mean) * o.get("contrast", 1.0)
    a = a * np.array(o.get("gain", (1, 1, 1)), np.float32)
    a = a + o.get("lift", 0.0) * (1 - a)
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))

def ph_maps(i):
    f = S.get(f"https://api.polyhaven.com/files/{i}", timeout=60).json()
    info = S.get(f"https://api.polyhaven.com/info/{i}", timeout=60).json()
    def get(*keys):
        for k in keys:
            if k in f:
                u = f[k]["2k"]["jpg"]["url"]
                return Image.open(fetch(u, f"{RAW}/tex/{i}/{u.split('/')[-1]}"))
        return None
    m = dict(color=get("Diffuse", "diffuse", "col_1", "col1", "coll1"), normal=get("nor_gl"), arm=get("arm"),
             rough=get("Rough"), ao=get("AO"), metal=get("Metal"), height=get("Displacement"))
    dim = info.get("dimensions") or [2000, 2000]
    return m, info.get("authors", {}), [round(d / 1000, 2) for d in dim]

def acg_maps(i):
    d = f"{RAW}/tex/{i}"
    z = fetch(f"https://ambientcg.com/get?file={i}_2K-JPG.zip", d + ".zip")
    zf = zipfile.ZipFile(z)
    def get(suf):
        for n in zf.namelist():
            if n.endswith(f"_{suf}.jpg"):
                return Image.open(io.BytesIO(zf.read(n)))
        return None
    m = dict(color=get("Color"), normal=get("NormalGL"), arm=None, rough=get("Roughness"),
             ao=get("AmbientOcclusion"), metal=get("Metalness"), height=get("Displacement"))
    return m, {"Lennart Demes (ambientCG)": "All"}, None

def rs(im, mode="RGB"):
    im = im.convert(mode)
    return im if im.size == (N, N) else im.resize((N, N), Image.LANCZOS)

def build(ad):
    src, i, o = SPEC[ad]
    m, authors, dim = (ph_maps if src == "ph" else acg_maps)(i)
    out = f"{PROJE}/dokular/{ad}"; os.makedirs(out, exist_ok=True)
    color = grade(rs(m["color"]), o)
    normal = np.asarray(rs(m["normal"]))
    if m["arm"] is not None:
        arm = np.array(rs(m["arm"]))
    else:
        arm = np.zeros((N, N, 3), np.uint8)
        arm[..., 0] = np.asarray(rs(m["ao"], "L")) if m["ao"] else 255
        arm[..., 1] = np.asarray(rs(m["rough"], "L")) if m["rough"] else 200
        arm[..., 2] = np.asarray(rs(m["metal"], "L")) if m["metal"] else 0
    if "rough_mul" in o: arm[..., 1] = (arm[..., 1] * o["rough_mul"]).astype(np.uint8)
    if "metal_const" in o: arm[..., 2] = int(255 * o["metal_const"])
    height = rs(m["height"], "L") if m["height"] else None
    if o.get("rot"):  # 90 deg CCW; rotate the tangent-space vector too: x' = -y, y' = x
        color = color.transpose(Image.ROTATE_90)
        n = np.rot90(normal).copy()
        x = n[..., 0].copy(); n[..., 0] = 255 - n[..., 1]; n[..., 1] = x
        normal = n; arm = np.rot90(arm).copy()
        if height: height = height.transpose(Image.ROTATE_90)
    color.save(f"{out}/renk.jpg", quality=92)
    Image.fromarray(normal).save(f"{out}/normal.jpg", quality=94, subsampling=0)
    Image.fromarray(arm).save(f"{out}/arm.jpg", quality=90, subsampling=0)
    if height: height.save(f"{out}/yukseklik.jpg", quality=90)
    url = f"https://polyhaven.com/a/{i}" if src == "ph" else f"https://ambientcg.com/a/{i}"
    return ad, dict(id=i, url=url, yazar=", ".join(authors), boyut_m=dim)

if __name__ == "__main__":
    names = sys.argv[1:] or list(SPEC)
    p = f"{RAW}/dokular_bilgi.json"
    info = json.load(open(p)) if os.path.exists(p) else {}
    with ThreadPoolExecutor(3) as ex:
        for ad, d in ex.map(build, names):
            info[ad] = d; print(ad, d["boyut_m"], flush=True)
    json.dump(info, open(p, "w"), indent=1)
