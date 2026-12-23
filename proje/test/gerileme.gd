extends Node
## Kod incelemesinde bulunan hatalarin gerileme testi (inceleme numaralariyla).
## --yalniz=1,5,13 ile tek tek kosar. Kendi veri klasoruyle kosturun (APPDATA degistirilerek).
var ana: Node
var o: Oyuncu
var y: Yaratik
var d: Dunya
var a: Arayuz
var hata := 0
var yalniz: PackedStringArray = []

func h() -> Hikaye: return Oyun.hikaye
func ok(ad: String, k: bool, n := "") -> void:
	print("[%s] %s %s" % ["GECTI" if k else "KALDI", ad, n]); if not k: hata += 1
func bekle(s: float) -> void: for i in maxi(1, int(s * 60)): await get_tree().physics_frame
func kosul(k: Callable, sure := 30.0) -> bool:
	for i in int(sure * 60):
		if k.call(): return true
		await get_tree().physics_frame
	return false
func birak() -> void:
	for x in ["ileri", "zipla", "dinle", "fener", "etkiles"]: Input.action_release(x)
func yalin(n: int) -> void:
	## hikaye sahneleri calismadan n. bolumun dunyasini kurar
	birak(); get_tree().paused = false; a.temizle(); Ses.sus()
	var k: Hikaye = ana._yeni_hikaye(); k.o = o; k.d = d; k.y = y; k.a = a; k.yer = d.yer; k.ortam_serbest = false
	Oyun.sifirla(); Oyun.bolum = n; Oyun.otomatik = true; k.dunyayi_kur(n); a.oyunda = true; a.karart(0.0, 0.01); await bekle(0.3)
func bolum(n: int, envanter: Array = [], bayrak := {}) -> void:
	birak(); get_tree().paused = false
	Oyun.sifirla(); Oyun.bolum = n; Oyun.otomatik = true; Oyun.envanter.assign(envanter); Oyun.bayrak.merge(bayrak, true); Oyun.kural_biliniyor = n > 3
	await ana.baslat(n); await bekle(0.3)
func saklanma(tur: String) -> Array:
	return get_tree().get_nodes_in_group("saklanma").filter(func(s): return s.tur == tur)
func saklan(s: Saklanma) -> void:
	s.bosalt()      # onceki testten dolu kalmasin
	var p: Vector3 = s.cikis.global_position; o.isinla(p, 0.0); await bekle(0.2); await s.etkiles(o); await bekle(0.2)
	if not o.sakli_mi(): ok("saklanma kurulumu", false, "durum=%d" % o.durum)
func kisi_sayisi() -> int: return d.yer.get_children().filter(func(c): return c is Kisi and not c.is_queued_for_deletion()).size()
func engeller() -> Array: return d.yer.get_children().filter(func(c): return c is Engel)
func esc() -> void:
	for bas in [true, false]:
		var e := InputEventKey.new(); e.physical_keycode = KEY_ESCAPE; e.keycode = KEY_ESCAPE; e.pressed = bas
		Input.parse_input_event(e); await get_tree().process_frame; await get_tree().process_frame

func _ready() -> void:
	ana = get_parent(); o = Oyun.oyuncu; y = Oyun.yaratik; d = Oyun.dunya; a = Oyun.arayuz
	Oyun.otomatik = true
	if ana.arg.has("yalniz"): yalniz = ana.arg.yalniz.split(",")
	await bekle(1.5)
	for no in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "11", "12", "13", "14", "15", "16", "17", "18", "20", "22", "25", "26", "27", "28", "30", "31", "ek"]:
		if yalniz.is_empty() or no in yalniz: print("--- ", no); await call("t" + no)
	print("[test] gerileme BITTI hata=", hata); get_tree().quit(1 if hata else 0)

func t1() -> void:
	for i in 3:
		await yalin(3); var s: Saklanma = saklanma("yatak")[i]; var taban: float = s.cikis.global_position.y
		await saklan(s)
		Oyun.kural_biliniyor = true; y.soru_hakki = true; y._soru_sira = 0; h().set_meta("sec", 1)
		var disa := (s.cikis.global_position - s.global_position); disa.y = 0
		y.ortaya_cik(s.cikis.global_position + disa.normalized() * 0.8, 0.0); s.zorla_ac(); s.bosalt(); y._yakala()
		var oldu := await kosul(func(): return y.durum == Yaratik.D.DON, 10.0)
		await bekle(3.0)
		var m := Vector2(y.global_position.x - o.global_position.x, y.global_position.z - o.global_position.z).length()
		ok("1 yatak %d: dogru cevaptan sonra yerde" % i, oldu and absf(o.global_position.y - taban) < 0.4 and o.durum == Oyuncu.Durum.SERBEST, "y=%.2f taban=%.2f" % [o.global_position.y, taban])
		ok("1 yatak %d: yaratik dibinde degil" % i, m > 0.95, "%.2f m" % m)

func t2() -> void:
	await yalin(3)
	for k in [[Vector3(-5.2, 3.05, -0.6), deg_to_rad(247.5), "ust kat"], [Vector3(2.0, 0.05, -3.8), 0.0, "mutfak"], [Vector3(2.6, 0.05, 3.8), PI, "soba odasi"]]:
		o.isinla(k[0], k[1]); await bekle(0.3); var e := o.engel_bul()
		ok("2 duvardan atlanmiyor: " + k[2], e.is_empty(), "son=%s" % e.get("son", ""))
	var i := 0
	for k in [[Vector3(-11.7, -2.75, -1.0), PI / 2], [Vector3(-17.0, -2.75, -4.7), 0.0], [Vector3(-25.6, -2.75, -9.5), PI / 2]]:
		o.isinla(k[0], k[1]); await bekle(0.3); var e := o.engel_bul()
		ok("2 tunel engeli %d hala asiliyor" % i, not e.is_empty(), "p=%s" % o.global_position); i += 1

func t3() -> void:
	await yalin(3); o.isinla(Vector3(4.2, 0.05, 2.5), 0.0); await bekle(0.2)
	Oyun.otomatik = false; a.oku("Deneme", "metin"); await bekle(0.8)
	Oyun.kural_biliniyor = true; y.soru_hakki = true; y._soru_sira = 0
	y.ortaya_cik(Vector3(4.2, 0.02, 4.0), 0.0); y._yakala(); await bekle(1.6)
	if a._okunuyor: a._okundu.emit()      # oyuncu soru ekrandayken E'ye basar
	await bekle(0.6); a._secildi.emit(1); await bekle(1.0)
	ok("3 notta yakalaninca kontrol donuyor", o.kontrol and not a._okunuyor and o.durum == Oyuncu.Durum.SERBEST, "kontrol=%s" % o.kontrol)
	Oyun.otomatik = true; y.gizle()

func t4() -> void:
	await yalin(3); await saklan(saklanma("dolap")[0])
	var kez := 0; var once := false; Input.action_press("zipla")
	for i in 27 * 60:
		await get_tree().process_frame
		if o.nefes_tutuyor and not once: kez += 1
		once = o.nefes_tutuyor
	Input.action_release("zipla")
	ok("4 basili tutunca nefes bir kez tutuluyor", kez == 1, "%d kez" % kez)

func t5() -> void:
	await yalin(3); var k: Kapi = d.kapi["soba"]; o.isinla(Vector3(4.2, 0.05, 2.5), 0.0); await bekle(0.2)
	y.ortaya_cik(Vector3(0.6, 0.02, 2.5), 0.0); y.durum = Yaratik.D.KAPIDA; y._kapi = k; y._kapi_sure = 0.0; y.set_meta("onceki", Yaratik.D.KOVALA)
	Oyun.ses_cikar(y.global_position + Vector3(1, 0, 0), 11.0, "adim")
	ok("5 kapidayken adim sesi kovalamayi iptal etmiyor", y.durum == Yaratik.D.KAPIDA, "durum=%d" % y.durum); y.gizle()

func t6() -> void:
	await yalin(3); await saklan(saklanma("dolap")[0])
	Input.action_press("fener"); await bekle(0.1); Input.action_release("fener"); await bekle(0.1)
	ok("6 saklanirken fener acilmiyor", not o.fener_acik)

func t7() -> void:
	await bolum(5); await bekle(0.5); var bir := kisi_sayisi()
	await bolum(5); await bekle(0.5); var iki := kisi_sayisi()
	await yalin(0)
	ok("7 eski Elif/Karabas silinir", bir == 1 and iki == 1 and kisi_sayisi() == 0, "%d %d %d" % [bir, iki, kisi_sayisi()])

func t8() -> void:
	await bolum(2); var k: Kapi = d.kapi["on"]; o.isinla(Vector3(0.1, 0.05, 4.0), PI); await bekle(0.2)
	k.etkiles(o); await bekle(0.3); k.etkiles(o); await bekle(1.5)
	ok("8 ikinci bolumde on kapidan cikilmiyor", not k.acik_mi(), "aci=%.2f" % k.aci)
	# yine de disarida kalmissa: iceri girebilir, kapi calmasi onu beklemeden baslamaz
	await bolum(2); k = d.kapi["on"]; o.isinla(Vector3(0.1, 0.05, k.merkez().z + 1.5), 0.0); await bekle(0.2)
	k.etkiles(o); await bekle(0.3); k.etkiles(o); await bekle(1.5)
	ok("8 disarida kalan kapiyi acabilir", k.acik_mi(), "aci=%.2f surgulu=%s" % [k.aci, k.surgulu])
	await yalin(3); o.isinla(Vector3(0.1, 0.05, k.merkez().z + 1.5), 0.0); h().k3(); await bekle(4.0)
	k = d.kapi["on"]; ok("8 disaridayken kapi calmaz", Oyun.gorev != "Kapı çalıyor" and k.kapali_mesaj == "", Oyun.gorev)
	o.isinla(Vector3(0.1, 0.05, k.merkez().z - 1.5), PI); await bekle(0.5)
	ok("8 iceri girince kapi calar", Oyun.gorev == "Kapı çalıyor", Oyun.gorev)

func t9() -> void:
	await yalin(3); var bitti := [false]
	var bekleyen := func(): await h().bekle_kosul(func(): return false, 1.0); bitti[0] = true
	bekleyen.call(); get_tree().paused = true; await bekle(3.0)
	ok("9 duraklatinca sure islemez", not bitti[0]); get_tree().paused = false; await bekle(1.5); ok("9 devam edince isler", bitti[0])
	await bolum(8)
	var geldi := await kosul(func(): return Oyun.gorev == "Karar ver", 90.0)
	get_tree().paused = true; await bekle(55.0)
	ok("9 karar ani duraklatmada beklenir", geldi and not h()._im.has("kapali"), "gorev=%s" % Oyun.gorev); get_tree().paused = false; await yalin(3)

func t11() -> void:
	await bolum(6); await bekle(0.5)
	ok("11 altinci bolumde soba sonuk baslar", not d.yer.soba_isik.visible and not d.yer.soba_ates.emitting)

func t12() -> void:
	await bolum(6, ["anahtar_hasan"]); await bekle(0.5); var k: Kapi = d.kapi["hasan"]
	k.etkiles(o); k.etkiles(o); await bekle(1.2)
	ok("12 soba yanmadan Hasan'in odasi acilmiyor", not k.acik_mi(), "mesaj=%s" % k.kapali_mesaj)
	# gorev "odasina bak" dedigi anda kapi acilmali (gercek uzunlukta konusmalar surerken de)
	o.isinla(Vector3(3.4, 0.05, 2.3), 0.0); await bekle(0.5); h()._im["soba_yakildi"] = 1
	var geldi := await kosul(func(): return "odasına bak" in Oyun.gorev, 60.0)
	ok("12 gorev geldiginde kapi kilidi yalniz anahtar", geldi and k.kapali_mesaj == "", "gorev=%s mesaj=%s" % [Oyun.gorev, k.kapali_mesaj])

func t13() -> void:
	await yalin(4); Oyun.otomatik = false; d.yer.teyp_calisiyor = true
	h().de("b2_07"); await bekle(0.5); var once := Ses.konusuyor()
	d.yer.teyp_calisiyor = false; await bekle(0.3)
	ok("13 kaset calarken hikaye satiri bekler", not once and Ses.konusuyor(), "once=%s sonra=%s" % [once, Ses.konusuyor()])
	Ses.sus(); await yalin(3); Oyun.al("kaset_2"); d.yer._teyp_cal(); await bekle(0.2)
	ok("13 kapi calinirken kaset calinmaz", not d.yer.teyp_calisiyor)

func t14() -> void:
	for n in [1, 9]:
		await yalin(n); d.kapi["on"].ayarla(100); var p := Vector3(0.0, 0.0, 23.5); p.y = d.yukseklik(p.x, p.z) + 0.1
		o.isinla(p, PI); await bekle(0.3); Input.action_press("ileri"); await bekle(3.0); Input.action_release("ileri")
		if n == 1: ok("14 birinci bolumde bahce kapisindan cikilmiyor", o.global_position.z < 25.3, "z=%.2f" % o.global_position.z)
		else: ok("14 dokuzuncu bolumde cikilir", o.global_position.z > 27.0, "z=%.2f" % o.global_position.z)

func t15() -> void:
	await yalin(7); var l := engeller()
	for g: Engel in l: g.parcala(Vector3(-1, 0, 0))
	d.yer.dinamik_kur(7); await bekle(0.2)
	ok("15 tunel engelleri geri gelir", l.all(func(g): return g.collision_layer == 64 and not g.parcalandi and g.get_children().any(func(c): return c is Node3D and not c is CollisionShape3D and c.visible)), "%d engel" % l.size())

func t16() -> void:
	await bolum(6, ["anahtar_hasan"]); o.isinla(Vector3(3.4, 0.05, 2.3), 0.0); await bekle(3.0); h()._im["soba_yakildi"] = 1
	await kosul(func(): return "Hasan'ın odasına" in Oyun.gorev, 30.0)
	o.isinla(Vector3(-3.0, 3.05, 2.0), 0.0); await kosul(func(): return "kaseti" in Oyun.gorev, 30.0)
	Oyun.al("kaset_3"); await kosul(func(): return "teyb" in Oyun.gorev, 30.0)
	h()._im["kaset3_calisti"] = 1; h()._im["kaset3_bitti"] = 1; await bekle(3.0)
	ok("16 odadan uzaktayken sahne baslamaz", Oyun.bolum == 6, "bolum=%d gorev=%s" % [Oyun.bolum, Oyun.gorev])
	o.isinla(Vector3(-4.0, 0.05, 2.2), -1.6); await bekle(2.0)
	ok("16 odaya donunce baslar", Oyun.bolum == 7, "bolum=%d" % Oyun.bolum)

func t17() -> void:
	await bolum(7, ["kaset_2", "kaset_3"], {"k7_isik": true}); d.kapi["arka"].ayarla(100); await bekle(3.0)
	ok("17 kovalamada arka kapi kapali", not d.kapi["arka"].acik_mi()); await yalin(3)

func t18() -> void:
	ok("18 sandik notu kasetle uyumlu", "sustuğu" in Notlar.N.sandik[1])

func t20() -> void:
	await bolum(0); await bekle(1.0); await bolum(0); await bekle(1.0)
	ok("20 radyo ust uste binmez", d.yer.araba_goz.get_child_count() <= 2, "%d" % d.yer.araba_goz.get_child_count())
	await yalin(3); h().kaset(2); await bekle(2.5); await yalin(3); await bekle(0.2)
	ok("20 teyp cizirtisi kalmaz", d.yer.teyp_dugum.get_child_count() == 0, "%d" % d.yer.teyp_dugum.get_child_count())

func t22() -> void:
	await yalin(3); a.karart(1.0, 0.01); await bekle(0.2); a.duraklat_menu(); await bekle(0.1)
	ok("22 duraklatma menusu karartmanin ustunde", a._menu.get_index() > a._kara.get_index()); a._surdur(); a.karart(0.0, 0.01)

func t25() -> void:
	await yalin(3); Oyun.otomatik = false
	# gercekte bildirim kokten yayilir: o sirada dugum eklenemez
	get_tree().root.propagate_notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT); await bekle(0.2)
	ok("25 pencere odagi gidince durur ve menu gorunur", get_tree().paused and is_instance_valid(a._menu) and a._menu.is_inside_tree()); a._surdur()
	var sonuc := [99]; var soran := func(): sonuc[0] = await a.sec(["a", "b"], 2.0)
	soran.call(); await bekle(0.3); a.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT); await bekle(3.0)
	ok("25 sureli secim odak yokken beklenir", sonuc[0] == 99 and get_tree().paused, "sonuc=%d" % sonuc[0])
	a.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN); await bekle(3.0)
	ok("25 odak gelince surer", sonuc[0] == -1 and not get_tree().paused, "sonuc=%d" % sonuc[0]); Oyun.otomatik = true

func t26() -> void:
	await yalin(3); Oyun.otomatik = false; a.dusun("İkisine de aynı şeyi sorabilirim. Vakit az.", 30.0)
	a.sec(["bir", "iki", "uc", "dort", "bes"]); await bekle(0.3)
	var alt := a._alt_kutu.get_global_rect(); var sec := a._sec.get_global_rect()
	ok("26 altyazi secim dugmelerinin ustunde", alt.end.y <= sec.position.y, "alt=%s sec=%s" % [alt, sec])
	a._secildi.emit(0); await bekle(0.3); ok("26 secimden sonra altyazi yerine doner", absf(a._alt_kutu.offset_top + 92.0) < 1.0, str(a._alt_kutu.offset_top)); Oyun.otomatik = true

func t27() -> void:
	await yalin(3); Oyun.otomatik = false; Oyun.defter.assign([{"baslik": "Deneme notu", "metin": "x", "stil": "el", "resim": ""}]); o.kontrol = false
	a.duraklat_menu(); a.defter_menu(); await bekle(0.2)
	for b: Button in a._menu.find_children("*", "Button", true, false): if b.text == "Deneme notu": b.pressed.emit(); break
	await bekle(0.8); var durdu := get_tree().paused; a._okundu.emit(); await bekle(0.6)
	ok("27 defterden not okurken oyun durur", durdu and get_tree().paused and is_instance_valid(a._menu), "durdu=%s sonra=%s" % [durdu, get_tree().paused])
	a._surdur(); Oyun.otomatik = true; o.kontrol = true

func t28() -> void:
	await yalin(3); Input.action_press("dinle"); await bekle(0.3); var acik := Ses.dinleme_hedef == 1.0
	await saklan(saklanma("dolap")[0]); Input.action_release("dinle"); await bekle(0.3)
	ok("28 dinleme saklanirken takili kalmaz", acik and Ses.dinleme_hedef == 0.0, "hedef=%.1f" % Ses.dinleme_hedef)
	Input.action_press("dinle"); await bekle(0.3); ok("28 saklanirken dinlenebilir", Ses.dinleme_hedef == 1.0); Input.action_release("dinle")

func t30() -> void:
	await yalin(3); var s: Saklanma = saklanma("dolap")[0]; await saklan(s); await yalin(3)
	ok("30 yeniden baslayinca dolap bos", not s.dolu and s.etkilesim_bilgi().get("metin", "") == "Saklan", str(s.etkilesim_bilgi()))
	s.bosalt(); o.isinla(s.cikis.global_position, 0.0); await bekle(0.2); s.etkiles(o); await bekle(0.3); await yalin(3); await bekle(2.0)
	ok("30 saklanirken yeniden baslamak oyuncuyu dolapta birakmaz", o.durum == Oyuncu.Durum.SERBEST and o.global_position.distance_to(s.goz.global_position) > 1.0, "durum=%d p=%s" % [o.durum, o.global_position])

func t31() -> void:
	await yalin(3); Oyun.otomatik = false; a.duraklat_menu(); await esc()
	ok("31 Esc duraklatmayi kapatir", not get_tree().paused and not is_instance_valid(a._menu))
	a.duraklat_menu(); a.defter_menu(); await esc()
	ok("31 alt menude Esc geri doner", get_tree().paused and is_instance_valid(a._menu)); await esc(); ok("31 sonra kapatir", not get_tree().paused)
	a._surdur(); Oyun.otomatik = true

func tek() -> void:
	# incelemede listeye girmeyen ya da sonradan bulunanlar
	await yalin(3); o.isinla(Vector3(4.2, 0.05, 2.5), 0.0); await bekle(0.2); Oyun.kural_biliniyor = false
	var oldu := [false]; var f := func(): oldu[0] = true
	o.oldu.connect(f); y.ortaya_cik(Vector3(4.2, 0.02, 4.0), 0.0); y._yakala(); await bekle(0.3); await yalin(3); await bekle(3.0); o.oldu.disconnect(f)
	ok("ek yakalanirken yeniden baslayinca oyuncu olmez", not oldu[0] and o.durum == Oyuncu.Durum.SERBEST)
	await yalin(9); o.tasiyor = true
	ok("ek Elif kucaktayken saklanilmaz", saklanma("dolap")[0].etkilesim_bilgi().is_empty()); o.tasiyor = false
