"""KAYNAKLAR.txt uretir: tasarim/kaynak_*.md + yazi tipi ve motor lisans metinleri (tasarim/lisans)."""
import glob
import os
import re

K = os.path.expanduser("~/Desktop/Oyun").replace("\\", "/")

GIRIS = """ZEMHERİ - KAYNAKLAR VE LİSANSLAR

Hikâye, kod, mekân ve özel modeller bu oyun için üretildi. Konuşma sesleri yapay
seslendirmedir (VoxCPM2, OpenBMB, Apache-2.0 lisansı); ses karakterleri yazılı tariften
tasarlandı, gerçek bir kişinin sesi kopyalanmadı.

Esin kaynağı (Karakoncolos anlatıları; metin ya da görsel alınmadı):
  https://kureansiklopedi.com/tr/detay/karakoncolos-312b9
  https://godsandmonsters.info/karakoncolos/
  istiklal.com.tr, "Karakoncolos" galerisi

Ayrıca: proje/ses/efekt/tus.ogg (arayüz tıkı) ve proje/dokular/hikaye/eski_foto_*.png
(oyunun kendi görüntülerinden sepya fotoğraf) bu oyun için üretildi.
"""

YAZILAR = [
    ("Cormorant Garamond", "Copyright 2015 The Cormorant Project Authors (github.com/CatharsisFonts/Cormorant)"),
    ("Courier Prime", "Copyright 2015 The Courier Prime Project Authors (https://github.com/quoteunquoteapps/CourierPrime)"),
    ("Caveat", "Copyright 2014 The Caveat Project Authors (https://github.com/googlefonts/caveat)"),
    ("Alegreya Sans", "Copyright 2013 The Alegreya Sans Project Authors (https://github.com/huertatipografica/Alegreya-Sans)"),
]


def oku(yol):
    with open(yol, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n").strip()


def baslik(ad):
    return "\n\n" + "=" * 78 + "\n" + ad + "\n" + "=" * 78 + "\n\n"


parcalar = [GIRIS.strip()]
for yol in sorted(glob.glob(K + "/tasarim/kaynak_*.md")):
    parcalar.append(baslik(os.path.basename(yol)[7:-3].replace("_", " ").upper()) + oku(yol))

ofl = oku(K + "/tasarim/lisans/OFL.txt")
ofl = ofl[ofl.index("-----"):]
parcalar.append(baslik("YAZI TİPLERİ (SIL Open Font License 1.1)")
                + "\n".join(f"{ad}: {hak}" for ad, hak in YAZILAR) + "\n\n" + ofl)
parcalar.append(baslik("OYUN MOTORU: GODOT ENGINE (MIT) VE İÇİNDEKİ BİLEŞENLER") + oku(K + "/tasarim/lisans/godot.txt"))

with open(K + "/KAYNAKLAR.txt", "w", encoding="utf-8-sig", newline="\r\n") as f:
    f.write("".join(parcalar) + "\n")
metin = oku(K + "/KAYNAKLAR.txt")
print("KAYNAKLAR.txt", len(metin.splitlines()), "satir,", len(glob.glob(K + "/tasarim/kaynak_*.md")), "kaynak listesi")
yasak = re.findall(r"kenney|opengameart|bigsoundbank", metin, re.I)
print("engelli site izi:", yasak or "yok")
