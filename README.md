# ZEMHERİ

*Gece adını çağırana kapı açma.*

Birinci şahıs, hikâye odaklı bir gerilim ve korku oyunu. Windows için, Türkçe seslendirmeli ve altyazılı.

![ZEMHERİ ana menü](tasarim/ekran/menu.jpg)

22 Aralık 1994, zemherinin ilk gecesi. Yusuf, ölen ninesinin dağdaki konağını boşaltmak için kızı Elif ve köpekleri Karabaş'la gelmiştir. O arabada tekerleklere zincir takarken telsizden Elif'in sesi duyulur: *"Baba, kapıyı niye çalıyorsun?"*

Hikâye, Anadolu'nun kış söylencelerindeki **Karakoncolos**'tan esinlenir. Verdiğin karara göre iki farklı son vardır.

| | |
|---|---|
| ![Fenerli yol](tasarim/ekran/fenerler.jpg) | ![Evin önü](tasarim/ekran/ev.jpg) |
| ![Sobalı oda](tasarim/ekran/soba_odasi.jpg) | ![Tünel](tasarim/ekran/tunel.jpg) |

## Oyna

1. [Releases](../../releases/latest) sayfasından `ZEMHERI.exe` dosyasını indir (yaklaşık 1,2 GB). Kurulum yok.
2. Çift tıkla. İlk açılış bir dakikaya yakın sürebilir, sonrakiler hızlıdır.
3. Windows "bilgisayarınızı korudu" uyarısı gösterebilir, çünkü dosya dijital olarak imzalı değildir.

Kulaklıkla ve karanlık bir odada oynaman önerilir.

| Tuş | İşlev |
|---|---|
| W A S D | Yürü |
| Shift | Koş |
| Ctrl veya C | Çömel |
| E | Kullan, saklan |
| F | Fener |
| Sağ fare (basılı tut) | Nişan al |
| Sol fare | Fırlat |
| Q | Dinle |
| Boşluk | Engeli aş |
| Tab | Defter |
| Esc | Duraklat |

Oyun kolu da desteklenir. Görüntü kalitesi, ses, fare hassasiyeti ve altyazı Ayarlar'dan değişir.

**Sistem:** 64 bit Windows ve Vulkan destekli bir ekran kartı. RTX 3050 Ti (dizüstü, 4 GB) ile 1080p'de en ağır sahnede ortalama 61 kare/sn ölçüldü. Başka bir bilgisayarda denenmedi.

## Kaynaktan çalıştır

[Godot 4.8](https://godotengine.org/) ile `proje/project.godot` dosyasını aç. İlk açılışta dosyalar içe aktarılır, birkaç dakika sürebilir. Sonra F5.

| Klasör | İçinde |
|---|---|
| `proje/` | Godot projesi: betikler, modeller, dokular, sesler, testler |
| `araclar/` | Modelleri, dokuları ve sesleri üreten Python ve Blender betikleri (depoyu `~/Desktop/Oyun` klasöründe varsayar, oyunu açmak için gerekmez) |
| `tasarim/` | Tasarım notları ve diyaloglar (**hikâyeyi ele verir**) |

Otomatik oyuncu oyunu baştan sona oynar, iki son için `--son=a` ve `--son=b`:

```
godot --headless --fixed-fps 60 --path proje -- --test=pilot --son=a --gercek=1
```

## Kaynaklar ve lisanslar

Dokular, hazır modeller ve ses kayıtları CC0 lisanslıdır. Konuşmalar yapay seslendirmedir (VoxCPM2), gerçek bir kişinin sesi kopyalanmadı. Tam liste: [KAYNAKLAR.txt](KAYNAKLAR.txt)
