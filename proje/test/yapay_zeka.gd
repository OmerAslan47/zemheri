extends Node
## Yaratik: devriye, duyma, gorme, kovalama, kapi acma, kat degistirme, dolap, soru, yakalama.
var o: Oyuncu; var y: Yaratik; var d: Dunya; var hata := 0
func _ready() -> void:
	o = Oyun.oyuncu; y = Oyun.yaratik; d = Oyun.dunya; o.kontrol = true; Oyun.arayuz.karart(0.0, 0.01); Oyun.arayuz.oyunda = true
	await calis(); print("[test] yapay_zeka BITTI hata=", hata); get_tree().quit(1 if hata else 0)
func ok(ad: String, k: bool, n := "") -> void:
	print("[%s] %s %s" % ["GECTI" if k else "KALDI", ad, n]); if not k: hata += 1
func bekle(s: float) -> void: for i in int(s * 60): await get_tree().physics_frame
func hazir(p: Vector3, yaw: float, yp: Vector3, yyaw := 0.0) -> void:
	for k: Kapi in d.kapilar: k.ayarla(0); k.kilit = ""; k.surgulu = false
	o.durum = Oyuncu.Durum.SERBEST; o.kontrol = true; o._sekil.disabled = false; o.isinla(p, yaw); o.fener_acik = false; y.ortaya_cik(yp, yyaw); y.farkinda = 0; y._gordu_sakladi = 0.0; Oyun.arayuz.karart(0.0, 0.01); await bekle(0.2)
var alt: Array[Vector3] = [Vector3(0.6, 0, 3), Vector3(4.2, 0, 2.5), Vector3(4.2, 0, -2.5), Vector3(-4.2, 0, 2.5), Vector3(-4.2, 0, -1.8), Vector3(0.6, 0, -4)]
func calis() -> void:
	var h := d.get_world_3d().navigation_map; await bekle(1.5)
	var yol := func(a: Vector3, b: Vector3) -> float:
		var q := NavigationServer3D.map_get_path(h, a, b, true); return 999.0 if q.is_empty() else q[q.size() - 1].distance_to(b)
	ok("yol: alt->ust", yol.call(alt[0], Vector3(4.2, 3, 2.5)) < 0.6, str(yol.call(alt[0], Vector3(4.2, 3, 2.5))))
	ok("yol: alt->kiler", yol.call(alt[0], Vector3(-3, -2.8, 0)) < 0.6, str(yol.call(alt[0], Vector3(-3, -2.8, 0))))
	ok("yol: kiler->ahir", yol.call(Vector3(-3, -2.8, 0), Vector3(-34, 0, -7)) < 0.6, str(yol.call(Vector3(-3, -2.8, 0), Vector3(-34, 0, -7))))
	ok("yol: ahir->on kapi", yol.call(Vector3(-34, 0, -7), Vector3(0, 0, 4)) < 0.6, str(yol.call(Vector3(-34, 0, -7), Vector3(0, 0, 4))))
	ok("yol: ev->araba", yol.call(Vector3(0, 0, 4), Vector3(0, -0.3, 45)) < 0.6, str(yol.call(Vector3(0, 0, 4), Vector3(0, -0.3, 45))))
	# devriye: farkli noktalara gidiyor, kapi aciyor
	seed(7)      # devriye noktasi rastgele secilir; tohumsuz on kosudan biri iki bolgede kaliyordu
	await hazir(Vector3(4.2, 3.05, 2.5), 0, Vector3(0.6, 0.02, 3)); y.ava_basla(alt); var gez := {}; 
	for i in 45: await bekle(1.0); gez[d.bolge_bul(y.global_position) + str(int(y.global_position.x / 3)) + str(int(y.global_position.z / 3))] = 1; if get_parent().arg.has("iz") and i % 3 == 0: print("iz %d %s durum=%d bekle=%.1f hedef=%s" % [i, y.global_position.snappedf(0.1), y.durum, y.bekle, y.ajan.target_position.snappedf(0.1)])
	var ac := d.kapilar.filter(func(k): return k.acik_mi()).size(); ok("devriye geziyor", gez.size() >= 3 and ac >= 2, "bolge=%d kapi=%d durum=%s" % [gez.size(), ac, y.durum])
	# duyma: comelerek sessiz, kosarak duyulur
	await hazir(Vector3(4.2, 0.05, -2.5), 0, Vector3(4.2, 0.02, 2.5), PI); y.ava_basla(alt); y.bekle = 99; Oyun.ses_cikar(o.global_position, 1.4, "adim"); await bekle(0.1); ok("comelme duyulmaz", y.durum == Yaratik.D.DEVRIYE, str(y.durum))
	Oyun.ses_cikar(o.global_position, 17.0, "sise"); await bekle(0.1); ok("sise duyulur", y.durum == Yaratik.D.MERAK, str(y.durum)); await bekle(9.0); ok("sese gitti", y.global_position.distance_to(o.global_position) < 3.2 or y.durum == Yaratik.D.KOVALA or y.durum == Yaratik.D.YAKALA, str(y.global_position))
	# gorme: karanlikta uzaktan gormez, fenerle gorur
	Oyun.kural_biliniyor = false
	d.elektrik(false); await hazir(Vector3(0.6, 0.05, 4.2), 0, Vector3(0.6, 0.02, -4.2), PI); y.ava_basla(alt); y.bekle = 99; await bekle(1.2); ok("karanlikta uzaktan gormez", y.durum == Yaratik.D.DEVRIYE, "fark=%.2f" % y.farkinda)
	o.fener_acik = true; await bekle(3.0); ok("fenerle gorur", y.durum in [Yaratik.D.KOVALA, Yaratik.D.MERAK, Yaratik.D.YAKALA], "fark=%.2f d=%s" % [y.farkinda, y.durum])
	# kovalama: yakalar ve oldurur (kural bilinmiyorken)
	await hazir(Vector3(4.2, 0.05, -2.5), 0, Vector3(0.6, 0.02, 3)); y.ava_basla(alt); var oldu := [false]; o.oldu.connect(func(): oldu[0] = true, CONNECT_ONE_SHOT); y.kovala(); await bekle(7.0); ok("kovalar ve yakalar", oldu[0], "d=%s %s" % [y.durum, y.global_position])
	# kat degistirme
	await hazir(Vector3(4.2, 3.05, 2.5), 0, Vector3(0.6, 0.02, 3)); y.ava_basla(alt); y.kovala(); y.saldirabilir = false; await bekle(8.0); ok("ust kata cikar", y.global_position.y > 2.8, str(y.global_position)); y.saldirabilir = true
	# soru: dogru cevap dondurur
	Oyun.kural_biliniyor = true; y.soru_hakki = true; Oyun.otomatik = true; Oyun.hikaye.set_meta("sec", 1)
	await hazir(Vector3(4.2, 0.05, 2.5), 0, Vector3(4.2, 0.02, 4.0)); y.ava_basla(alt); y._soru_sira = 0; y.kovala(); await bekle(4.0); ok("dogru cevap dondurur", o.durum == Oyuncu.Durum.SERBEST and y.durum == Yaratik.D.DON, "o=%s y=%s" % [o.durum, y.durum]); await bekle(8.0); ok("sonra arar", y.avda() or y.durum == Yaratik.D.YAKALA, str(y.durum))
	Oyun.hikaye.set_meta("sec", 0); y.soru_hakki = true; await hazir(Vector3(4.2, 0.05, 2.5), 0, Vector3(4.2, 0.02, 4.0)); y.ava_basla(alt); y._soru_sira = 0; oldu[0] = false; o.oldu.connect(func(): oldu[0] = true, CONNECT_ONE_SHOT); y.kovala(); await bekle(5.0); ok("yanlis cevap oldurur", oldu[0])
	Oyun.otomatik = false
	# dolap
	var s := Saklanma.kur(d, "dolap", null, Vector3(1.1, 2.0, 0.65), Vector3(0, 1.55, 0.05), Vector3(0, 0.02, 0.85)); s.global_position = Vector3(6.3, 0, -1.2); s.rotation.y = -PI / 2; await bekle(0.1)
	await hazir(Vector3(5.2, 0.05, -1.2), -PI / 2, Vector3(0.6, 0.02, 4)); Oyun.kural_biliniyor = false; s.etkiles(o); await bekle(1.5); ok("saklandi", o.sakli_mi() and o.goz_konumu().distance_to(s.goz.global_position) < 0.05, "%s %s" % [o.durum, o.goz_konumu().distance_to(s.goz.global_position)])
	y.ava_basla(alt); y.son_gorulen = Vector3(4.2, 0, -2.5); y._aramaya_gec(12.0); Input.action_press("zipla"); await bekle(8.0); Input.action_release("zipla"); ok("nefes tutunca bulunmaz", o.sakli_mi(), str(o.durum)); y.gizle()
	s.etkiles(o); await bekle(1.2); ok("dolaptan cikti", o.durum == Oyuncu.Durum.SERBEST and o.global_position.distance_to(s.cikis.global_position) < 0.2, str(o.global_position))
	# gorurken saklanirsa cekip cikarir
	await hazir(Vector3(5.2, 0.05, -1.2), -PI / 2, Vector3(2.4, 0.02, -1.2), -PI / 2); y.ava_basla(alt); y.kovala(); y.gorme_yok = 0; y.farkinda = 1.0; y._gordu_sakladi = 1.0; y.bekle = 1.4; oldu[0] = false; o.oldu.connect(func(): oldu[0] = true, CONNECT_ONE_SHOT); s.etkiles(o); await bekle(6.0); ok("gozunun onunde saklanmak ise yaramaz", oldu[0], "y=%s o=%s" % [y.durum, o.durum])
