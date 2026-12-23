"""Last step: move textures used by several GLBs into modeller/hazir/_ortak (external URI), drop the
copies Godot extracted from the old embedded versions, and write proje/veri/modeller.json."""
import glob, hashlib, struct, collections, re
from ortak import *
HAZIR = f"{PROJE}/modeller/hazir"

def read_glb(p):
    b = open(p, "rb").read()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    rest = 20 + n
    m = struct.unpack_from("<I", b, rest)[0] if rest < len(b) else 0
    return j, b[rest + 8: rest + 8 + m]

def write_glb(p, j, bin_):
    js = json.dumps(j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
    bin_ += b"\0" * (-len(bin_) % 4)
    with open(p, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(bin_)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(bin_), 0x004E4942) + bin_)

def view(j, bin_, i):
    v = j["bufferViews"][i]; o = v.get("byteOffset", 0)
    return bin_[o:o + v["byteLength"]]

def main():
    files = sorted(glob.glob(f"{HAZIR}/*/*.glb"))
    use = collections.Counter()
    for p in files:
        j, bin_ = read_glb(p)
        for h in {hashlib.sha1(view(j, bin_, im["bufferView"])).hexdigest() for im in j.get("images", []) if "bufferView" in im}:
            use[h] += 1
    os.makedirs(f"{HAZIR}/_ortak", exist_ok=True)
    for p in files:
        j, bin_ = read_glb(p)
        drop = set()
        for im in j.get("images", []):
            if "bufferView" not in im: continue
            data = view(j, bin_, im["bufferView"]); h = hashlib.sha1(data).hexdigest()
            if use[h] < 2: continue
            ext = "png" if im["mimeType"] == "image/png" else "jpg"
            stem = re.sub(r"[^a-z0-9_]+", "_", im.get("name", "doku").lower()).strip("_")[:40]
            fn = f"{stem}_{h[:8]}.{ext}"
            if not os.path.exists(f"{HAZIR}/_ortak/{fn}"):
                open(f"{HAZIR}/_ortak/{fn}", "wb").write(data)
            drop.add(im.pop("bufferView")); im["uri"] = "../_ortak/" + fn; im.pop("mimeType")
        if not drop: continue
        new, remap, out = [], {}, bytearray()
        for i, v in enumerate(j["bufferViews"]):
            if i in drop: continue
            data = view(j, bin_, i); out += b"\0" * (-len(out) % 4)
            v = dict(v, byteOffset=len(out)); out += data
            remap[i] = len(new); new.append(v)
        for a in j.get("accessors", []):
            if "bufferView" in a: a["bufferView"] = remap[a["bufferView"]]
        for im in j.get("images", []):
            if "bufferView" in im: im["bufferView"] = remap[im["bufferView"]]
        j["bufferViews"] = new; j["buffers"] = [{"byteLength": len(out)}]
        write_glb(p, j, bytes(out))
    # textures Godot had extracted next to GLBs that no longer embed them
    for p in files:
        d, base = os.path.dirname(p), os.path.basename(p)[:-4]
        j, _ = read_glb(p)
        keep = {f"{base}_{im.get('name')}" for im in j.get("images", []) if "bufferView" in im}
        for f in glob.glob(f"{d}/{base}_*"):
            name = os.path.basename(f)
            if base + "_lod1" in name and not base.endswith("_lod1"): continue
            stem = name.removesuffix(".import")
            if stem.endswith((".png", ".jpg")) and os.path.splitext(stem)[0] not in keep:
                os.remove(f)
    info = {}
    for part in ("modeller_kisim", "agac_kisim", "prop_kisim"):
        info.update(json.load(open(f"{RAW}/{part}.json", encoding="utf-8")))
    out = {}
    for name in sorted(info):
        v = info[name]; p = v["yol"].replace("res://", PROJE + "/")
        assert os.path.exists(p), p
        v["mb"] = round(os.path.getsize(p) / 1e6, 2)
        if v.get("kaynak") and not v["kaynak"].startswith("kendi"): v["kaynak"] = "polyhaven.com/a/" + v["kaynak"].split("/")[-1]
        out[name] = v
    os.makedirs(f"{PROJE}/veri", exist_ok=True)
    json.dump(out, open(f"{PROJE}/veri/modeller.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    extra = set(os.path.basename(f)[:-4] for f in files) ^ set(out)
    total = sum(os.path.getsize(f) for f in glob.glob(f"{HAZIR}/**/*", recursive=True) if os.path.isfile(f) and not f.endswith(".import"))
    print("models", len(out), "glb files", len(files), "mismatch", extra, "shared textures", len(os.listdir(f"{HAZIR}/_ortak")), "total MB", round(total / 1e6))
main()
