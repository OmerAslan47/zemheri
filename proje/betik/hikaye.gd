class_name Hikaye
extends Node
## Hikaye akisi. Her kN() bir kayit noktasidir. Bu dugum silinince bekleyen tum sahneler durur.

signal bitti(son: String)

var o: Oyuncu
var d: Dunya
var y: Yaratik
var a: Arayuz
var yer: Yerlesim
var elif_: Kisi
var kopek: Kisi
var _tetik: Array = []
var _im := {}                     # bir kerelik olaylar
var oto_sec: Array = []           # test pilotunun cevaplari
var ALT: Array[Vector3] = [Vector3(0.6, 0, 3.2), Vector3(4.2, 0, 1.4), Vector3(3.0, 0, -1.6), Vector3(-3.6, 0, 1.6), Vector3(-4.0, 0, -1.6), Vector3(0.6, 0, -4.0)]
var UST: Array[Vector3] = [Vector3(0.6, 3, 3.6), Vector3(0.6, 3, -1.0), Vector3(3.6, 3, 1.4), Vector3(3.6, 3, -1.6), Vector3(-4.0, 3, -2.4), Vector3(0.6, 3, -4.2)]
const SOBA_YANI := Vector3(4.55, 0.0, 2.05)

func oto_cevap(s: Array) -> int:
	if not oto_sec.is_empty(): return oto_sec.pop_front()
	if has_meta("sec"): return get_meta("sec")
	for i in s.size(): if "kara" in (s[i] as String).to_lower(): return i
	return 0

# ------------------------------------------------------------------ yardimcilar
func s(t: float) -> void: await get_tree().create_timer(t, false).timeout
func de(id: String, kim: Node3D = null) -> void:
	## hikaye satirlari birbirini kesmez: konusan bitince baslar (yaratik sorulari Ses.konus ile araya girer).
	## Teypte kaset donerken kaset disi satirlar kaset bitene kadar bekler, araya girmez.
	while Ses.konusuyor() or (yer and yer.teyp_calisiyor and not id.begins_with("k")): await get_tree().process_frame
	await Ses.konus(id, kim if is_instance_valid(kim) else null)
func sira(l: Array, ara := 0.35) -> void:
	for i in l: await de(i); await s(ara)
func bir(ad: String) -> bool:
	if _im.has(ad): return false
	_im[ad] = 1; return true
func bekle_kosul(k: Callable, enfazla := 0.0) -> bool:
	var t := 0.0
	while get_tree().paused or not k.call():      # duraklatinca ne sure isler ne hikaye ilerler
		await get_tree().physics_frame
		if not get_tree().paused: t += get_physics_process_delta_time()
		if enfazla > 0.0 and t > enfazla: return false
	return true
func yakin(p: Vector3, m: float) -> bool: return o.global_position.distance_to(p) < m
func bolgede(l: Array) -> bool: return d.bolge_bul(o.global_position) in l
func bakiyor(p: Vector3, cos_ := 0.86) -> bool:
	if (p - o.kamera.global_position).normalized().dot(o.bakis_yonu()) < cos_: return false
	return get_viewport().world_3d.direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(o.kamera.global_position, p, 1 | 16)).is_empty()
func tetik(kosul: Callable, is_: Callable) -> void: _tetik.append([kosul, is_])
func _physics_process(_dt: float) -> void:
	for t in _tetik.duplicate():
		if t[0].call(): _tetik.erase(t); t[1].call()
	_yol_kapali()
	# ikinci bolumde on kapi icerden acilmaz; disarida kalmis oyuncu yine girebilir
	if Oyun.bolum == 2 and o: d.kapi.on.kapali_mesaj = "Ön kapıdan çıkmak istemiyorum." if _icerde() else ""

func _icerde() -> bool: return o.global_position.z < d.kapi.on.merkez().z

var _yol_uyari := 0
func _yol_kapali() -> void:
	## 1-7. bolumlerde bahceden yola cikilmaz: Elif arabada kilitli, sona kadar bulunmamali
	if o == null or Oyun.bolum < 1 or Oyun.bolum > 7 or o.global_position.z <= 25.0: return
	o.global_position.z = 25.0; o._simdiki.z = 25.0; o.velocity.z = minf(o.velocity.z, 0.0)
	if Time.get_ticks_msec() >= _yol_uyari: _yol_uyari = Time.get_ticks_msec() + 7000; a.dusun("Bu fırtınada yola çıkarsam geri dönemem. Önce Elif.")
func gec(n: int) -> void:
	_tetik.clear(); Oyun.kaydet(n); call("k%d" % n)

func ses_ortami(ad: String, sure := 2.5) -> void:
	match ad:
		"dis": Ses.ortam({"ruzgar_dis_loop": -9.0, "orman_gece_loop": -20.0}, sure)
		"firtina": Ses.ortam({"firtina_agir_loop": -5.0, "ruzgar_dis_loop": -12.0}, sure)
		"alt", "ust": Ses.ortam({"ruzgar_ic_loop": -11.0}, sure)
		"kiler": Ses.ortam({"kiler_loop": -9.0, "ruzgar_ic_loop": -26.0}, sure)
		"tunel": Ses.ortam({"tunel_loop": -8.0}, sure)
		"ahir": Ses.ortam({"ahir_loop": -9.0, "ruzgar_ic_loop": -17.0}, sure)
var _ses_bolge := ""
var _ev_sesi := 9.0
var ortam_serbest := true
func _process(dt: float) -> void:
	if d == null or not ortam_serbest: return
	var b := d.bolge
	if b == "dis" and d.firtina > 1.2: b = "firtina"
	if b != _ses_bolge and b != "": _ses_bolge = b; ses_ortami(b, 1.6)
	_ev_sesi -= dt       # evin kendi sesleri: seyrek, uzaktan
	if _ev_sesi <= 0.0 and b in ["alt", "ust", "kiler"]:
		_ev_sesi = randf_range(9.0, 24.0); var p := o.global_position + Vector3(randf_range(-6, 6), randf_range(0, 3), randf_range(-6, 6))
		Ses.cal3("ev_gicirti" if randf() < 0.7 else "cam_titreme", p, -9.0, 22.0)

# ------------------------------------------------------------------ dunya durumu
func baslat(n: int) -> void:
	o = Oyun.oyuncu; d = Oyun.dunya; y = Oyun.yaratik; a = Oyun.arayuz; yer = d.yer
	dunyayi_kur(n); call("k%d" % n)

func dunyayi_kur(n: int) -> void:
	## n. kayit noktasindan baslarken her seyi bilinen duruma getirir
	for k in get_tree().get_nodes_in_group("kisi"): k.free()      # onceki oyunun Elif'i ve Karabas'i
	for sk: Saklanma in get_tree().get_nodes_in_group("saklanma"): sk.sifirla()
	o.sahne_iptal(); y.gizle(); y.saldirabilir = true; y.soru_hakki = true; y.h_kovala = 4.25; Ses.hepsini_kes(0.2)
	o._sekil.disabled = false; o.saklanma_yeri = null; o.tasiyor = false; o.comelmis = false; o._comel_kilit = false; o.nefes = 1.0; o.korku = 0.0; o.ruzgar = Vector3.ZERO; o.hiz_carpani = 1.0; o.bakis_hedefle(Vector3.INF); o.bakis_serbest = true; o.nefes_tutuyor = false
	o.durum = Oyuncu.Durum.SERBEST; o.kontrol = true; o.fener_var = n > 0; o.fener_acik = n > 0 and n not in [2, 6]
	for k: Kapi in d.kapilar: k.kirik = false; k.surgulu = false; k.kapali_mesaj = ""; k.kilit = ""; k.yaratik_giremez = false; k.ayarla(0)
	var K := d.kapi
	if n <= 1: K.kiler.kilit = "anahtar_kiler"
	if n <= 3: K.arka.kilit = "anahtar_ahir"
	if n <= 5: K.hasan.kilit = "anahtar_hasan"
	if n in [2, 3, 4, 5, 6, 7]: K.on.surgulu = true; K.on.kapali_mesaj = ""
	if n <= 6: K.tunel.kapali_mesaj = "Öbür taraftan dayanmış. Açılmıyor."
	if n == 0: K.on.ayarla(0)
	if n == 1: K.on.ayarla(75)
	K.on._surgu_goster(); K.tunel._surgu_goster()
	d.elektrik(n in [0, 2, 3, 4, 5, 6]); d.firtina = [0.9, 0.9, 0.9, 1.0, 1.0, 1.4, 1.2, 1.2, 1.3, 1.5][n]; d.safak = 0.0
	yer.dinamik_kur(n)
	var bas: Array = [[Vector3(1.2, 0, 50), 0.0], [Vector3(0.1, 0.05, 6.3), 0.0], [Vector3(-2.2, 0.05, -2.6), -0.6], [Vector3(-3.4, 0.05, 2.0), 1.2], [Vector3(-4.4, 0.05, 1.6), -1.4], [Vector3(-33.0, 0.05, -7.0), PI / 2],
		[Vector3(0.6, 0.05, -4.2), PI], [Vector3(-4.0, 0.05, 2.2), -1.6], [Vector3(0.1, 0.05, 3.6), 0.0], [Vector3(0.1, 0.05, 3.7), PI]][n]
	o.isinla(bas[0] + Vector3.UP * (d.yukseklik(bas[0].x, bas[0].z) + 0.1 if d.bolge_bul(bas[0]) == "dis" and n == 0 else 0.0), bas[1])

func son_kart_ac(sure := 1.6) -> void: a.oyunda = true; a.karart(0.0, sure)

# ================================================================== K0 PROLOG: araba
func k0() -> void:
	yer.ayna_goster("gece"); ortam_serbest = false; a.oyunda = true; o.kontrol = false; o.durum = Oyuncu.Durum.SAHNE; o.fener_var = false
	var goz: Transform3D = yer.araba_goz.global_transform; o._sekil.disabled = true
	o.global_position = goz.origin - Vector3.UP * Oyuncu.GOZ; o._simdiki = o.global_position; o._onceki = o._simdiki; o.bakis = Vector2(goz.basis.get_euler().y, -0.03); o._goz = Oyuncu.GOZ
	Ses.ortam({"araba_ici_loop": -10.0}, 2.0); var radyo := Ses.dongu3("radyo_turku_loop", yer.araba_goz, -12.0, 12.0); radyo.position = Vector3(0.35, -0.40, -1.02)
	var gosterge := OmniLight3D.new(); gosterge.omni_range = 1.3; gosterge.light_energy = 0.3; gosterge.light_color = Color(0.85, 0.72, 0.45); gosterge.shadow_enabled = false; gosterge.light_specular = 0.2; gosterge.light_volumetric_fog_energy = 0.0; yer.araba_goz.add_child(gosterge); gosterge.position = Vector3(0.1, -0.20, -0.62)
	await a.kart("22 Aralık 1994", "Zemherinin ilk gecesi", 2.6)
	a.karart(0.0, 3.0); await s(3.6)
	await sira(["p01", "p02", "p03", "p04", "p05"], 0.45)
	await s(3.2); await de("p06"); await s(0.5); await de("p07"); await s(0.9)
	create_tween().tween_property(radyo, "volume_db", -50.0, 4.0); Ses.muzik({"gerilim_1_loop": -13.0}, 5.0)
	await de("p08"); await s(0.4); await de("p09"); await s(1.1); await de("p10"); await s(0.4)
	Ses.telsiz_ac(); Ses.cal("kopek_havla", -9.0, 1.0, "Telsiz"); await s(0.7); Ses.cal("kapi_yumruk", -4.0, 1.0, "Telsiz"); Ses.cal("kopek_havla", -9.0, 1.0, "Telsiz"); await s(0.8); Ses.cal("kapi_carp", 0.0, 0.9, "Telsiz"); o.sars(0.2); await s(0.5); Ses.telsiz_kapat()
	await s(0.6); await de("p11")
	Ses.cal("araba_kapi_ac", -3.0); await a.karart(1.0, 0.35); radyo.queue_free(); gosterge.queue_free()
	yer.araba_kapisi(true); o._sekil.disabled = false; o.durum = Oyuncu.Durum.SERBEST; o.isinla(yer.araba_cikis.global_position, 0.0); ortam_serbest = true; _ses_bolge = ""
	o.fener_var = true; o.fener_acik = true; Ses.cal("fener_ac", -8.0)
	await s(0.3); a.karart(0.0, 0.8); o.kontrol = true; de("p12")
	Oyun.gorev_ver("Eve, Elif'in yanına dön"); a.ogret("W A S D: yürü     SHIFT: koş     F: fener", 6.0)
	Ses.muzik({"gerilim_1_loop": -12.0, "gerilim_2_loop": -20.0}, 4.0)
	tetik(func(): return o.global_position.z < 33.0, _isiklar_soner)
	tetik(func(): return yakin(Vector3(0, -0.2, 14.5), 3.2), func(): if bir("iz"): de("b1_05"))
	await bekle_kosul(func(): return o.global_position.z < 8.6)
	Ses.cal3("kapi_ac", Vector3(0, 1, 5), 2.0); if bir("kapi_acik"): await de("b1_01")
	await bekle_kosul(func(): return o.global_position.z < 4.6)
	gec(1)

func _isiklar_soner() -> void:
	d.elektrik(false, true); Ses.cal("sting", -14.0, 0.8, "Muzik"); d.kapi.on.ayarla(75); await s(0.8)
	if not Ses.konusuyor(): await de("p13")

# ================================================================== K1 Kapidaki
func k1() -> void:
	son_kart_ac(); _kart_goster("Birinci bölüm", "Kapıdaki"); Oyun.gorev_ver("Elif'i bul"); Ses.muzik({"gerilim_1_loop": -17.0}, 4.0)
	await bekle_kosul(func(): return bolgede(["alt"])); await s(0.6); await de("b1_02")
	a.ogret("E: kullan     CTRL: çömel", 5.0)
	d.kapi.hasan.denendi.connect(func(): if bir("hasan_kapi"): de("b1_21"))
	# cayi ya da resmi atlayip kilerin isine girisen oyuncu 150 sn beklemesin
	await bekle_kosul(func(): return (_im.has("cay") and _im.has("resim")) or Oyun.var_mi("anahtar_kiler") or _im.has("salter"), 150.0)
	await bekle_kosul(func(): return not Ses.konusuyor() and not a._okunuyor); await s(1.6)
	await sira(["b1_06", "b1_07", "b1_08", "b1_09", "b1_10", "b1_11"], 0.35)
	if not _im.has("salter"): await s(1.2); Oyun.gorev_ver("Kilere in, elektriği geri getir"); de("b1_12")
	d.kapi.kiler.denendi.connect(func(): if bir("kiler_kilit") and not Oyun.var_mi("anahtar_kiler"): de("b1_13"); Oyun.gorev_ver("Kilerin anahtarını mutfakta ara"))
	tetik(func(): return Oyun.var_mi("anahtar_kiler"), func(): await s(0.8); Ses.cal3("ust_kat_adim", Vector3(4, 3, -2), 4.0); a.dusun("Yukarıda bir şey gıcırdadı."))
	await bekle_kosul(func(): return _im.has("salter"))
	d.elektrik(true, true); Ses.cal3("salter", yer.pano_yeri, 2.0); await s(0.9); await de("b1_15"); await s(1.8)
	Ses.muzik({"gerilim_1_loop": -14.0, "gerilim_2_loop": -15.0}, 2.0)
	await de("b1_16"); await s(0.8); await de("b1_17"); await de("b1_18"); await s(0.4); await de("b1_19")
	Oyun.gorev_ver("Yukarı çık")
	# merdiven basinda siluet
	y.ortaya_cik(Vector3(-0.85, 3.02, -4.1), PI); y.rotation.y = PI; Ses.cal3("ust_kat_adim", Vector3(0, 3, -3), 6.0)
	# merdiven dibine gelince baslar: basamaklarin tepesi yalnizca oradan gorunur
	await bekle_kosul(func(): return (bolgede(["alt"]) and Vector2(o.global_position.x + 0.85, o.global_position.z - 2.0).length() < 1.4) or (o.global_position.y > 0.3 and o.global_position.x < -0.3))
	o.sars(0.1); Ses.cal3("yaratik_kemik", y.goz(), 2.0, 30.0)
	var gor := await bekle_kosul(func(): return bakiyor(y.goz(), 0.82) or bakiyor(y.global_position + Vector3.UP, 0.82), 9.0)
	if gor: Ses.cal("sting", -6.0, 1.0, "Muzik"); o.bakis_hedefle(y.goz(), 0.55); y.oynat("bekle-loop"); await bekle_kosul(func(): return o.global_position.distance_to(y.global_position) < 3.5, 1.5)
	d.titret(1.3); await s(0.7); d.elektrik(false); await s(0.45); y.gizle(); o.bakis_hedefle(Vector3.INF); d.elektrik(true); o.sars(0.3)
	await s(1.2); await de("b1_20")
	d.kapi.on.ayarla(0); d.kapi.on.surgulu = true; d.kapi.on._surgu_goster()
	gec(2)

func _kart_goster(ust: String, b: String) -> void: await s(1.2); a.kart(ust, b, 2.2)

# ================================================================== K2 Derleme
func k2() -> void:
	son_kart_ac(); _kart_goster("İkinci bölüm", "Derleme"); Ses.muzik({"gerilim_1_loop": -18.0}, 4.0)
	Oyun.gorev_ver("Ahıra çıkmanın yolunu bul"); await s(3.0); a.dusun("O ses \"ahırdayım\" dedi. Elif oraya gitmeden ben gitmeliyim.")
	d.kapi.arka.denendi.connect(_arka_kilitli); tetik(func(): return bolgede(["alt"]) and _im.has("nine_gir"), func(): pass)
	get_tree().create_timer(40.0, false).timeout.connect(func(): if is_instance_valid(self): _arka_kilitli())
	tetik(func(): return o.global_position.x < -1.6 and o.global_position.z > 0.1 and bolgede(["alt"]), func(): if not _im.has("arka"): _arka_kilitli())
	await bekle_kosul(func(): return _im.has("kaset1_bitti") or _im.has("sandik_acik"))
	await s(2.2); await bekle_kosul(func(): return not yer.teyp_calisiyor); gec(3)

func _arka_kilitli() -> void:
	if Oyun.var_mi("anahtar_ahir") or not bir("arka"): return
	await de("b2_01"); Oyun.gorev_ver("Ninenin odasındaki sandığı aç")

func kaset(no: int) -> void:
	## teypte kaset calar; oyuncu gezebilir
	var l: Array = [["k1_01", "k1_02", "k1_03", "k1_04", "k1_05", "k1_06", "k1_07", "k1_08", "k1_09"], ["k2_01", "k2_02", "k2_03", "k2_04", "k2_05", "k2_06"], ["k3_01", "k3_02", "k3_03", "k3_04", "k3_05", "k3_06", "k3_07", "k3_08", "k3_09", "k3_10"]][no - 1]
	yer.teyp_calisiyor = true; Ses.cal3("kaset_tak", yer.teyp_yeri, -2.0); await s(0.7); Ses.cal3("kaset_tus", yer.teyp_yeri, 0.0)
	var v := Ses.dongu3("kaset_vizilti_loop", yer.teyp_dugum, -14.0, 14.0); await s(0.9)
	for i in l:
		await de(i, yer.teyp_dugum); await s({"k1_01": 0.7, "k2_01": 2.4, "k3_05": 1.2, "k3_06": 2.6, "k3_07": 1.4, "k3_09": 1.0}.get(i, 0.45))
	Ses.cal3("kaset_tus", yer.teyp_yeri, 0.0); v.queue_free(); yer.teyp_calisiyor = false; _im["kaset%d_bitti" % no] = 1

# ================================================================== K3 Kapi calar, av baslar
func k3() -> void:
	son_kart_ac(); await bekle_kosul(_icerde)      # disaridaki oyuncunun ustune kapi surgulenmez
	Oyun.kural_biliniyor = true; Oyun.gorev_ver("Kapı çalıyor"); ses_ortami("alt")
	var kp: Kapi = d.kapi.on; kp.ayarla(0); kp.surgulu = true; kp.kapali_mesaj = ""; kp.aktif_mi = false
	Ses.muzik({}, 3.0); Ses.cal3("kapi_vur", kp.merkez(), 4.0, 40.0); await s(1.6); Ses.cal3("kapi_vur", kp.merkez(), 4.0, 40.0); await s(1.4)
	var kaynak := Node3D.new(); add_child(kaynak); kaynak.global_position = Vector3(0, 1.2, 5.5)      # gecici dugumler Hikaye'ye bagli: yeniden baslayinca silinir
	await de("h_01", kaynak)
	yer.gozetleme_ac(true); a.dusun("Bu ses...")
	var bakti := await bekle_kosul(func(): return _im.has("gozetle"), 26.0)
	if bakti: await _gozetle(kaynak)
	else: await de("h_02", kaynak); await de("h_03"); await s(0.6); await de("h_04", kaynak); await s(0.8); await de("h_05")
	yer.gozetleme_ac(false); kaynak.queue_free(); await s(1.4)
	for i in 4: kp.yumruk(); o.sars(0.3); await s(0.5)
	await s(2.4); Ses.cal3("cam_kirilma", Vector3(4.3, 1.5, -5), 8.0, 60.0); o.sars(0.2); Ses.muzik({"gerilim_1_loop": -13.0, "gerilim_2_loop": -12.0}, 1.5)
	yer.mutfak_cami_kir(); await s(1.2); await de("b2_11"); a.ogret("Dolaba veya yatağın altına saklanabilirsin.   Q: dinle", 7.0); Oyun.gorev_ver("Ona görünme." if _im.has("sandik_acik") else "Sandığın şifresini bul. Ona görünme."); de("b2_10")
	kp.aktif_mi = true; kp.kapali_mesaj = "Dışarısı onun. Kapıyı açamam."
	await s(3.5); y.ortaya_cik(Vector3(4.3, 0.02, -4.0), 0.0); var n: Array[Vector3] = []; n.append_array(ALT); n.append_array(UST); y.ava_basla(n); y.bekle = 2.5; y.oynat("egil_bak")
	y.kovalama_basladi.connect(_kovalama_muzigi); y.kovalama_bitti.connect(_kovalama_bitti)
	if not _im.has("sandik_acik"): await bekle_kosul(func(): return _im.has("sandik_acik"))
	Ses.cal3("kopek_uzak", Vector3(0, 1, 40), 10.0, 120.0); await s(1.6); Ses.cal3("kopek_uzak", Vector3(0, 1, 40), 10.0, 120.0)
	# yaratik havlamaya gider: gorus disina cikinca kaybolur
	y.kovalama_basladi.disconnect(_kovalama_muzigi); y.durum = Yaratik.D.SAHNE; y.sahne_hedef = Vector3(0.55, 0, -4.4); y.sahne_hiz = 2.6; y.farkinda = 0.0
	await bekle_kosul(func(): return y.sahne_hedef == Vector3.INF or (y.global_position.distance_to(o.global_position) > 4.0 and not y._bos_hat()), 12.0)
	Ses.cal3("cam_titreme", Vector3(4.3, 1.5, -5), 2.0); y.gizle(); Ses.muzik({"gerilim_1_loop": -19.0}, 4.0); await s(2.4); await de("b2_03"); kp.kapali_mesaj = ""
	gec(4)

func _kovalama_muzigi() -> void: Ses.muzik({"kovalama_loop": -6.0}, 0.25)
func _kovalama_bitti() -> void: Ses.muzik({"gerilim_1_loop": -13.0, "gerilim_2_loop": -12.0}, 3.0)

func _gozetle(kaynak: Node3D) -> void:
	## gozetleme deligi: karanlik, ses, sonra goz
	var fener := o.fener_acik; var eski := o.global_position; var eb := o.bakis; o.durum = Oyuncu.Durum.SAHNE; o.kontrol = false; o.fener_acik = false; o._sekil.disabled = true
	await a.karart(1.0, 0.25); a.delik(true); var e_goz := Vector3(0.0, 1.53, 5.06); o._goz = Oyuncu.GOZ
	o.global_position = e_goz - Vector3.UP * Oyuncu.GOZ; o._simdiki = o.global_position; o._onceki = o._simdiki; o.bakis = Vector2(PI, 0.0); var eg := o.bakis_serbest; o.bakis_serbest = false; Ses.ortam({"ruzgar_dis_loop": -8.0}, 0.3)
	var isik := OmniLight3D.new(); add_child(isik); isik.position = Vector3(0.5, 1.9, 5.5); isik.omni_range = 2.2; isik.light_color = Color(0.6, 0.72, 1.0); isik.light_energy = 0.0
	a.karart(0.0, 0.5); await s(1.2); await de("h_02", kaynak); await s(0.4); await de("h_03"); await s(0.9); await de("h_04", kaynak); await s(1.7)
	y.ortaya_cik(Vector3(0.0, 0.0, 5.62), 0.0); y.set_physics_process(false); y.global_position.y = 1.55 - (y.yuz().y - y.global_position.y); isik.light_energy = 1.6; y.oynat("yakala", 0.0)
	Ses.cal("sting", 1.0, 1.0, "Muzik"); Ses.cal("yaratik_ciglik", -3.0); o.sars(1.2); var ta := Time.get_ticks_msec()
	while Time.get_ticks_msec() - ta < 550:      # yuz deligin tam onunde kalir, yavasca yaklasir
		var f := y.yuz(); y.global_position += Vector3(-f.x, 1.55 - f.y, lerpf(5.72, 5.56, (Time.get_ticks_msec() - ta) / 550.0) - f.z); await get_tree().process_frame
	await a.karart(1.0, 0.04); y.set_physics_process(true); y.gizle(); isik.queue_free(); a.delik(false); o.global_position = eski + Vector3(0, 0, -0.9); o._simdiki = o.global_position; o._onceki = o._simdiki; o.bakis = Vector2(PI, -0.1); o._sekil.disabled = false; o.durum = Oyuncu.Durum.SERBEST; o.fener_acik = fener
	Ses.cal("oyuncu_irkilme", -3.0); Ses.cal("dusme", -6.0); o._inis_hiz -= 1.6; ses_ortami("alt", 0.2); _ses_bolge = "alt"; a.karart(0.0, 0.3); o.bakis_serbest = eg; o.kontrol = true; await s(1.1); await de("h_05"); eb = eb

# ================================================================== K4 Firtina
func k4() -> void:
	son_kart_ac(); Oyun.gorev_ver("Arka kapıdan ahıra git"); d.firtina = 1.1; y.gizle()
	await s(1.6)
	if bir("elif_usuyor"): await sira(["b2_07", "b2_08"], 0.2); await s(0.8); await de("b2_09")
	await bekle_kosul(func(): return d.bolge_bul(o.global_position) == "dis" and o.global_position.z < -5.4)
	_kart_goster("Üçüncü bölüm", "Ahır"); d.firtina = 1.5; o.hiz_carpani = 0.82; Ses.muzik({"gerilim_2_loop": -16.0}, 4.0)
	await s(2.0); de("f_03"); var sag := Node3D.new(); add_child(sag)
	tetik(func(): return o.global_position.x < -6.0, func(): sag.global_position = o.global_position + Vector3(6, 1, -9); await de("f_01", sag))
	tetik(func(): return o.global_position.x < -14.0, func(): sag.global_position = o.global_position + Vector3(-3, 1, 10); await de("f_02", sag))
	tetik(func(): return o.global_position.x < -20.0, _firtina_siluet)
	tetik(func(): return o.global_position.x < -27.0, func(): sag.global_position = o.global_position - o.ileri() * 1.2 + Vector3.UP * 1.5; await de("f_04", sag))
	while not bolgede(["ahir"]):
		var u := d._yol_uzak(Vector2(o.global_position.x, o.global_position.z), Dunya.ARKA_YOL)
		var g := Vector3(-0.5, 0, 0.35) * sin(Time.get_ticks_msec() * 0.0007) * 1.2
		if u > 5.0:     # hattan ayrilinca firtina geri iter
			var e := Vector2(o.global_position.x, o.global_position.z); var c := e
			for i in Dunya.ARKA_YOL.size() - 1:
				var q := Geometry2D.get_closest_point_to_segment(e, Dunya.ARKA_YOL[i], Dunya.ARKA_YOL[i + 1])
				if q.distance_to(e) < c.distance_to(e) or c == e: c = q
			var r := (c - e).normalized() * minf((u - 5.0) * 1.1, 5.0); g += Vector3(r.x, 0, r.y)
			if u > 6.5 and bir("kayip"): a.dusun("Hattı kaybedersem dönemem. Fenerler..."); get_tree().create_timer(12.0).timeout.connect(func(): _im.erase("kayip"))
		o.ruzgar = g; await get_tree().physics_frame
	o.ruzgar = Vector3.ZERO; o.hiz_carpani = 1.0; sag.queue_free(); gec(5)

func _firtina_siluet() -> void:
	## fener diregi ile oyuncu arasinda bir an gorunur
	var p := Vector3(-28.0, 0, -9.6); p.y = d.yukseklik(p.x, p.z); y.ortaya_cik(p, 0.0); y.don_bak(o.global_position, 1.0, 50.0)
	var g := await bekle_kosul(func(): return yakin(p, 6.5) or bakiyor(y.goz(), 0.93), 14.0)
	if g: Ses.cal("sting", -11.0, 0.85, "Muzik"); await s(1.3)
	yer.fener_sondur(p); y.gizle()

# ================================================================== K5 Ahir
func k5() -> void:
	son_kart_ac(); d.firtina = 1.4; Ses.muzik({}, 3.0); Oyun.gorev_ver("Elif'i ara"); var ep := Vector3(-40.6, 0.02, -12.7)
	if not is_instance_valid(elif_): elif_ = Kisi.kur(yer, "elif", ep, PI * 0.8, false)
	elif_.oynat("cokuk-loop", 0.0); await s(1.4); await de("a_01")
	await bekle_kosul(func(): return yakin(ep, 3.4)); o.kontrol = false
	if o.fener_var and not o.fener_acik: await s(0.4); o.fener_degis(true)      # karanlikta bulunmasin: Elif gorunmeli
	o.bakis_hedefle(elif_.global_position + Vector3.UP * 0.6, 0.7)
	await s(1.2); await de("a_02", elif_); elif_.oynat("cokuk_kalk", 0.3); await s(1.6); elif_.bak = o.global_position; o.bakis_hedefle(elif_.bas(), 0.6); await de("a_03"); elif_.oynat("bekle-loop"); await s(0.9)
	await de("a_04", elif_); await s(1.0); await de("a_05"); await s(0.5); await de("a_06", elif_); await s(1.4)
	Ses.muzik({"gerilim_1_loop": -16.0}, 3.0); await de("a_07"); await s(0.7); elif_.oynat("bak", 0.4); await de("a_08", elif_)
	var c := await a.sec(["\"Kimsin sen?\"  (telsize sor)", "Telsizi kapat"])
	if c == 0: await de("a_09"); await s(0.4); await de("a_10"); Oyun.bayrak["sordu"] = true; await s(0.8); await de("a_11")
	else: await de("a_11")
	Ses.cal("telsiz_kapat", -4.0); await s(0.8); await de("a_12", elif_); o.bakis_hedefle(Vector3.INF); o.kontrol = true; elif_.bak = Vector3.INF; elif_.oynat("bekle-loop")
	Oyun.gorev_ver("Eve dön. Önce direkteki tasmaya bak."); yer.tasma_ac(true)
	if not Oyun.var_mi("anahtar_hasan"): await bekle_kosul(func(): return Oyun.var_mi("anahtar_hasan"))
	# tasmayi alirken arkanda belirir
	elif_.global_position = NavigationServer3D.map_get_closest_point(d.get_world_3d().navigation_map, o.global_position - o.ileri() * 0.95); elif_.bak = o.global_position
	await de("a_13"); await s(0.5); Ses.cal3("adim_toprak", elif_.global_position, -8.0); await de("a_14", elif_); elif_.bak = Vector3.INF; elif_.takip = o; Oyun.gorev_ver("Elif'le eve dön"); d.firtina = 0.8
	tetik(func(): return o.global_position.x > -26.0 and bolgede(["dis"]), func(): Ses.cal3("kopek_uzak", Vector3(2, 1, 46), 12.0, 140.0); await s(1.4); Ses.cal3("kopek_uzak", Vector3(2, 1, 46), 12.0, 140.0); a.dusun("Karabaş... Yol tarafından geliyor sesi."))
	await bekle_kosul(func(): return bolgede(["alt"]))
	gec(6)

# ================================================================== K6 Sobanin yani, Hasan'in odasi
func k6() -> void:
	son_kart_ac(); _kart_goster("Dördüncü bölüm", "Hasan'ın odası"); d.firtina = 1.2; Ses.muzik({"gerilim_1_loop": -18.0}, 4.0)
	if not is_instance_valid(elif_): elif_ = Kisi.kur(yer, "elif", o.global_position + Vector3(0, 0, -0.6), 0.0, false)
	elif_.takip = o; Oyun.gorev_ver("Elif'i sobanın yanına götür")
	yer.soba_yak(false)      # soba sonmus: oyuncu yakacak
	d.kapi.hasan.kapali_mesaj = "Önce Elif'i ısıtmalıyım."      # erken girilirse kaset sobadan once dinlenir, bolum atlanir
	await bekle_kosul(func(): return o.global_position.x > 2.2 and o.global_position.z > 0.3 and bolgede(["alt"]))
	elif_.git(SOBA_YANI + Vector3(-1.6, 0, 1.2), 1.1); yer.soba_ac(true); Oyun.gorev_ver("Sobayı yak")
	await bekle_kosul(func(): return _im.has("soba_yakildi")); yer.soba_yak(true); d.kapi.hasan.kapali_mesaj = "Önce Elif'in yanında kalayım."; await s(0.8); elif_.bak = o.global_position
	await de("e_01", elif_); await de("e_02"); await s(0.5); await de("e_03"); await s(0.9); elif_.oynat("bak", 0.5); await de("e_04", elif_); await s(0.8); await de("e_05"); await s(0.7); await de("e_06", elif_); elif_.oynat("otur-loop", 0.8)
	d.kapi.hasan.kapali_mesaj = ""; Oyun.gorev_ver("Hasan'ın odasına bak"); await bekle_kosul(func(): return not yakin(elif_.global_position, 4.2)); await s(1.0)      # gorev gorununce kapi acilir
	await de("e_07"); await de("e_08"); await s(0.6); await de("e_09"); Oyun.gorev_ver("Hasan'ın yatağının altındaki kaseti bul"); Ses.muzik({"gerilim_1_loop": -14.0, "gerilim_2_loop": -18.0}, 4.0)
	tetik(func(): return o.global_position.x < -1.9 and o.global_position.y > 2.8 and o.global_position.z > 0.1, func(): await s(0.6); Ses.muzik({}, 4.0); await de("o_01"))
	await bekle_kosul(func(): return Oyun.var_mi("kaset_3")); await de("o_02"); await de("o_03"); Oyun.gorev_ver("Kaseti ninenin teybinde dinle")
	# odadan cikinca hol sonunda durup bakar
	elif_.takip = null; elif_.hedef = Vector3.INF; elif_.global_position = Vector3(0.6, 3.0, -4.3); elif_.rotation.y = 0.0; elif_.oynat("bekle-loop", 0.0)
	tetik(func(): return o.global_position.x > -1.4 and o.global_position.y > 2.8, _holde_durur)
	await bekle_kosul(func(): return _im.has("kaset3_calisti")); elif_.global_position = Vector3(0, 0, 0.4)
	await bekle_kosul(func(): return _im.has("kaset3_bitti"))
	# yuzlesme ninenin odasinda gecer: oyuncu uzaktaysa bakis duvarlarin icinden Elif'e donmesin
	if not _nine_odasinda(): Oyun.gorev_ver("Teybin başına dön")
	await bekle_kosul(_nine_odasinda); gec(7)

func _nine_odasinda() -> bool:
	var p := o.global_position
	return p.y < 1.0 and p.x < -2.8 and p.z > 0.2 and o.durum == Oyuncu.Durum.SERBEST and not a._okunuyor

func _holde_durur() -> void:
	var g := await bekle_kosul(func(): return bakiyor(elif_.bas(), 0.86), 6.0)
	if g: Ses.cal("sting", -15.0, 0.7, "Muzik"); elif_.oynat("bak", 0.3); await s(1.6)
	d.titret(0.9); await s(0.5); d.elektrik(false); await s(0.35); elif_.global_position = Vector3(0, -40, 0); d.elektrik(true)

# ================================================================== K7 Kiler ve buyuk kovalamaca
func k7() -> void:
	son_kart_ac(); Oyun.gorev_ver(""); Oyun.kural_biliniyor = true; y.soru_hakki = true
	if not is_instance_valid(elif_): elif_ = Kisi.kur(yer, "elif", Vector3.ZERO, 0.0, false)
	if Oyun.bayrak.get("k7_isik", false):
		# kovalamada olunce ev sahnesi bastan oynamaz: salterin basindan devam
		elif_.takip = null; elif_.global_position = Vector3(0, -40, 0); d.elektrik(false); yer.soba_yak(false); o.fener_acik = true
		d.kapi.arka.kapali_mesaj = "Elif aşağıda. Önce ışık."; d.kapi.kiler.kapali_mesaj = "Açılmıyor!"
		o.kontrol = false; o.isinla(Vector3(0.2, -2.78, -0.6), -PI / 2); await s(1.4); await _k7_isik(); return
	d.kapi.nine.ayarla(95); elif_.takip = null; elif_.global_position = Vector3(-1.9, 0.0, 2.8); elif_.bak = o.global_position; elif_.oynat("bekle-loop", 0.0); Ses.muzik({}, 1.0)
	await s(1.0); await de("s_01", elif_); o.kontrol = false; o.bakis_hedefle(elif_.bas(), 0.8); await s(0.8); await de("s_02"); await s(0.5); await de("s_03", elif_)
	var c := await a.sec(["\"Köpeğimizin adı ne, Elif?\"", "\"Hiç.\""])
	Ses.muzik({"esik_loop": -14.0}, 2.0)
	if c == 0: await de("s_04"); await s(2.2); elif_.oynat("bak", 0.6); await de("s_05", elif_)
	else: await de("s_06"); await s(1.4); await de("s_07", elif_)
	d.titret(1.6); await s(1.2); Ses.cal("ampul_patla", -4.0); d.elektrik(false); yer.soba_yak(false); o.fener_acik = false; await s(0.5); elif_.global_position = Vector3(0, -40, 0); o.bakis_hedefle(Vector3.INF); o.kontrol = true; await s(1.6); a.ogret("F: fener", 3.0)
	var k := Node3D.new(); add_child(k); k.global_position = Vector3(-3, -1.5, -1); await de("s_08", k); await s(0.6); await de("s_09"); Oyun.gorev_ver("Kilerdeki panoya in"); Ses.muzik({"gerilim_1_loop": -13.0, "gerilim_2_loop": -14.0}, 3.0)
	d.kapi.arka.kapali_mesaj = "Elif aşağıda. Önce ışık."; d.kapi.on.kapali_mesaj = "Elif aşağıda. Önce ışık."; yer.pano_hazir()
	await bekle_kosul(func(): return bolgede(["kiler"])); Ses.muzik({}, 3.0); o.fener_titret(0.8); Ses.cal3("yaratik_fisilti", Vector3(0.8, -1.5, 0), 0.0)
	await bekle_kosul(func(): return o.global_position.x > -4.0 and bolgede(["kiler"])); d.kapi.kiler.kapat(Kapi.Hiz.CARP); d.kapi.kiler.kapali_mesaj = "Açılmıyor!"; o.sars(0.2)
	await bekle_kosul(func(): return _im.has("salter2"))
	Oyun.bayrak["k7_isik"] = true; Oyun.kaydet(7); await _k7_isik()

func _k7_isik() -> void:
	# isik gelir, tam arkasindadir
	# kovalama on kapida biter: acik kalmis arka kapidan donulmesin
	d.kapi.arka.ayarla(0); d.kapi.arka.kapali_mesaj = "Bu yoldan olmaz. Ön kapıya!"
	o.kontrol = false; var arka := o.global_position - o.ileri() * 1.35; y.ortaya_cik(Vector3(arka.x, -2.78, arka.z), 0.0); y.don_bak(o.global_position, 1.0, 60.0); d.elektrik(true); Ses.cal3("salter", yer.pano_yeri, 3.0)
	# yuzlesme okunsun: yeni yanan ampulun sicak isigi yaratigin yuzune vurur
	var yuz_isik := OmniLight3D.new(); add_child(yuz_isik); yuz_isik.omni_range = 2.4; yuz_isik.light_energy = 1.1; yuz_isik.light_color = Color(1.0, 0.82, 0.6); yuz_isik.global_position = o.global_position.lerp(y.global_position, 0.45) + Vector3(0, 2.05, 0.35)
	await s(0.55); Ses.cal3("yaratik_nefes_loop", y.goz(), 6.0, 10.0); await s(1.1)
	o.bakis_hedefle(y.yuz(), 3.2); await s(0.28); Ses.cal("sting", 2.0, 1.0, "Muzik"); Ses.cal3("yaratik_ciglik", y.yuz(), 10.0, 60.0, 1.0, "Yaratik"); y.oynat("ciglik", 0.05); o.sars(1.3); Ses.cal("oyuncu_irkilme", -2.0)
	await s(1.15); Ses.cal("ampul_patla", 0.0); d.elektrik(false); yuz_isik.queue_free(); o.fener_acik = true; o.bakis_hedefle(Vector3.INF)
	# oyuncu geri savrulur, yaratik tunel yonunun tersinde kalir
	o.isinla(Vector3(-5.6, -2.75, -1.0), PI / 2); y.ortaya_cik(Vector3(-1.0, -2.78, -1.2), PI / 2); o._inis_hiz -= 1.4; o.kontrol = true; o.nefes = 1.0
	var tk: Kapi = d.kapi.tunel; tk.kapali_mesaj = ""; tk.ac(o.global_position, Kapi.Hiz.CARP); Oyun.gorev_ver("KAÇ"); a.ogret("SHIFT: koş     BOŞLUK: engeli aş", 3.0)
	y.ava_basla([Vector3(-3, -2.8, 0)] as Array[Vector3]); y.h_kovala = 4.05; Ses.muzik({"kovalama_loop": -4.0}, 0.15); await s(0.35); y.kovala(); y.bekle = 1.5
	d.kapi.on.kapali_mesaj = ""; d.kapi.on.surgulu = false; d.kapi.on.ayarla(95); d.kapi.on._surgu_goster(); yer.sundurma_isigi(true); d.firtina = 1.0; d.kapi.ahir.ayarla(95)
	_kovalama_canli(); await bekle_kosul(func(): return bolgede(["dis"])); Oyun.gorev_ver("Eve! Ön kapıya!")
	await bekle_kosul(func(): return bolgede(["alt"]) and o.global_position.z < 4.3)
	set_meta("kovala", false); var kp: Kapi = d.kapi.on; kp.kapat(Kapi.Hiz.CARP); y.durum = Yaratik.D.SAHNE; y.sahne_hedef = Vector3(0, 0, 6.2); y.sahne_hiz = 3.5; o.kontrol = false; o.bakis_hedefle(kp.merkez(), 1.4); await s(0.5); kp.surgule(); o.sars(0.3)
	Ses.muzik({"gerilim_2_loop": -10.0}, 2.0); for i in 5: kp.yumruk(); o.sars(0.35); await s(0.45)
	o.bakis_hedefle(Vector3.INF); o.kontrol = true; y.gizle(); yer.sundurma_isigi(false); Ses.muzik({}, 3.0); await s(1.8)
	gec(8)

func _kovalama_canli() -> void:
	## kovalama boyunca yaratik oyuncuyu asla kaybetmez ama makul mesafede kalir
	set_meta("kovala", true)
	while get_meta("kovala") and is_inside_tree():
		if y.durum in [Yaratik.D.ARA, Yaratik.D.DEVRIYE, Yaratik.D.MERAK]: y.durum = Yaratik.D.KOVALA; y.bekle = 0.0
		if y.durum == Yaratik.D.KOVALA: y.gorme_yok = 0.0; y.son_gorulen = o.global_position
		var m := y._yol_uzunlugu(o.global_position); y.h_kovala = 4.85 if m > 13.0 else (4.35 if m > 6.0 else 3.75)
		await s(0.25)

# ================================================================== K8 Esik
func k8() -> void:
	son_kart_ac(); _kart_goster("Son bölüm", "Eşik"); Oyun.gorev_ver(""); d.elektrik(false); y.gizle(); d.kapi.on.ayarla(0); d.kapi.on.surgulu = true; d.kapi.on.kapali_mesaj = ""; d.kapi.on.aktif_mi = false; d.kapi.on._surgu_goster(); yer.lamba_yak(true)
	d.kapi.arka.kapali_mesaj = "Oraya dönmek yok."
	if not is_instance_valid(elif_): elif_ = Kisi.kur(yer, "elif", Vector3.ZERO, 0.0, false)
	elif_.takip = null; elif_.hedef = Vector3.INF; elif_.bak = Vector3.INF; elif_.global_position = Vector3(0.75, 0, -0.4); elif_.rotation.y = 0.0; elif_.oynat("bekle-loop", 0.0); d.kapi.soba.ayarla(95)
	await s(5.6); await de("z_01", elif_); o.bakis_hedefle(elif_.bas(), 0.5); await s(1.0); await de("z_02"); await s(0.6); await de("z_03", elif_); o.bakis_hedefle(Vector3.INF); await s(2.4)
	var kp: Kapi = d.kapi.on; var dis := Node3D.new(); add_child(dis); dis.global_position = Vector3(0, 1.0, 5.5)
	Ses.cal3("kapi_vur", kp.merkez(), 2.0, 40.0); await s(2.0); Ses.muzik({"esik_loop": -13.0}, 5.0); await de("z_04", dis); await s(0.8); await de("z_05", elif_); await s(0.8); await de("z_06", dis); await s(1.2); await de("z_07"); await s(0.8)
	var q := ["\"Köpeğimizin adı ne?\"", "\"Ninen sana ne derdi?\"", "\"Dışarıda ne görüyorsun?\"", "\"Annenin adı ne?\"", "\"Beni seviyor musun?\""]; var no := [1, 2, 3, 4, 5]
	Oyun.gorev_ver("Hangisi Elif?")
	for i in 2:
		a.dusun("İkisine de aynı şeyi sorabilirim. Vakit az." if i == 0 else "Bir soru daha. Sesi gidiyor.", 3.0)
		var c := await a.sec(q); var n: int = no[c]; q.remove_at(c); no.remove_at(c)
		await de("q%d_s" % n); await s(0.5); await de("q%d_i" % n, elif_); await s(0.8); await de("q%d_d" % n, dis); await s(1.4)
	Oyun.gorev_ver("Karar ver"); a.dusun("Sürgü elimin altında. Ya açacağım ya da Elif'in yanına oturacağım.", 6.0)
	kp.aktif_mi = true; yer.elif_yani(elif_, func(): _im["kapali"] = 1); var kn := 0.0; var fis := [false]
	kp.denendi.connect(func(): _im["acik"] = 1, CONNECT_ONE_SHOT)
	while not _im.has("acik") and not _im.has("kapali"):
		await get_tree().physics_frame
		if get_tree().paused: continue      # dusunurken, ayarlara bakarken karar suresi islemez
		kn += get_physics_process_delta_time()
		if kn > 22.0 and not fis[0]: fis[0] = true; de("n_01", dis)
		if kn > 48.0: _im["kapali"] = 1
	yer.elif_yani_kaldir(); dis.queue_free()
	if _im.has("acik"): gec(9)
	else: son_b()

# ================================================================== K9 Son A: Sabah
func k9() -> void:
	son_kart_ac(); Oyun.gorev_ver(""); var kp: Kapi = d.kapi.on; kp.aktif_mi = true; kp.surgulu = false; yer.lamba_yak(true); d.elektrik(false); Ses.muzik({}, 1.0); y.soru_hakki = false
	if not is_instance_valid(elif_): elif_ = Kisi.kur(yer, "elif", Vector3(0.75, 0, -0.4), 0.0, false)
	elif_.takip = null; elif_.hedef = Vector3.INF; elif_.global_position = Vector3(0.62, 0, -2.3); elif_.rotation.y = 0; elif_.oynat("bekle-loop", 0.0)
	var hol := OmniLight3D.new(); add_child(hol); hol.global_position = Vector3(0.05, 2.0, 0.15); hol.omni_range = 4.6; hol.light_energy = 2.4; hol.light_color = Color(1.0, 0.66, 0.34); hol.light_specular = 0.3      # gaz lambasinin holdeki uzantisi: cocuk da yaratik da okunsun
	var ger := Kisi.kur(yer, "elif", Vector3(0.05, -0.12, 5.75), PI, true); ger.gercek_goz(); ger.oynat("cokuk-loop", 0.0); kopek = Kisi.kur(yer, "karabas", Vector3(0.9, -0.2, 7.0), PI, true)
	o.kontrol = false; kp.ac(Vector3(0, 0, 8), Kapi.Hiz.NORMAL); o.bakis_hedefle(ger.bas(), 1.0); d.firtina = 1.2; await s(1.4); await de("u_01", ger); Ses.muzik({"sabah": -16.0}, 2.0); await s(0.4); await de("u_02")
	await a.karart(1.0, 0.5); ger.queue_free(); o.tasiyor = true; o.isinla(Vector3(0.1, 0.02, 4.0), 0.0); yer.kucak(o, true); o.fener_acik = false; Ses.cal("kumas", -2.0); await s(0.5); a.karart(0.0, 0.6)
	Ses.muzik({}, 0.4); await s(0.5); o.bakis_hedefle(elif_.bas(), 1.2); await de("u_03", elif_); await s(0.4)
	# donusum: isik titrer, cocuk yok, o var
	yer.lamba_titret(1.2); await s(0.5); elif_.oynat("bak", 0.2); await s(0.4); yer.lamba_yak(false); hol.visible = false; await s(0.32); var ep := elif_.global_position + Vector3(-0.2, 0, 0.9); elif_.queue_free(); y.ortaya_cik(ep, PI); y.rotation.y = PI; y.oynat("ciglik", 0.0); yer.lamba_yak(true); hol.light_energy = 3.0; hol.visible = true; Ses.cal("sting", 2.0, 1.0, "Muzik"); Ses.cal3("yaratik_ciglik", y.goz(), 10.0, 70.0, 1.0, "Yaratik"); o.sars(1.1)
	await s(1.1); yer.lamba_yak(false); hol.queue_free(); o.bakis_hedefle(Vector3.INF); o.bakis = Vector2(PI, 0); o.kontrol = true; o.nefes = 1.0; Ses.muzik({"kovalama_loop": -4.0}, 0.2); d.firtina = 1.55; o.fener_acik = true
	Oyun.gorev_ver("Karabaş'ın sesini takip et"); de("u_04"); y.ava_basla([Vector3(0, 0, 3)] as Array[Vector3]); y.kovala(); y.bekle = 2.4; _kovalama_canli_kucak()
	kopek.git(Vector3(0.6, 0, 47.0), 4.4); _havla(); tetik(func(): return o.global_position.z > 20.0, func(): de("u_05"))
	await bekle_kosul(func(): return o.global_position.z > 38.5); set_meta("kovala", false)
	# yolun ortasinda durur ve sorar
	y.gizle(); Ses.muzik({}, 1.5); create_tween().tween_property(d, "firtina", 0.35, 3.0); o.kontrol = false; var p := Vector3(o.global_position.x + 0.1, 0, o.global_position.z + 3.0); p.y = d.yukseklik(p.x, p.z); y.ortaya_cik(p, 0.0); o.bakis_hedefle(y.yuz(), 1.5); o.sars(0.3); Ses.cal("sting", -6.0, 0.8, "Muzik"); y.oynat("bekle-loop", 0.0); await s(2.6); Ses.muzik({"esik_loop": -12.0}, 3.0)
	for t in [["g_01", "Kimsin?", ["Yusuf.", "Yusuf Karaca.", "Bir baba."], "c_01"], ["g_02", "Nereden gelirsin?", ["Ninemin evinden.", "Uzaktan.", "Karaağaç'tan."], "c_02"], ["g_03", "Kucağındaki kim?", ["Kızım.", "Karagözüm.", "Elif."], "c_03"]]:
		await de(t[0], y); var c := await a.sec(t[2], 9.0, t[1])
		if c < 0 or not "kara" in (t[2][c] as String).to_lower():
			if c == 0: await de("c_04" if t[0] == "g_01" else ("c_05" if t[0] == "g_02" else "c_06"))
			await de("g_05", y); y.saldirabilir = true; y._yakala(); return
		await de(t[3]); await s(1.3); y.oynat("don", 0.6)
	await s(1.2); await de("g_04", y); Ses.muzik({"sabah": -9.0}, 6.0); create_tween().tween_property(d, "safak", 1.0, 16.0); create_tween().tween_property(d, "firtina", 0.12, 8.0)
	y.rotation.y += 0.0; y.sahne_hiz = 0.9; y.sahne_hedef = Vector3(p.x - 9.0, 0, p.z - 7.0); await s(4.0); o.bakis_hedefle(Vector3.INF); o.kontrol = true; Oyun.gorev_ver("Arabaya bin")
	kopek.takip = null; kopek.oynat("bekle-loop"); yer.arabaya_bin_ac(func(): _im["bindi"] = 1); tetik(func(): return y.global_position.distance_to(o.global_position) > 14.0, func(): y.gizle())
	await bekle_kosul(func(): return _im.has("bindi")); y.gizle(); await a.karart(1.0, 1.2); yer.kucak(o, false); o.tasiyor = false; ortam_serbest = false; d.safak = 1.0; d.firtina = 0.1; _arabada_otur(); var on := Kisi.kur(yer, "elif", yer.araba_yolcu.global_position, yer.araba_yolcu.global_rotation.y, true); on.set_physics_process(false); on.gercek_goz(); on.oynat("otur-loop", 0.0)
	for n in on.find_children("*_kar", "", true, false): n.visible = false      # gercek Elif'in ustundeki kar erir; sahtesininki erimez
	Ses.cal("araba_kapi_kapat", -4.0); Ses.ortam({"araba_ici_loop": -16.0}, 1.0); await s(0.8); await a.karart(0.0, 2.5); await s(1.2); o.bakis_hedefle(on.kafa_yeri(), 0.5); on.yuzune_bak(o.kamera.global_position, 1.4); await s(0.5); await de("u_06", on); await s(0.9); await de("u_07"); await s(1.5); o.bakis_hedefle(yer.araba.to_global(Vector3(0.37, 1.12, 8.0)), 0.45); Ses.cal("motor_calis", -6.0); await s(2.2); Ses.ortam({"motor_loop": -12.0}, 1.5); await s(3.0)
	await de("u_08"); await s(3.5); await a.karart(1.0, 3.5); await s(0.8); await a.kart("Kapıyı açtın.", "SABAH", 4.0); bitti.emit("a")

func _havla() -> void:
	while is_instance_valid(kopek) and o.global_position.z < 38.0: Ses.cal3("kopek_havla", kopek.global_position + Vector3.UP * 0.6, 14.0, 90.0); await s(randf_range(1.0, 1.9))
func _kovalama_canli_kucak() -> void:
	set_meta("kovala", true)
	while get_meta("kovala") and is_inside_tree():
		if y.durum in [Yaratik.D.ARA, Yaratik.D.DEVRIYE, Yaratik.D.MERAK]: y.durum = Yaratik.D.KOVALA; y.bekle = 0.0
		if y.durum == Yaratik.D.KOVALA: y.gorme_yok = 0.0; y.son_gorulen = o.global_position
		var m := y.global_position.distance_to(o.global_position); y.h_kovala = 4.3 if m > 10.0 else (3.7 if m > 5.0 else 3.05); o.nefes = maxf(o.nefes, 0.3)
		if kopek and kopek.global_position.distance_to(o.global_position) > 9.0: kopek.hiz = 2.0
		elif kopek: kopek.hiz = 4.8
		await s(0.25)

func _arabada_otur(ayna := "gunduz") -> void:
	yer.ayna_goster(ayna); var g: Transform3D = yer.araba_goz.global_transform; o.durum = Oyuncu.Durum.SAHNE; o.kontrol = false; o._sekil.disabled = true; o.fener_acik = false; o.fener_var = false      # sag el bosta kalmasin
	o.global_position = g.origin - Vector3.UP * Oyuncu.GOZ; o._simdiki = o.global_position; o._onceki = o._simdiki; o._goz = Oyuncu.GOZ; o.bakis = Vector2(g.basis.get_euler().y, -0.03); yer.araba_kapisi(false); o.bakis_hedefle(Vector3.INF)
	var l := OmniLight3D.new(); l.omni_range = 2.4; l.light_energy = 0.45; l.light_color = Color(0.78, 0.86, 1.0); l.shadow_enabled = false; l.light_specular = 0.0; l.light_volumetric_fog_energy = 0.0; add_child(l); l.global_position = yer.araba.to_global(Vector3(0.05, 1.28, 0.45))      # camdan giren sabah isigi

func arkaya_don(sure: float) -> void:
	## surucu koltugunda iki koltugun arasindan arkaya egilip bakar
	var p0 := o.global_position; var t := 0.0; var p1 := p0 + yer.araba.global_basis * Vector3(-0.25, -0.02, 0.10)
	while t < sure and is_instance_valid(elif_):
		t += get_physics_process_delta_time(); o.global_position = p0.lerp(p1, smoothstep(0.0, 1.0, t / sure)); o._simdiki = o.global_position; o._onceki = o._simdiki
		o.bakis_hedefle(elif_.kafa_yeri(), 0.7); await get_tree().physics_frame

# ================================================================== Son B: Zemheri
func son_b() -> void:
	Oyun.gorev_ver(""); o.kontrol = false; o.bakis_hedefle(elif_.bas(), 0.5); var kn := Node3D.new(); add_child(kn); kn.global_position = Vector3(0, 1, 5.5); await s(1.0); await de("n_01", kn); await s(3.5); await de("n_02", elif_); await s(1.6)
	Ses.muzik({}, 3.0); await a.karart(1.0, 4.0); Ses.ortam({}, 3.0); ortam_serbest = false; await s(2.5)
	Ses.cal("surgu_cek", -8.0); await s(1.4); Ses.cal("kapi_ac", -8.0); Ses.ortam({"orman_gece_loop": -18.0}, 1.0); await s(2.4); Ses.cal("kopek_inle", -8.0); await s(2.6); Ses.telsiz_ac(); await s(1.6); Ses.telsiz_kapat(); await s(2.5)
	d.safak = 1.0; d.firtina = 0.1; _arabada_otur("elif"); elif_.set_physics_process(false); elif_.global_transform = yer.araba_arka.global_transform; elif_.oynat("otur-loop", 0.0); Ses.ortam({"motor_loop": -14.0}, 2.0); Ses.muzik({"zemheri_sonu": -13.0}, 4.0); await a.karart(0.0, 3.0); await s(2.4)
	await de("n_03", elif_); await s(1.6); await de("n_04"); await s(1.8); arkaya_don(1.5); await s(1.9); elif_.yuzune_bak(o.kamera.global_position, 1.5); await s(1.7); await de("n_05", elif_); await s(0.7)
	Ses.hepsini_kes(0.05); a._kara.color.a = 1.0; await s(2.2); await a.kart("Kapıyı açmadın.", "ZEMHERİ", 4.5); bitti.emit("b")
