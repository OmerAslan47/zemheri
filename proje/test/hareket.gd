extends Node
## Oyuncu mekaniklerinin sayisal testi. Gercek girdi eylemleriyle surulur.
var o: Oyuncu
var hata := 0
func _ready() -> void:
	o = Oyun.oyuncu; o.kontrol = true; Oyun.arayuz.karart(0.0, 0.01); Oyun.arayuz.oyunda = true
	await calis(); print("[test] hareket BITTI hata=", hata); get_tree().quit(1 if hata else 0)
func ok(ad: String, k: bool, not_ := "") -> void:
	print("[%s] %s %s" % ["GECTI" if k else "KALDI", ad, not_]); if not k: hata += 1
func bekle(s: float) -> void:
	for i in int(s * 60): await get_tree().physics_frame
func bas(a: String, s := 0.0) -> void:
	Input.action_press(a)
	if s > 0.0: await bekle(s); Input.action_release(a)
func koy(p: Vector3, yaw: float) -> void:
	o.isinla(p, yaw); await bekle(0.25)
func hiz() -> float: return Vector2(o.velocity.x, o.velocity.z).length()
func calis() -> void:
	# yurume: hizlanma, tepe hizi, durma mesafesi
	await koy(Vector3(0.6, 0.05, 4.0), 0.0)
	Input.action_press("ileri"); var t := 0
	while hiz() < Oyuncu.YURU * 0.95 and t < 120: t += 1; await get_tree().physics_frame
	ok("yurume hizlanma", t >= 5 and t <= 20, "%d kare" % t); await bekle(0.5); ok("yurume hizi", absf(hiz() - Oyuncu.YURU) < 0.1, str(hiz()))
	Input.action_release("ileri"); var a := o.global_position; await bekle(0.5); ok("durma mesafesi", a.distance_to(o.global_position) < 0.35 and hiz() < 0.02, str(a.distance_to(o.global_position)))
	# kosma + dayaniklilik
	await koy(Vector3(0.6, 0.05, 4.4), 0.0); Input.action_press("ileri"); await bas("kos", 1.1); ok("kosma hizi", o.global_position.z < 1.6, str(o.global_position)); Input.action_release("ileri"); await bekle(0.5)
	# ana merdiven cikis ve inis
	await koy(Vector3(-0.86, 0.05, 2.0), 0.0); Input.action_press("ileri"); var ymax := 0.0; var takildi := 0; var on := o.global_position
	for i in 300:
		await get_tree().physics_frame; ymax = maxf(ymax, o.global_position.y)
		if i > 20 and o.global_position.z > -3.9 and o.global_position.distance_to(on) < 0.012: takildi += 1
		on = o.global_position
		if o.global_position.z < -4.1: break
	Input.action_release("ileri"); ok("merdiven cikis", o.global_position.y > 2.95 and takildi < 3, "y=%.2f takilma=%d" % [o.global_position.y, takildi])
	await koy(Vector3(-0.86, 3.05, -4.2), PI); Input.action_press("ileri"); var hava := 0
	for i in 330:
		await get_tree().physics_frame
		if not o.is_on_floor(): hava += 1
	Input.action_release("ileri"); ok("merdiven inis", o.global_position.y < 0.1 and hava < 6, "y=%.2f havada=%d" % [o.global_position.y, hava])
	# kiler merdiveni
	Oyun.dunya.kapi["kiler"].kilit = ""; Oyun.dunya.kapi["kiler"].ayarla(100)
	await koy(Vector3(-2.3, 0.05, -4.27), PI / 2); Input.action_press("ileri"); await bekle(4.5); Input.action_release("ileri"); ok("kiler inis", o.global_position.y < -2.7, str(o.global_position))
	await koy(Vector3(-7.4, -2.75, -4.27), -PI / 2); Input.action_press("ileri"); await bekle(4.8); Input.action_release("ileri"); ok("kiler cikis", o.global_position.y > -0.05, str(o.global_position))
	# comelme ve alcak tavan
	await koy(Vector3(0.6, 0.05, 2.5), 0.0); await bas("comel", 0.1); await bekle(0.6); ok("comelme", o.comelmis and o._kapsul.height < 1.05, "")
	Input.action_press("ileri"); await bekle(0.6); ok("comel hizi", absf(hiz() - Oyuncu.COMEL) < 0.1, str(hiz())); Input.action_release("ileri"); await bas("comel", 0.1); await bekle(0.6); ok("ayaga kalkma", not o.comelmis and o._kapsul.height > 1.7, "")
	# giris basamagi (step-up) disaridan iceri
	Oyun.dunya.kapi["on"].ayarla(100); await koy(Vector3(0.1, -0.1, 9.0), 0.0); Input.action_press("ileri"); await bekle(3.2); Input.action_release("ileri"); ok("giris basamagi", o.global_position.z < 4.6 and o.global_position.y > -0.05, str(o.global_position))
	# engel asma
	var k := Oyun.dunya.kutu_carp(Oyun.dunya, Vector3(4.2, 0.45, 2.5), Vector3(1.6, 0.9, 0.4), "ahsap", false); await koy(Vector3(4.2, 0.05, 3.6), 0.0); Input.action_press("ileri"); await bekle(0.4); await bas("zipla", 0.05); await bekle(1.1); Input.action_release("ileri")
	ok("engel asma", o.global_position.z < 2.0 and o.global_position.y < 0.1, str(o.global_position)); k.queue_free()
	# kapi: ac, icinden gec, kapat; oyuncuyu itmemeli
	var kp: Kapi = Oyun.dunya.kapi["soba"]; await koy(Vector3(0.6, 0.05, 2.5), -PI / 2); var ps := o.global_position
	await bekle(0.2); ok("kapi hedefleme", o.hedef == kp, str(o.hedef)); await bas("etkiles", 0.05); await bekle(1.2); ok("kapi acildi", kp.acik_mi() and ps.distance_to(o.global_position) < 0.03, "aci=%.2f itme=%.3f" % [kp.aci, ps.distance_to(o.global_position)])
	Input.action_press("ileri"); await bekle(1.0); Input.action_release("ileri"); ok("kapidan gecis", o.global_position.x > 2.0, str(o.global_position))
	# kosarak omuz atma
	kp.ayarla(0); await koy(Vector3(3.9, 0.05, 2.5), PI / 2); Input.action_press("ileri"); Input.action_press("kos"); await bekle(1.3); Input.action_release("ileri"); Input.action_release("kos"); ok("omuzla kapi", kp.acik_mi() and o.global_position.x < 1.2, str(o.global_position))
	# duvardan gecmeme: her yonde kosarak it
	var bozuk := 0; for ad in ["mutfak", "soba_mutfak"]: Oyun.dunya.kapi[ad].ayarla(0); Oyun.dunya.kapi[ad].kilit = "yok"
	for i in 16:
		await koy(Vector3(4.2, 0.05, -2.5), TAU * i / 16.0); Input.action_press("ileri"); Input.action_press("kos"); await bekle(1.0); Input.action_release("ileri"); Input.action_release("kos")
		if not (o.global_position.x > 1.2 and o.global_position.x < 6.95 and o.global_position.z > -4.95 and o.global_position.z < 0.3 and absf(o.global_position.y) < 0.2): bozuk += 1; print("   kacis: ", i, o.global_position)
	ok("duvar gecirmez", bozuk == 0, "%d/16" % bozuk)
	# kiler merdiveninin dibindeki yan kenar: durustan yuruyunce takilmamali
	await koy(Vector3(-6.801178, -2.798963, -3.584030), 0.0); Input.action_press("ileri"); await bekle(1.0); Input.action_release("ileri"); ok("rampa dibi takilmaz", o.global_position.z < -3.95, str(o.global_position))
	# yatak altindaki kaset saklanma kutusuna kaybolmamali; yataga bakinca yine saklan cikmali
	Oyun.dunya.yer.dinamik_kur(6); await bekle(0.2)
	var kaset: Node3D = null
	for c in Oyun.dunya.yer.dinamik.get_children():
		if c is Etkilesim and c.global_position.distance_to(Vector3(-6.0, 3.02, 3.55)) < 0.1: kaset = c
	ok("yatak alti kaset var", kaset != null)
	if not kaset: return
	var yanlis := 0; var toplam := 0
	await koy(Vector3(-5.44, 3.05, 3.03), 0.0); await bas("comel", 0.1); await bekle(0.6)
	for p in [Vector3(-5.44, 3.05, 3.03), Vector3(-5.2, 3.05, 3.55), Vector3(-5.3, 3.05, 3.9), Vector3(-5.6, 3.05, 2.8)]:
		o.isinla(p); await bekle(0.3); await nisan(kaset.global_position)
		for i in 40:
			await get_tree().physics_frame; toplam += 1
			if o.hedef != kaset: yanlis += 1
	ok("yatak alti kaset hedeflenir", yanlis == 0, "%d/%d yanlis" % [yanlis, toplam])
	o.isinla(Vector3(-5.44, 3.05, 3.03)); await bekle(0.3); await nisan(Vector3(-5.8, 3.3, 4.1)); ok("yataga bakinca saklan", o.hedef is Saklanma, str(o.hedef))
func nisan(p: Vector3) -> void:
	for i in 30:
		var v := p - o.kamera.global_position; o.bakis = Vector2(atan2(-v.x, -v.z), atan2(v.y, Vector2(v.x, v.z).length())); await get_tree().physics_frame
