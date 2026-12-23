extends Node
## Oyunu gercek tuslarla bastan sona oynar. --bas=0 --bit=9 --son=a|b  Etkilesimlere yuruyerek ulasir, bakar, E'ye basar.
var o: Oyuncu
var y: Yaratik
var d: Dunya
var hata := 0
var son := "a"
var bit := 10
var bitti_ad := ""
var t0 := 0.0
var en_yakin := 99.0
const ESYA := {2: [], 3: [], 4: ["anahtar_ahir", "kaset_2"], 5: ["kaset_2"], 6: ["kaset_2", "anahtar_hasan"], 7: ["kaset_2", "kaset_3"], 8: ["kaset_2", "kaset_3"], 9: ["kaset_2", "kaset_3"]}

func h() -> Hikaye: return Oyun.hikaye
func zaman() -> float: return Engine.get_physics_frames() / 60.0 - t0
func yaz(m: String) -> void: print("[%6.1f s] b%d %s" % [zaman(), Oyun.bolum, m])
func ok(ad: String, k: bool, not_ := "") -> bool:
	yaz("%s %s %s" % ["GECTI" if k else "KALDI", ad, not_]); if not k: hata += 1
	return k
func kare() -> void:
	await get_tree().physics_frame
	if y.durum == Yaratik.D.KOVALA: en_yakin = minf(en_yakin, y.global_position.distance_to(o.global_position))
func bekle(s: float) -> void: for i in int(s * 60): await kare()
func kosul(ad: String, k: Callable, sure := 60.0) -> bool:
	var i := 0
	if Oyun.gercek_sure: sure = sure * 3.0 + 120.0
	while not k.call() and i < sure * 60: i += 1; await kare()
	return ok(ad, k.call(), "%.1f s" % (i / 60.0))
func birak() -> void: for a in ["ileri", "kos", "etkiles", "zipla", "geri", "sag", "sol"]: Input.action_release(a)
func bak(p: Vector3, k := 0.3) -> void:
	var v := p - o.kamera.global_position; o.bakis.x = lerp_angle(o.bakis.x, atan2(-v.x, -v.z), k); o.bakis.y = lerpf(o.bakis.y, atan2(v.y, Vector2(v.x, v.z).length()), k)

func yuru(p: Vector3, kos := false, yakin := 0.45, sure := 60.0) -> bool:
	var yol := PackedVector3Array(); var yt := 0.0; var i := 0; var sonp := o.global_position; var takil := 0; var ilk := o.global_position; var harita := o.get_world_3d().navigation_map
	while i < sure * 60:
		i += 1; await kare()
		if o.durum == Oyuncu.Durum.OLU: birak(); ok("yuru " + str(p), false, "OLDU"); return false
		if Vector2(p.x - o.global_position.x, p.z - o.global_position.z).length() < yakin and absf(p.y - o.global_position.y) < 1.2: birak(); return true
		if not o.kontrol or o.durum != Oyuncu.Durum.SERBEST: birak(); continue
		yt -= 1.0 / 60.0
		if yt <= 0.0 or yol.is_empty(): yol = NavigationServer3D.map_get_path(harita, o.global_position, p, true); yt = 0.5
		while yol.size() > 1 and Vector2(yol[0].x - o.global_position.x, yol[0].z - o.global_position.z).length() < 0.3: yol.remove_at(0)
		var n: Vector3 = yol[0] if not yol.is_empty() else p; var v := n - o.global_position; v.y = 0
		var kp := _kapi(v.normalized())
		if kp: birak(); if not await kapi_ac(kp): ok("kapi " + kp.ad, false, "acilmadi kilit=%s mesaj=%s" % [kp.kilit, kp.kapali_mesaj]); return false
		o.bakis.x = lerp_angle(o.bakis.x, atan2(-v.x, -v.z), 0.35); o.bakis.y = lerpf(o.bakis.y, 0.0, 0.1)
		if v.length() > 0.02: Input.action_press("ileri")
		if kos: Input.action_press("kos")
		else: Input.action_release("kos")
		if i % 20 == 0:
			var git := sonp.distance_to(o.global_position); sonp = o.global_position
			if git < 0.12:
				takil += 1; Input.action_press("zipla"); await kare(); await kare(); Input.action_release("zipla")
				if takil in [4, 8, 12]: yaz("  takildi %s hedef=%s hiz=%s %s" % [o.global_position.snappedf(0.01), n.snappedf(0.01), o.velocity.snappedf(0.01), _engel(v.normalized())]); Input.action_press("sag" if takil == 4 else "sol"); await bekle(0.4); Input.action_release("sag"); Input.action_release("sol")
				if takil > 16: birak(); ok("yuru " + str(p), false, "takildi %s" % o.global_position); return false
			else: takil = maxi(takil - 1, 0) if i % 120 == 0 else takil
	birak(); return ok("yuru %s" % p, false, "sure doldu: %s ilk=%s" % [o.global_position, ilk])

func _kapi(yon: Vector3) -> Kapi:
	for k: Kapi in d.kapilar:
		if k.acik_mi() or k.kirik or k._hareketli: continue
		var f := k.mrk - (o.global_position + Vector3.UP)
		if absf(f.y) < 1.2 and Vector2(f.x, f.z).length() < 1.15 and Vector3(f.x, 0, f.z).normalized().dot(yon) > 0.35: return k
	return null
func kapi_ac(k: Kapi) -> bool:
	for i in 5:
		for j in 25: bak(k.merkez()); await kare(); if o.hedef == k: break
		if o.hedef != k: yaz("  kapi %s hedeflenmedi (hedef=%s)" % [k.ad, o.hedef])
		await tus(k.etkilesim_bilgi().get("basili", 0.0))
		await bekle(0.35); if k.acik_mi(): await bekle(0.35); return true
	return false
func tus(sure: float) -> void: Input.action_press("etkiles"); await bekle(sure + 0.12); Input.action_release("etkiles"); await bekle(0.08)

func bul(m: String) -> Etkilesim:
	var iyi: Etkilesim = null
	for e: Etkilesim in _hepsi():
		if e.aktif and e.metin.begins_with(m) and (iyi == null or e.global_position.distance_to(o.global_position) < iyi.global_position.distance_to(o.global_position)): iyi = e
	return iyi
func _hepsi() -> Array:
	var l: Array = []; for c in d.yer.dinamik.get_children(): if c is Etkilesim: l.append(c)
	return l
func kullan(m: String, comel := false) -> bool:
	var i := 0; while bul(m) == null and i < 900: i += 1; await kare()
	var e := bul(m); if e == null: return ok("kullan '%s'" % m, false, "yok")
	var harita := o.get_world_3d().navigation_map; var p := e.global_position; var dene: Array = []
	for a in 16: for r in [0.75, 1.1, 1.45]:
		var q: Vector3 = p + Vector3(cos(a * TAU / 16), 0, sin(a * TAU / 16)) * r; q.y = o.global_position.y if absf(o.global_position.y - p.y) < 2.0 else p.y - 1.0
		var n := NavigationServer3D.map_get_closest_point(harita, Vector3(q.x, p.y - 0.8, q.z)); if Vector2(n.x - p.x, n.z - p.z).length() < 1.7 and p.y - n.y > -0.4 and p.y - n.y < 2.3 and not dene.any(func(z): return z.distance_to(n) < 0.3): dene.append(n)
	dene.sort_custom(func(a, b): return _yolu(a) + a.distance_to(p) < _yolu(b) + b.distance_to(p))
	for n in dene.slice(0, 7):
		if not await yuru(n, false, 0.22, 60.0): continue
		if comel: Input.action_press("comel"); await kare(); await kare(); Input.action_release("comel"); await bekle(0.4)
		_basildi = false
		for j in 45:
			if not is_instance_valid(e): break
			bak(e.global_position); await kare()
			if o.hedef == e: await tus(e.basili); break
		if comel: Input.action_press("comel"); await kare(); await kare(); Input.action_release("comel")
		if _basildi: _basildi = false; return ok("kullan '%s'" % m, true)
	return ok("kullan '%s'" % m, false, "hedeflenemedi p=%s oyuncu=%s hedef=%s aday=%d" % [p, o.global_position, o.hedef, dene.size()])
var _basildi := false
func _yolu(p: Vector3) -> float:
	var l := NavigationServer3D.map_get_path(o.get_world_3d().navigation_map, o.global_position, p, true); var t := 0.0
	for i in l.size() - 1: t += l[i].distance_to(l[i + 1])
	return t if l.size() > 1 and l[l.size() - 1].distance_to(p) < 0.6 else 500.0
func _process(_dt: float) -> void:
	for e in _hepsi() if is_instance_valid(d) and is_instance_valid(d.yer.dinamik) else []:
		if not e.kullanildi.is_connected(_bas): e.kullanildi.connect(_bas)
func _bas() -> void: _basildi = true

func yolu_izle(l: Array, kos := false) -> bool:
	for q in l: if not await yuru(Vector3(q.x, d.yukseklik(q.x, q.y), q.y), kos, 0.9): return false
	return true

func _ready() -> void:
	if has_meta("elle"): return
	o = Oyun.oyuncu; y = Oyun.yaratik; d = Oyun.dunya; Oyun.otomatik = true; var a: Dictionary = get_parent().arg; son = a.get("son", "a"); bit = int(a.get("bit", 10)); var bas := int(a.get("bas", 0))
	Oyun.sifirla(); Oyun.bolum = bas; Oyun.envanter.assign(ESYA.get(bas, [])); Oyun.kural_biliniyor = bas > 3
	if bas > 3: Oyun.bayrak["sandik_acik"] = true
	await bekle(1.5); t0 = Engine.get_physics_frames() / 60.0
	olum = a.get("olum", "0") == "1"
	var yedek := FileAccess.get_file_as_bytes(Oyun.KAYIT) if FileAccess.file_exists(Oyun.KAYIT) else PackedByteArray()
	Oyun.otomatik_kayit = olum
	Oyun.gercek_sure = a.get("gercek", "0") == "1"      # sesler gercek uzunlukta: kesilen satirlari gosterir
	await get_parent().baslat(bas); (Oyun.kaydet(bas) if olum else null); h().bitti.connect(func(s): bitti_ad = s); o.oldu.connect(func(): yaz("OYUNCU OLDU yer=%s" % o.global_position))
	while Oyun.bolum < bit and bitti_ad == "" and hata < 6 and o.durum != Oyuncu.Durum.OLU:
		var b := Oyun.bolum
		if olum: await bekle(4.0); await oldu_devam(b)
		yaz("--- bolum %d basladi" % b); await call("b%d" % b)
		if Oyun.bolum == b and bitti_ad == "": if not await kosul("bolum %d bitti" % b, func(): return Oyun.bolum != b or bitti_ad != "", 70.0): break
	if bit >= 10: ok("son", bitti_ad == son, bitti_ad)
	if olum:
		if yedek.is_empty(): DirAccess.remove_absolute(ProjectSettings.globalize_path(Oyun.KAYIT))
		else: FileAccess.open(Oyun.KAYIT, FileAccess.WRITE).store_buffer(yedek)
	print("[pilot] bas=%d bit=%d son=%s hata=%d sure=%.0f s yaratik en yakin=%.1f" % [bas, bit, bitti_ad, hata, zaman(), en_yakin]); get_tree().quit(1 if hata else 0)

var olum := false
var _yakalanan := {}
func oldu_devam(b: int) -> void:
	## olum ekranindan sonraki yol (ana._oldu testte calismaz): kayit okunur, bolum yeniden baslar
	var env := Oyun.envanter.duplicate(); var kayitli := int(Oyun.kayit_oku().get("bolum", -1))
	if o.durum != Oyuncu.Durum.OLU: o.ol()
	await bekle(1.0); Oyun.kayittan_yukle(); await get_parent().baslat(Oyun.bolum)
	h().bitti.connect(func(s): bitti_ad = s); await bekle(0.5)
	ok("bolum %d kayittan devam" % b, kayitli == b and Oyun.bolum == b and Oyun.envanter == env, "kayit=%d envanter=%s" % [kayitli, Oyun.envanter])
func yakalan(b: int) -> bool:
	## kovalamada durup yakalanmayi bekle, sonra kayittan devam et
	if not olum or _yakalanan.has(b): return false
	_yakalanan[b] = true; birak()
	await kosul("bolum %d yaratik yakaladi" % b, func(): return o.durum == Oyuncu.Durum.OLU, 60.0)
	await oldu_devam(b); await call("b%d" % b); return true
func b0() -> void:
	await kosul("arabadan indi", func(): return o.kontrol, 200.0); await yolu_izle([Vector2(1.6, 44), Vector2(1.6, 34), Vector2(0, 27), Vector2(-0.6, 18), Vector2(0.2, 9)]); await bekle(1.0); await yuru(Vector3(0.2, 0, 3.6))
func b1() -> void:
	await bekle(2.0); await kullan("Çay"); await kullan("Resme bak"); await bekle(1.0); await kullan("Oku"); await kosul("kiler gorevi", func(): return Oyun.gorev.begins_with("Kilere"), 60.0)
	await yuru(Vector3(-2.3, 0, -4.27), false, 0.5); await kullan("Kiler anahtar"); await yuru(Vector3(-2.0, -2.8, -0.6)); await kullan("Panoyu"); await bekle(0.8); await kullan("Yedek sigorta"); await kullan("Sigortayı değiştir"); await kullan("Şalteri"); await kosul("elektrik", func(): return Oyun.gorev == "Yukarı çık", 60.0)
	await yuru(Vector3(-2.3, 0, -4.27)); await yuru(Vector3(-0.85, 0, 2.3), false, 0.3); for i in 200: if Oyun.bolum == 1: bak(y.goz()); await kare()
func b2() -> void:
	await bekle(2.5); await kullan("Saate"); await yuru(Vector3(0.5, 0, -4.0)); await kapi_dene("arka"); await kosul("sandik gorevi", func(): return "sandı" in Oyun.gorev, 10.0); await kullan("Kaset 1")
func kapi_dene(ad: String) -> void:
	var k: Kapi = d.kapi[ad]; for i in 40: bak(k.merkez()); await kare()
	ok("kapi hedef " + ad, o.hedef == k); await tus(0.0)
func b3() -> void:
	y.saldirabilir = get_parent().arg.get("saldir", "0") == "1"; await kullan("Delikten"); await kosul("yaratik iceri girdi", func(): return y.avda(), 60.0); await kullan("Kilidi"); await kosul("sandik acildi", func(): return h()._im.has("sandik_acik"), 20.0); await kullan("Ahır anahtar"); await kullan("Kaseti al"); await kullan("Fotoğraf")
func b4() -> void:
	await bekle(1.0); await yuru(Vector3(0.5, 0, -4.0)); await yuru(Vector3(0.5, d.yukseklik(0.5, -6.6), -6.6)); await yolu_izle(Dunya.ARKA_YOL.slice(1)); await yuru(Vector3(-33.4, 0, -7))
func b5() -> void:
	await yuru(Vector3(-39.2, 0, -10.9), false, 0.6); await yuru(Vector3(-39.9, 0, -11.6), false, 0.6, 12.0); await kosul("tasma acildi", func(): return is_instance_valid(d.yer._e_tasma) and d.yer._e_tasma.aktif, 60.0); await kullan("Tasmayı"); await kosul("eve don", func(): return Oyun.gorev.begins_with("Elif'le"), 30.0)
	await yuru(Vector3(-31.0, 0, -7)); var g := Dunya.ARKA_YOL.duplicate(); g.reverse(); await yolu_izle(g.slice(1)); ok("elif yaninda", h().elif_.global_position.distance_to(o.global_position) < 5.0, "%.1f" % h().elif_.global_position.distance_to(o.global_position)); await yuru(Vector3(0.5, 0, -3.8))
func b6() -> void:
	await yuru(Vector3(3.4, 0, 2.3)); await kullan("Sobaya"); await kosul("hasan gorevi", func(): return "Hasan" in Oyun.gorev, 60.0); await yuru(Vector3(-3.0, 3.0, 2.0)); await kosul("kaset gorevi", func(): return "kaseti" in Oyun.gorev, 40.0); await kullan("Kaseti al", true); await kosul("teyp gorevi", func(): return "teyb" in Oyun.gorev, 40.0); await yuru(Vector3(0.6, 3.0, 2.0)); await bekle(3.0); await kullan("\"Yusuf")
func b7() -> void:
	if not Oyun.bayrak.get("k7_isik", false): await kosul("kontrol geldi", func(): return Oyun.gorev.begins_with("Kilerdeki"), 90.0); await yuru(Vector3(-2.0, -2.8, -0.6)); await kullan("Şalteri")
	await kosul("kovalama basladi", func(): return Oyun.gorev == "KAÇ", 30.0)
	if await yakalan(7): return
	for q in [Vector3(-8.8, -2.8, -1), Vector3(-17, -2.8, -1), Vector3(-17, -2.8, -9.5), Vector3(-33.0, -2.8, -9.5), Vector3(-38.2, 0, -9.5), Vector3(-33.0, 0, -7), Vector3(-30.8, 0, -6.6)]: if not await yuru(q, true, 0.8, 30.0): return
	yaz("ahirdan cikti, en yakin %.1f" % en_yakin); await yolu_izle(Dunya.YAN_YOL.slice(1), true); await yuru(Vector3(0, 0, 3.4), true)
func b8() -> void:
	await kosul("karar", func(): return Oyun.gorev == "Karar ver", 120.0)
	if son == "a": await yuru(Vector3(0, 0, 3.9)); await kapi_dene2()
	else: await kullan("Elif'in")
func kapi_dene2() -> void:
	var k: Kapi = d.kapi.on; for i in 40: bak(k.merkez()); await kare()
	ok("on kapi hedef", o.hedef == k, str(o.hedef)); await tus(0.75)
func b9() -> void:
	await kosul("kucakta kos", func(): return Oyun.gorev.begins_with("Karabaş"), 60.0)
	if await yakalan(9): return
	en_yakin = 99.0; await yolu_izle([Vector2(0, 7), Vector2(0.4, 11), Vector2(-0.6, 18), Vector2(0, 27), Vector2(1.6, 34), Vector2(0.9, 39.5)], true)
	await kosul("arabaya bin gorevi", func(): return Oyun.gorev == "Arabaya bin", 90.0); await yuru(Vector3(3.0, d.yukseklik(3.0, 49.0), 49.0), false, 0.8); await kullan("Arabaya")

func _engel(yon: Vector3) -> String:
	var k := KinematicCollision3D.new()
	if not o.test_move(o.global_transform.translated(Vector3.UP * 0.05), yon * 0.3, k): return "engel yok kapi_dis=%s" % [o.get_collision_exceptions()]
	return "engel=%s n=%s p=%s" % [(k.get_collider() as Node).name, k.get_normal().snappedf(0.01), k.get_position().snappedf(0.01)]
