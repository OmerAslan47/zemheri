"""diyalog_kaynak.txt -> proje/veri/diyalog.json ; 'kara' kuralini denetler."""
import json, pathlib, sys
kok = pathlib.Path(__file__).resolve().parent.parent
satirlar, hata = {}, []
for no, s in enumerate((kok/"tasarim/diyalog_kaynak.txt").read_text("utf-8").splitlines(), 1):
    if not s.strip() or s.startswith("#"): continue
    p = [x.strip() for x in s.split("|")]
    if len(p) != 5: hata.append(f"satir {no}: 5 alan yok"); continue
    kid, kar, kanal, ton, metin = p
    if kid in satirlar: hata.append(f"tekrar id {kid}")
    if (kar == "sahte" or kar.startswith("yaratik")) and "kara" in metin.lower(): hata.append(f"KARA kurali bozuk: {kid}: {metin}")
    satirlar[kid] = dict(karakter=kar, kanal=kanal, ton=ton, metin=metin)
if hata: print("\n".join(hata)); sys.exit(1)
(kok/"proje/veri/diyalog.json").write_text(json.dumps(satirlar, ensure_ascii=False, indent=1), "utf-8")
say = {}
for v in satirlar.values(): say[v["karakter"]] = say.get(v["karakter"], 0) + 1
print(len(satirlar), "satir", say)
