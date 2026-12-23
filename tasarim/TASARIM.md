# ZEMHERİ — Tasarım Belgesi

Birinci şahıs, hikayeli korku-gerilim. Süre 40-60 dk. Türkçe seslendirme + altyazı. Godot 4.8 (Forward+), Windows.

## Hikaye (tek paragraf)
22 Aralık 1994, zemherinin ilk gecesi. Karayolları işçisi Yusuf Karaca (41), ölen ninesi Zehra'nın dağdaki konağını
boşaltmak için kızı Elif (8) ve köpekleri Karabaş ile gelir. Yusuf arabada zincir takarken Elif telsizden sorar:
"Baba, kapıyı niye çalıyorsun?" Yusuf eve koşar, Elif yoktur. Evde Karakoncolos dolaşır: her sese ve her yüze girer.
1961'de aynı gece ağabeyi Hasan (10) kapının önünde donmuştur; ninesi "o değil" diyerek kapıyı açtırmamıştır.
Yusuf ahırda "Elif"i bulur, ama telsizdeki Elif hâlâ konuşmaktadır. İpucu: varlık kendi adını söyleyemez, "kara" diyemez.
Final: kapıda bir Elif, içeride bir Elif. Oyuncu kapıyı açar ya da açmaz.

## Gerçekler (tutarlılık için)
- Gerçek Elif baştan beri ARABADA kilitli. (İpucu: buz tutan camlar, "senin gibi kokuyor".) Karabaş yanında.
- Ahırdaki Elif sahte. İpuçları: "kara" hecesini hiç söylemez ("köpek" der), nefes buharı yok, omzundaki kar erimez,
  sobadan kaçar, o yanındayken yaratık hiç görünmez, Yusuf'un anlatmadığı şeyi bilir.
- Hasan'ın o geceki sesi gerçekti ("Karabaş yanımda" demişti).
- Soru kuralı: Karakoncolos sorarsa cevabın içinde "kara" geçmeli (Karaca, Karaağaç, Karagözüm, karanlık).

## Akış
| Bölüm | Yer | Ne olur |
|---|---|---|
| Prolog | Araba, patika | Telsiz konuşması, evin ışıkları söner, koşu |
| 1 Kapıdaki | Zemin kat, kiler | Elif'i ara, resim ve ayak izleri, kiler anahtarı (mutfak), yedek sigorta (kiler), Yusuf'un sesi telsizde, merdiven başında silüet |
| 2 Derleme | Zemin + üst kat | Sandık (şifre 0320, duran saat), Kaset 1, Hasan'ın sesi kapıda, yaratık eve girer: ilk gizlilik/kovalamaca, Kaset 2, ahır anahtarı |
| 3 Ahır | Fırtına, ahır | Fener ve ip hattı, sahte sesler, "Elif" bulunur, telsiz ikilemi, tasma + Hasan'ın odasının anahtarı |
| 4 Hasan'ın Odası | Üst kat, kiler, tünel | "Elif" sobanın yanında, Kaset 3 (itiraf), ışık gider, kilerde yaratık, tünelden büyük kovalamaca |
| 5 Eşik | Giriş holü | İki Elif, 5 sorudan 2'si, kapıyı aç / açma |
| Son A Sabah | Fırtına, araba | Kucakta Elif, Karabaş'ın havlamasını takip, üç soru, gün doğumu, Hasan'ın telsizi |
| Son B Zemheri | Araba | "Kimi?" |

## Mekanikler
- Hareket: ivmeli yürüme, koşma (nefes), çömelme, engel aşma, adım ritmine bağlı kamera, zemine göre ayak sesi.
- Etkileşim: E. Kapılar yavaş/hızlı açılır, koşarak çarpılır; çekmece, not, kaset, anahtar, kilit.
- Dinleme modu (Q basılı): ortam kısılır, yaratığın sesi ve yönü belirginleşir. Hareket yavaşlar.
- Fırlatma: şişe/taş al, sağ tıkla nişan, sol tıkla at. Yaratık sese gider.
- Saklanma: dolap ve yatak altı; içeride nefes tutma (Boşluk).
- Yaratık: görme konisi (ışık, çömelme, mesafe), duyma (zemin, hız, kapı), devriye, araştırma, kovalama, arama, dolap kontrolü.
- Soru anı: yakalayınca sorar; süre içinde "kara" içeren cevabı seçersen donar ve kaçarsın. Yanlışsa ölürsün.
- Jumpscare az: (1) kapı gözetleme deliği, (2) kilerde sigorta, (3) sahte Elif'in dönüşümü. Kalanı gerilim.

## Mekan ölçüleri (metre, Godot ekseni: X doğu, Y yukarı, Z güney; 1 birim = 1 m)
Ev dış ölçü 14 × 10, merkez (0,0,0). Zemin kat y=0, tavan 2.7. Üst kat y=3.0, tavan 2.6. Kiler y=-2.8, tavan 2.4.
- Hol: x -1.5..1.5, z -5..5. Ön kapı güney (z=5), arka kapı kuzey (z=-5). Merdiven batı duvarında.
- Soba odası: x 1.5..7, z 0..5. Mutfak: x 1.5..7, z -5..0. İkisi arasında kapı (döngü).
- Ninenin odası: x -7..-1.5, z 0..5. Sandık odası/kiler girişi: x -7..-1.5, z -5..0. Aralarında kapı (döngü).
- Üst: hol; Hasan'ın odası (güneybatı, kilitli), misafir odası (güneydoğu), dokuma odası (kuzeydoğu, misafirle bağlantılı), hamam/sandık (kuzeybatı).
- Kiler: x -7..1.5, z -5..2; batıya tünel → ahır (x -28..-18, z -11..-3).
- Ön bahçe z 5..26, kapı z=27, patika, yol ve araba z≈52. Kuyu (9,0,13). Mezarlık (-13,0,14).

## Görsel hedef
Gerçekçi PBR. Soğuk mavi dış, sıcak lamba içi, siyah ama okunabilir gölgeler. Volumetrik sis, kar, kumlu film dokusu.
Hedef: RTX 3050 Ti 4 GB'da 1080p 60 fps (FSR ölçekleme ile). Doku 1K-2K. VRAM bütçesi 2.5 GB.

## Varlık kuralları
- Yalnız CC0 / kamu malı veya kendi ürettiğimiz. Her indirilen dosya `KAYNAKLAR.txt` için kaynak + lisansla listelenir.
- Dosya adları ASCII, küçük harf, alt çizgi. GLB: metre, +Y yukarı, ön yüz +Z (Godot'ta model ileri yönü), pivot tabanda.
