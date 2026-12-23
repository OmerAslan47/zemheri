extends Node
## Oyunun ortak durumu: envanter, bayraklar, kayit, gurultu olaylari.

signal gurultu(konum: Vector3, yaricap: float, tur: String)
signal envanter_degisti
signal gorev_degisti(metin: String)

const KAYIT := "user://kayit.json"
var oyuncu: Oyuncu
var yaratik: Yaratik
var dunya: Dunya
var arayuz: Arayuz
var hikaye: Hikaye

var bolum := 0
var bayrak := {}
var envanter: Array[String] = []
var sise := 0
var gorev := ""
var defter: Array[Dictionary] = []   # okunan notlar
var kural_biliniyor := false          # "kara" kurali: soru sorulunca cevap hakki
var otomatik := false                 # test pilotu
var otomatik_kayit := false           # pilot kayittan devami denerken kayit da yazilir
var gercek_sure := false              # pilot: konusmalar atlanmaz, gercek uzunlukta akar

const ESYA_AD := {
	"anahtar_kiler": "Kiler anahtarı", "sigorta": "Yedek sigorta", "anahtar_ahir": "Ahır anahtarı",
	"anahtar_hasan": "Hasan'ın odasının anahtarı", "kaset_1": "Kaset 1", "kaset_2": "Kaset 2", "kaset_3": "Kaset: \"Yusuf'a\"",
}

func ses_cikar(konum: Vector3, yaricap: float, tur := "adim") -> void:
	gurultu.emit(konum, yaricap, tur)

func al(ad: String) -> void:
	if ad not in envanter: envanter.append(ad)
	envanter_degisti.emit()
	if arayuz: arayuz.bildir(ESYA_AD.get(ad, ad))

func var_mi(ad: String) -> bool:
	return ad in envanter

func birak(ad: String) -> void:
	envanter.erase(ad); envanter_degisti.emit()

func gorev_ver(m: String) -> void:
	if gorev == m: return
	gorev = m; gorev_degisti.emit(m)

func sifirla() -> void:
	bolum = 0; bayrak = {}; envanter = []; sise = 0; gorev = ""; defter = []; kural_biliniyor = false

func kaydet(b: int) -> void:
	bolum = b
	if otomatik and not otomatik_kayit: return
	var d := {"bolum": b, "bayrak": bayrak, "envanter": envanter, "sise": sise, "defter": defter, "kural": kural_biliniyor}
	var f := FileAccess.open(KAYIT, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(d))
	if arayuz: arayuz.kayit_goster()

func kayit_var() -> bool:
	return kayit_oku().has("bolum")

func kayit_oku() -> Dictionary:
	if not FileAccess.file_exists(KAYIT): return {}
	var d = JSON.parse_string(FileAccess.get_file_as_string(KAYIT))
	return d if d is Dictionary else {}

func kayittan_yukle() -> void:
	var d := kayit_oku()
	bolum = int(d.get("bolum", 0)); bayrak = d.get("bayrak", {}); sise = int(d.get("sise", 0)); kural_biliniyor = d.get("kural", false)
	envanter.assign(d.get("envanter", [])); defter.assign(d.get("defter", []))
