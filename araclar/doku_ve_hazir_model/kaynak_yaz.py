"""Write tasarim/kaynak_doku_ve_hazir_model.md and print size / VRAM figures."""
import os
import glob
from ortak import *
from dokular_indir import SPEC
from model_liste import M
tex = json.load(open(f"{RAW}/dokular_bilgi.json"))
au = json.load(open(f"{RAW}/model_yazar.json"))
L = ["# Doku ve hazır model kaynakları", "",
     "Hepsi CC0 1.0. Lisans sayfaları: https://polyhaven.com/license ve https://docs.ambientcg.com/license/",
     "İndirilen dosyalar düzenlendi (renk ayarı, döndürme, ARM paketleme, decimate, cam malzemesi, kar örtüsü).", "",
     "## Dokular (proje/dokular)", "", "| Dosya | Kaynak | Yazar | Lisans |", "|---|---|---|---|"]
for ad in SPEC:
    v = tex[ad]; L.append(f"| {ad} | {v['url']} | {v['yazar']} | CC0 |")
L += ["", "## Gökyüzü", "", "| Dosya | Kaynak | Yazar | Lisans |", "|---|---|---|---|"]
for f, i in (("gece.hdr", "overcast_soil_puresky"), ("safak.hdr", "snow_field_puresky")):
    a = S.get(f"https://api.polyhaven.com/info/{i}", timeout=60).json().get("authors", {})
    L.append(f"| {f} | https://polyhaven.com/a/{i} | {', '.join(a)} | CC0 |")
L += ["", "## Modeller (proje/modeller/hazir)", "", "| Dosya | Kaynak | Yazar | Lisans |", "|---|---|---|---|"]
for row in M:
    ad, i = row[:2]; L.append(f"| {ad} | https://polyhaven.com/a/{i} | {au.get(i, '')} | CC0 |")
a = S.get("https://api.polyhaven.com/info/fir_tree_01", timeout=60).json().get("authors", {})
L.append(f"| cam_karli_* (yalnız ince dal dokusu) | https://polyhaven.com/a/fir_tree_01 | {', '.join(a)} | CC0 |")
L += ["", "## Kendi ürettiklerimiz (üçüncü taraf çizim yok)", "",
      "kilim_1, kilim_2, saman, cam_buzlu, pencere_kir, dantel, iz_ayak, iz_ayak_sol, iz_ayak_kar, iz_ayak_kar_sol, araba_cam (kırağı, koltuk, ayna, göz), iz_tirnak, kir_leke_1..3, kar_iz, kagit_1..3;",
      "kutuk, odun_1, odun_2, odun_yigini, cuval_1, cuval_2, ip_kangal, yaba, cam_karli_*, agac_ciplak_*, cali_karli_*",
      "(ağaç kabuğu, kumaş, ahşap ve demir yüzeylerinde yukarıdaki CC0 dokular kullanıldı; saman zemini toprak_zemin üstüne çizildi)."]
open(os.path.expanduser("~/Desktop/Oyun/tasarim/kaynak_doku_ve_hazir_model.md").replace("\\", "/"), "w", encoding="utf-8").write("\n".join(L) + "\n")

def vram(paths):
    n = 0; t = 0
    for p in paths:
        w, h = Image.open(p).size
        n += 1; t += w * h * 1.0 * 4 / 3          # BC7 / BC3 / BC5 = 1 byte per texel, plus mips
    return n, t / 2 ** 20
def disk(d): return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs if not f.endswith(".import")) / 1e6
D = f"{PROJE}/dokular"
mine = [d for d in os.listdir(D) if d not in ("hikaye", "gokyuzu")]
paths = [p for d in mine for p in glob.glob(f"{D}/{d}/*") if p.endswith((".png", ".jpg")) and "yukseklik" not in p and "puruz" not in p]
print("textures: sets", len(mine), "disk MB %.0f" % sum(disk(f"{D}/{d}") for d in mine), "maps, VRAM MB", vram(paths))
print("pbr set (3 maps) VRAM MB at 2K %.1f, at 1K %.1f" % (3 * 2048 * 2048 * 4 / 3 / 2 ** 20, 3 * 1024 * 1024 * 4 / 3 / 2 ** 20))
H = f"{PROJE}/modeller/hazir"
import struct
uniq = {}
for p in glob.glob(f"{H}/*/*.glb"):
    b = open(p, "rb").read(); n = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + n])
    for im in j.get("images", []):
        if "uri" in im: uniq[im["uri"]] = Image.open(os.path.join(os.path.dirname(p), im["uri"])).size
        else:
            v = j["bufferViews"][im["bufferView"]]; o = 28 + n + v.get("byteOffset", 0)
            uniq[(p, im["bufferView"])] = Image.open(io.BytesIO(b[o:o + v["byteLength"]])).size
print("model textures: unique", len(uniq), "VRAM MB if all loaded %.0f" % (sum(w * h * 4 / 3 for w, h in uniq.values()) / 2 ** 20))
print("models disk MB %.0f" % disk(H), "sky MB %.0f" % disk(f"{D}/gokyuzu"))
