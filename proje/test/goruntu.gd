extends Node
## Pencereli goruntu denetimi (headless'ta calismaz): sahneleri kurar, goruntu alir, ara kare
## yumusatmasini ve kare suresini olcer. --cikti=klasor --parca=menu,odak,secim,yumusak,salter,araba,yakalanma,dolap,sure,pencere
var ana: Node
var o: Oyuncu
var y: Yaratik
var d: Dunya
var a: Arayuz
var hata := 0
var k := ""

func h() -> Hikaye: return Oyun.hikaye
func ok(ad: String, kosul_: bool, n := "") -> void:
	print("[%s] %s %s" % ["GECTI" if kosul_ else "KALDI", ad, n]); if not kosul_: hata += 1
func bekle(s: float) -> void: await get_tree().create_timer(s, true).timeout
func foto(ad: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_jpg("%s/%s.jpg" % [k, ad], 0.86); print("[foto] ", ad)
func yalin(n: int) -> void:
	## hikaye sahneleri calismadan n. bolumun dunyasini kurar
	get_tree().paused = false; a.temizle(); Ses.hepsini_kes(0.05)
	var s: Hikaye = ana._yeni_hikaye(); s.o = o; s.d = d; s.y = y; s.a = a; s.yer = d.yer; s.ortam_serbest = false
	Oyun.sifirla(); Oyun.bolum = n; s.dunyayi_kur(n); a.oyunda = true; o.kamera.current = true; o.durum = Oyuncu.Durum.SERBEST; o.kontrol = true; a.karart(0.0, 0.01); await bekle(0.8)
func bak(p: Vector3) -> void:
	var v := p - o.kamera.global_position; o.bakis = Vector2(atan2(-v.x, -v.z), atan2(v.y, Vector2(v.x, v.z).length()))
func git(p: Vector3, yaw := 0.0) -> void:
	o.isinla(p, yaw); d._ic = 1.0 if d.bolge_bul(p) != "dis" else 0.0; d._yeralti = 1.0 if p.y < -1.0 else 0.0

func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	ana = get_parent(); o = Oyun.oyuncu; y = Oyun.yaratik; d = Oyun.dunya; a = Oyun.arayuz
	k = ana.arg.get("cikti", "user://goruntu"); DirAccess.make_dir_recursive_absolute(k)
	await bekle(1.5)
	for p: String in ana.arg.get("parca", "menu,odak,secim,yumusak,salter,araba,yakalanma,dolap,sure").split(","):
		print("--- ", p); await call("p_" + p)
	print("[test] goruntu BITTI hata=", hata); get_tree().quit(1 if hata else 0)

# ------------------------------------------------------------------ menu: 22, 27, 33
func p_menu() -> void:
	ana._menu(); await bekle(4.0); await foto("menu")
	a.kunye_menu(a.ana_menu); await bekle(0.5); await foto("33_kunye"); a.menu_kapat()
	await yalin(3); git(Vector3(0.7, 0.05, 4.3)); a.karart(1.0, 0.05); await bekle(0.4); a.duraklat_menu(); await bekle(0.5); await foto("22_duraklat_karanlikta")
	ok("22 menu karartmanin ustunde", a._menu.get_index() > a._kara.get_index())
	get_tree().paused = false; a.menu_kapat(); a.karart(0.0, 0.01); await bekle(0.3)
	Oyun.defter.append({"baslik": "Deneme notu", "metin": "Kapıyı açma.\nSesi tanırsan da açma.", "stil": "el", "resim": ""})
	a.duraklat_menu(); a.defter_menu(); await bekle(0.3)
	for b: Button in a._menu.find_children("*", "Button", true, false):
		if b.text == "Deneme notu": b.pressed.emit(); break
	await bekle(0.9); await foto("27_defterden_not"); ok("27 not okunurken oyun durur", get_tree().paused and a._okunuyor)
	a._okundu.emit(); await bekle(0.6); ok("27 kapaninca deftere doner", get_tree().paused and is_instance_valid(a._menu))
	get_tree().paused = false; a.menu_kapat()
	a.jenerik()
	for i in 7:
		await bekle(2.3); await foto("33_jenerik_%d" % i); await bekle(2.3)
	await bekle(1.0); a.karart(0.0, 0.01)

# ------------------------------------------------------------------ 25: gercek odak kaybi (pencere kucultulur)
var odak_kaydi: Array[String] = []
func _notification(n: int) -> void:
	if n == NOTIFICATION_APPLICATION_FOCUS_OUT: odak_kaydi.append("gitti@%d" % Time.get_ticks_msec())
	elif n == NOTIFICATION_APPLICATION_FOCUS_IN: odak_kaydi.append("geldi@%d" % Time.get_ticks_msec())

func baska_pencere(sn: int) -> void:
	## baska bir uygulama gercekten one gecer (Alt+Tab gibi), sn saniye sonra kendini kapatir ve odak geri doner
	var kod := "Add-Type -AssemblyName System.Windows.Forms; $f = New-Object Windows.Forms.Form; $f.Text = 'odak denemesi'; $f.TopMost = $true; $t = New-Object Windows.Forms.Timer; $t.Interval = %d; $t.add_Tick({ $f.Close() }); $f.add_Shown({ $f.Activate(); $t.Start() }); [void]$f.ShowDialog()" % (sn * 1000)
	OS.create_process("powershell.exe", ["-NoProfile", "-WindowStyle", "Hidden", "-Command", kod])

func odak_bekle(ne: String, sn: float) -> bool:
	var son := Time.get_ticks_msec() + sn * 1000.0
	while Time.get_ticks_msec() < son:
		if odak_kaydi.any(func(x: String): return x.begins_with(ne)): return true
		await get_tree().process_frame
	return false

func p_odak() -> void:
	await yalin(3); git(Vector3(0.7, 0.05, 4.3)); DisplayServer.window_move_to_foreground(); await bekle(1.0)
	odak_kaydi.clear(); baska_pencere(5)
	ok("25 baska pencere odagi aldi", await odak_bekle("gitti", 8.0), str(odak_kaydi)); await bekle(1.0)
	ok("25 odak gidince oyun duraklar ve menu gorunur", get_tree().paused and is_instance_valid(a._menu) and a._menu.is_inside_tree())
	await odak_bekle("geldi", 10.0); await bekle(1.0); await foto("25_odak_sonrasi")
	ok("25 donunce menu durur, oyun kendiliginden akmaz", get_tree().paused and is_instance_valid(a._menu), str(odak_kaydi))
	get_tree().paused = false; a.menu_kapat(); DisplayServer.window_move_to_foreground(); await bekle(1.0)
	var r := [99]; var bekleyen := func(): r[0] = await a.sec(["Evet", "Hayır"], 6.0, "Kimsin?")
	odak_kaydi.clear(); baska_pencere(9); bekleyen.call()
	ok("25 secimde baska pencere odagi aldi", await odak_bekle("gitti", 5.0), str(odak_kaydi)); await bekle(6.5)
	ok("25 secimde odak yokken sure durur, menu acilmaz", r[0] == 99 and get_tree().paused and not is_instance_valid(a._menu), "sonuc=%s %s" % [r[0], odak_kaydi])
	ok("25 odak geri geldi", await odak_bekle("geldi", 8.0), str(odak_kaydi)); await bekle(0.5)
	ok("25 odak gelince secim surer", not get_tree().paused and r[0] == 99)
	await bekle(6.5); ok("25 sonra sure dolar", r[0] == -1, "sonuc=%s" % r[0])

# ------------------------------------------------------------------ 26
func p_secim() -> void:
	await yalin(3); git(Vector3(0.7, 0.05, 4.3))
	var bekleyen := func(): await a.sec(["Yusuf.", "Yusuf Karaca.", "Kimse değilim."], 30.0, "Kimsin?")
	Ses.konus("g_01"); bekleyen.call(); a.dusun("Ninem ne demişti? Cevapta \"kara\" geçecek.", 20.0); await bekle(1.2); await foto("26_secim_altyazi")
	ok("26 altyazi dugmelerin ustunde", a._alt_kutu.get_global_rect().end.y <= a._sec.get_global_rect().position.y, "alt=%s sec=%s" % [a._alt_kutu.get_global_rect(), a._sec.get_global_rect()])
	a._secildi.emit(0); await bekle(0.5)

# ------------------------------------------------------------------ 29: ara kare yumusatmasi
func olc(n: Node3D, kare: int) -> Dictionary:
	## her cizim karesinde dugumun cizilen yerini okur: kac karede yer degistirmis
	var say := 0; var toplam := 0; var onceki := n.get_global_transform_interpolated()
	for i in kare:
		await get_tree().process_frame
		var t := n.get_global_transform_interpolated(); toplam += 1
		if t.origin.distance_to(onceki.origin) > 0.00002 or t.basis.x.distance_to(onceki.basis.x) > 0.00002: say += 1
		onceki = t
	return {"oran": float(say) / toplam, "metin": "%d/%d karede hareket" % [say, toplam]}

func isinlanma(n: Node3D, p: Vector3, ad: String) -> void:
	await get_tree().physics_frame; await get_tree().process_frame
	n.global_position = p; var en := 0.0
	for i in 6:
		await get_tree().process_frame
		en = maxf(en, n.get_global_transform_interpolated().origin.distance_to(n.global_position))
	ok("29 isinlanmada kayma yok: " + ad, en < 0.12, "en buyuk sapma %.3f m" % en)

func p_yumusak() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); Engine.max_fps = 144
	Engine.physics_ticks_per_second = 30      # fark belirgin olsun: yumusatma yoksa her 4-5 karede bir ziplar
	await yalin(3); git(Vector3(4.2, 3.05, 4.0))
	# yaratik yuruyor
	y.ortaya_cik(Vector3(0.6, 0.02, 4.0), 0.0); y.durum = Yaratik.D.SAHNE; y.sahne_hedef = Vector3(0.6, 0.02, -4.0); y.sahne_hiz = 1.6; await bekle(0.6)
	var r := await olc(y, 120); ok("29 yaratik her karede ilerler", r.oran > 0.9, r.metin)
	y.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; await bekle(0.2)
	r = await olc(y, 60); ok("29 denetim: yumusatma kapaliyken takiliyor", r.oran < 0.5, r.metin)
	y.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; y.durum = Yaratik.D.SAHNE; y.sahne_hedef = y.global_position; await bekle(0.3)
	await isinlanma(y, Vector3(-4.2, 0.02, 2.5), "yaratik")
	y.gizle()
	# Elif ve Karabas yuruyor
	for tur in ["elif", "karabas"]:
		var kisi := Kisi.kur(d.yer, tur, Vector3(0.6, 0.02, 4.0), PI, false); await bekle(0.3); kisi.git(Vector3(0.6, 0.02, -4.0), 1.4); await bekle(0.5)
		r = await olc(kisi, 120); ok("29 %s her karede ilerler" % tur, r.oran > 0.9, r.metin)
		kisi.hedef = Vector3.INF; await bekle(0.3); await isinlanma(kisi, Vector3(-4.2, 0.02, 2.5), tur); kisi.queue_free()
	# kapi
	var kp: Kapi = d.kapi["arka"]; kp.ayarla(0); kp.kilit = ""; await bekle(0.3); kp.ac(Vector3(0, 0, 0), Kapi.Hiz.YAVAS); await bekle(0.08)
	r = await olc(kp, 40); ok("29 kapi her karede doner", r.oran > 0.85, r.metin)
	await bekle(1.0); kp.ayarla(0); await get_tree().process_frame
	ok("29 kapi aninda kapaninca kayma yok", kp.get_global_transform_interpolated().basis.x.distance_to(kp.global_basis.x) < 0.02)
	# sise
	var s := Sise.new(); d.yer.dinamik.add_child(s); s.global_position = Vector3(0.6, 1.8, 3.0); s.reset_physics_interpolation(); s.linear_velocity = Vector3(0, 2.0, -2.5); await bekle(0.1)
	r = await olc(s, 40); ok("29 sise her karede ilerler", r.oran > 0.9, r.metin)
	Engine.physics_ticks_per_second = 60; Engine.max_fps = 0; DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED)

# ------------------------------------------------------------------ salter, araba, arabadaki Elif
func p_salter() -> void:
	await yalin(7); d.elektrik(false); o.fener_var = true; o.fener_acik = true; d.yer.pano_hazir()
	git(Vector3(0.0, -2.75, -0.6), -PI / 2); bak(d.yer.pano_yeri - Vector3.UP * 0.15); await bekle(1.0); await foto("salter_inik")
	d.yer._salter_kaldir(); await bekle(0.6); await foto("salter_yukari")

func p_araba() -> void:
	await yalin(9); d.elektrik(false); d.firtina = 0.8; o.fener_var = true; o.fener_acik = false
	git(Vector3(-1.9, -0.2, 46.6)); bak(d.yer.araba.global_position + Vector3.UP * 0.9); d.yer.araba_kapisi(true); await bekle(1.2); await foto("araba_lamba_acik")
	d.yer.araba_kapisi(false); await bekle(0.8); await foto("araba_lamba_kapali")
	d.safak = 1.0; d.firtina = 0.1; h()._arabada_otur()
	var on := Kisi.kur(d.yer, "elif", d.yer.araba_yolcu.global_position, d.yer.araba_yolcu.global_rotation.y, true); on.set_physics_process(false); on.oynat("otur-loop", 0.0)
	for n in on.find_children("*_kar", "", true, false): n.visible = false
	await bekle(1.2); await foto("arabada_one")
	bak(on.bas() - Vector3.UP * 0.35); await bekle(1.0); await foto("arabada_elif")
	ok("arabada Elif cizimi yerinde", on.get_global_transform_interpolated().origin.distance_to(on.global_position) < 0.05)

# ------------------------------------------------------------------ yakalanma yakin plani
func p_yakalanma() -> void:
	await yalin(3); git(Vector3(0.7, 0.05, 3.0)); o.fener_var = true; o.fener_acik = true; await bekle(0.5)
	y.ortaya_cik(Vector3(0.7, 0.02, 0.8), PI); Oyun.kural_biliniyor = true; y.soru_hakki = true; y._soru_sira = 0; y._yakala()
	await bekle(0.25); await foto("yakalanma_1"); await bekle(0.35); await foto("yakalanma_2"); await bekle(0.8); await foto("yakalanma_soru")
	print("[olc] goz-kamera %.2f m, yuz-kamera %.2f m" % [y.goz().distance_to(o.kamera.global_position), y.yuz().distance_to(o.kamera.global_position)])
	await bekle(1.0); a._secildi.emit(1); await bekle(2.0); await foto("yakalanma_sonra"); ok("dogru cevaptan sonra serbest", o.durum == Oyuncu.Durum.SERBEST)

# ------------------------------------------------------------------ dolap onunde egilme
func p_dolap() -> void:
	await yalin(3); o.fener_var = true
	var s: Saklanma = get_tree().get_nodes_in_group("saklanma").filter(func(x): return x.tur == "dolap")[0]
	var disa := s.cikis.global_position - s.global_position; disa.y = 0; disa = disa.normalized()
	git(s.cikis.global_position); await bekle(0.3); Input.action_press("zipla"); await s.etkiles(o); await bekle(0.6)
	y.ortaya_cik(s.cikis.global_position + disa * 0.9, atan2(disa.x, disa.z)); y.durum = Yaratik.D.ARA; y._ara_kalan = 30.0; y.bekle = 0.0; y._ara_nokta.clear(); y._ara_nokta.append(s.cikis.global_position); y._gordu_sakladi = 0.0
	await bekle(1.3); await foto("dolap_egilme_icerden")
	# oyuncu yuze bakarsa (saklanirken bakis sinirli)
	var v := y.yuz() - o.kamera.global_position; var orta := o.bakis; o.bakis = Vector2(clampf(atan2(-v.x, -v.z), orta.x - s.sinir.x, orta.x + s.sinir.x), clampf(atan2(v.y, Vector2(v.x, v.z).length()), -s.sinir.y, s.sinir.y))
	await bekle(0.3); await foto("dolap_egilme_yuze_bakis"); print("[olc] yuz(yerel) %s goz(yerel) %s anim=%s" % [s.to_local(y.yuz()).snappedf(0.01), s.to_local(o.kamera.global_position).snappedf(0.01), y.anim.current_animation]); o.bakis = orta
	for i in 3: await bekle(0.5); await foto("dolap_egilme_%d" % i); print("[olc] yuz(yerel) %s" % s.to_local(y.yuz()).snappedf(0.01))
	var kam := Camera3D.new(); kam.fov = 70; add_child(kam); kam.global_position = s.global_position + disa * 1.0 + disa.cross(Vector3.UP) * 1.9 + Vector3.UP * 1.5; kam.look_at(s.global_position + disa * 0.7 + Vector3.UP * 1.1); kam.current = true
	d.elektrik(true); await bekle(0.6); await foto("dolap_egilme_yandan")
	print("[olc] yaratik dolap yuzeyinden %.2f m" % s.to_local(y.global_position).z)
	o.kamera.current = true; kam.queue_free(); Input.action_release("zipla"); y.gizle()

## her animasyonda yuzun yuksekligi ve one uzakligi (headless da olur): g.py test goruntu 60 --parca=yuz
func p_yuz() -> void:
	await yalin(3); y.ortaya_cik(Vector3(0.6, 0.0, 3.0), 0.0); y.set_physics_process(false); await bekle(0.3)
	for ad: String in y.anim.get_animation_list():
		y.anim.play(ad); y.anim.seek(y.anim.get_animation(ad).length * 0.6, true); await bekle(0.05)
		print("[olc] %s yuz(yerel)=%s boy=%.2f s" % [ad, y.to_local(y.yuz()).snappedf(0.01), y.anim.get_animation(ad).length])
	y.set_physics_process(true); y.gizle()

# ------------------------------------------------------------------ ses dengesi (kayit alir; sonuc: araclar/ses_olc.py)
var _kayit: AudioEffectRecord
func kayit(ad: String, sure: float) -> void:
	_kayit.set_recording_active(true); await bekle(sure); _kayit.set_recording_active(false)
	_kayit.get_recording().save_to_wav("%s/%s.wav" % [ana.arg.cikti, ad])

func sustur(adlar: Array, ac: bool) -> void:
	for ad in ["Dunya", "Muzik", "Konusma"]: AudioServer.set_bus_mute(AudioServer.get_bus_index(ad), (ad in adlar) and ac)

## hizlandirmasiz calistirilir: godot --headless --path proje -- --test=goruntu --parca=ses --cikti=KLASOR
func p_ses() -> void:
	await yalin(3); Oyun.gercek_sure = true; h().ortam_serbest = false; o.kontrol = false; DirAccess.make_dir_recursive_absolute(ana.arg.cikti)
	_kayit = AudioEffectRecord.new(); AudioServer.add_bus_effect(0, _kayit)
	var radyo: AudioStreamPlayer3D
	var sahneler := {
		"hol": [Vector3(0.7, 0.05, 4.3), {"ruzgar_ic_loop": -11.0}, {"gerilim_1_loop": -13.0, "gerilim_2_loop": -12.0}, 0.5],
		"kovalama": [Vector3(0.7, 0.05, 4.3), {"ruzgar_ic_loop": -11.0}, {"kovalama_loop": -4.0}, 1.0],
		"firtina": [Vector3(-12.0, 0.1, 6.0), {"firtina_agir_loop": -5.0, "ruzgar_dis_loop": -12.0}, {"gerilim_2_loop": -16.0}, 0.3],
		"sabah": [Vector3(0.0, 0.1, 9.0), {"ruzgar_dis_loop": -9.0}, {"sabah": -9.0}, 0.0],
		"araba": [Vector3(0.0, 0.1, 30.0), {"araba_ici_loop": -10.0}, {}, 0.0]}
	for ad: String in sahneler:
		var v: Array = sahneler[ad]; git(v[0]); Ses.ortam(v[1], 0.3); Ses.muzik(v[2], 0.3); d.firtina = 1.4 if ad == "firtina" else 1.0
		if ad == "kovalama": y.ortaya_cik(o.global_position - o.global_basis.z * 3.0, PI); y.durum = Yaratik.D.SAHNE; y.sahne_hedef = y.global_position; await bekle(0.2); y.set_physics_process(false)
		if ad == "araba": radyo = Ses.dongu3("radyo_turku_loop", o, -12.0, 12.0); radyo.position = Vector3(0.35, 1.2, -0.6)
		o.korku = v[3]; await bekle(3.0)
		await kayit("zemin_" + ad, 6.0)
		sustur(["Konusma"], true); Ses.konus("b2_01"); await bekle(0.7); await kayit("kisik_" + ad, 3.0); Ses.sus(); sustur([], true); await bekle(2.0)
		if ad == "kovalama": y.set_physics_process(true); y.gizle()
		if radyo: radyo.queue_free(); radyo = null
	Ses.hepsini_kes(0.1); o.korku = 0.0; await bekle(3.0); sustur(["Dunya", "Muzik"], true)
	var yanimda := Node3D.new(); add_child(yanimda)
	for e in [["normal", "b2_03", null], ["fisilti", "b1_06", null], ["bagirma", "b1_18", null], ["elif_2m", "p01", yanimda], ["telsiz", "p03", null], ["kaset", "k1_01", null], ["kapi", "h_01", null], ["ruzgarda", "f_01", null]]:
		git(Vector3(0.7, 0.05, 4.3)); yanimda.global_position = o.global_position - o.global_basis.z * 2.0 + Vector3.UP * 1.2
		Ses.konus(e[1], e[2]); await bekle(0.15); await kayit("konusma_" + e[0], 2.4); Ses.sus(); await bekle(1.5)
	sustur([], true); print("[olc] kayitlar tamam")

# ------------------------------------------------------------------ kat katmani goruntuyu degistiriyor mu (fenersiz, yalniz oda isigi)
func p_katfoto() -> void:
	await yalin(3); o.fener_acik = false; o.kontrol = false; d.firtina = 0.1; d.elektrik(true); DirAccess.make_dir_recursive_absolute(ana.arg.cikti)
	var yerler := {"hol": Vector3(0.7, 0.05, 4.3), "salon": Vector3(3.0, 0.05, 3.6), "ust": Vector3(0.7, 3.05, 4.2)}
	for ad: String in yerler:
		git(yerler[ad]); var p := o.global_position - o.global_basis.z * 2.6; p.y = yerler[ad].y - 0.05
		y.ortaya_cik(p, PI); y.durum = Yaratik.D.SAHNE; y.sahne_hedef = y.global_position; await bekle(0.6); y.set_physics_process(false); y.anim.pause()
		for tur in ["yeni", "eski"]:
			y.model.set_meta("kat", 1 if tur == "yeni" else -1); d.karakter_katmani(y.model, p if tur == "yeni" else Vector3(0, 0, 20))
			await bekle(1.0); await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_jpg("%s/kat_%s_%s.jpg" % [ana.arg.cikti, ad, tur], 0.9)
			print("[olc] %s %s katman=%d" % [ad, tur, (y.model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).layers])
		y.set_physics_process(true); y.gizle()

# ------------------------------------------------------------------ kare suresi (konusma + muzik acikken)
func p_sure() -> void:
	await yalin(3); o.fener_var = true; o.fener_acik = true; o.kontrol = false
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Ses.muzik({"gerilim_2_loop": -12.0, "kovalama_loop": -12.0}, 0.5); Ses.ortam({"ruzgar_dis_loop": -10.0}, 0.5)
	var yerler := {"hol": [Vector3(0.7, 0.05, 4.3), 0.0], "soba": [Vector3(2.0, 0.05, 0.7), -2.3], "ust": [Vector3(0.7, 3.05, 4.2), 0.0], "kiler": [Vector3(-6.3, -2.75, -3.8), -2.3], "tunel": [Vector3(-9.0, -2.75, -1.0), 1.57], "ahir": [Vector3(-32.8, 0.05, -7.0), 1.35], "on": [Vector3(0.6, 0.0, 17), 0.0], "araba": [Vector3(-1.8, -0.2, 46.5), 3.6]}
	for ad: String in yerler:
		git(yerler[ad][0], yerler[ad][1]); d.elektrik(true); d.firtina = 1.2
		y.ortaya_cik(o.global_position - o.global_basis.z * 3.0, yerler[ad][1] + PI); y.durum = Yaratik.D.SAHNE; y.sahne_hedef = y.global_position
		await bekle(1.2); Ses.konus("k3_01")
		var sureler: Array[float] = []; var son := Time.get_ticks_usec()
		for i in 240:
			await get_tree().process_frame; var t := Time.get_ticks_usec(); sureler.append((t - son) / 1000.0); son = t
		sureler.sort(); var top := 0.0
		for x in sureler: top += x
		ok("1080p %s" % ad, top / sureler.size() < 16.7, "ort %.1f ms, %%95 %.1f ms, en kotu %.1f ms, konusma=%s pencere=%s" % [top / sureler.size(), sureler[int(sureler.size() * 0.95)], sureler[-1], Ses.konusuyor(), DisplayServer.window_get_size()])
		y.gizle()

## karakter modellerinin agirligi (headless da olur): --parca=agirlik
func p_agirlik() -> void:
	await yalin(3); y.ortaya_cik(Vector3(0.6, 0.0, 3.0), 0.0)
	for n: MeshInstance3D in y.model.find_children("*", "MeshInstance3D", true, false):
		var t := 0; var yuzey := n.mesh.get_surface_count()
		for i in yuzey:
			var dizi := n.mesh.surface_get_arrays(i); var ind: Variant = dizi[Mesh.ARRAY_INDEX]
			t += (ind.size() if ind != null and ind.size() > 0 else (dizi[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
		print("[olc] %s yuzey=%d ucgen=%d golge=%d boyut=%s" % [n.name, yuzey, t, n.cast_shadow, n.get_aabb().size.snappedf(0.01)])
	var isik := 0
	for l: Light3D in d.find_children("*", "Light3D", true, false):
		if l.visible and l.shadow_enabled and l.global_position.distance_to(y.global_position) < (l.omni_range if l is OmniLight3D else 8.0):
			isik += 1; print("[olc] lamba %s menzil=%.1f enerji=%.2f bolge=%s" % [l.global_position.snappedf(0.1), l.omni_range if l is OmniLight3D else 0.0, l.light_energy, d.bolge_bul(l.global_position)])
	print("[olc] yaratiga golge veren lamba: ", isik)
	var g: MeshInstance3D = y.model.find_children("*", "MeshInstance3D", true, false)[0]; y.durum = Yaratik.D.SAHNE; var beklenen := {"alt": [Vector3(0.6, 0.0, 3.0), 512], "ust": [Vector3(0.6, 3.0, 2.4), 1024], "kiler": [Vector3(-2.0, -2.8, 0.0), 2048], "merdiven": [Vector3(0.6, 1.4, 0.0), 1], "dis": [Vector3(0.0, 0.0, 12.0), 1]}
	for ad: String in beklenen:
		y.global_position = beklenen[ad][0]; d.karakter_katmani(y.model, y.global_position)
		ok("kat %s" % ad, g.layers == beklenen[ad][1], "katman=%d" % g.layers)
	var maskeli := 0
	for l: Light3D in d.lambalar: maskeli += int(l.light_cull_mask & 0xE00 != 0xE00)
	ok("kat lambalari isaretli", maskeli >= 8, "%d/%d" % [maskeli, d.lambalar.size()]); y.gizle()

## holun 8 m cevresinde golge veren agir aglar (headless): --parca=agir
func p_agir() -> void:
	await yalin(3); var l: Array = []; var toplam := 0
	for n: MeshInstance3D in d.find_children("*", "MeshInstance3D", true, false):
		if n.mesh == null or not n.is_visible_in_tree() or n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF: continue
		var kutu := n.global_transform * n.get_aabb()
		if kutu.get_center().distance_to(Vector3(0.7, 1.5, 2.0)) - kutu.size.length() * 0.5 > 6.5: continue
		var t := 0
		for i in n.mesh.get_surface_count():
			var dizi := n.mesh.surface_get_arrays(i); var ind: Variant = dizi[Mesh.ARRAY_INDEX]
			t += (ind.size() if ind != null and ind.size() > 0 else (dizi[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
		toplam += t; var yol := str(n.get_path()).split("/"); l.append([t, n.mesh.get_surface_count(), "/".join(yol.slice(maxi(0, yol.size() - 3))), kutu.size.snappedf(0.01)])
	l.sort_custom(func(x, z): return x[0] > z[0])
	print("[olc] golge veren ag: %d, toplam ucgen %d" % [l.size(), toplam])
	for x in l.slice(0, 25): print("[olc] %7d yuzey=%d %s %s" % x)

## holdeki yukun nereden geldigi: --parca=hol
func p_hol() -> void:
	await yalin(3); o.fener_var = true; o.fener_acik = true; o.kontrol = false
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); var vr := get_viewport().get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(vr, true)
	git(Vector3(0.7, 0.05, 4.3)); d.firtina = 1.2
	for durum in ["yaratiksiz", "yaratikli"]:
		if durum == "yaratikli": y.ortaya_cik(o.global_position - o.global_basis.z * 3.0, PI); y.durum = Yaratik.D.SAHNE; y.sahne_hedef = y.global_position
		await bekle(2.0); var bas := Time.get_ticks_usec(); var gpu := 0.0; var cpu := 0.0
		for i in 200: await get_tree().process_frame; gpu += RenderingServer.viewport_get_measured_render_time_gpu(vr); cpu += RenderingServer.viewport_get_measured_render_time_cpu(vr)
		print("[olc] hol %s: kare %.1f ms, gpu %.1f, cizim_cpu %.1f, cizim=%d ucgen=%d" % [durum, (Time.get_ticks_usec() - bas) / 200000.0, gpu / 200, cpu / 200, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])

# ------------------------------------------------------------------ 32 (--pencere OLMADAN calistirilir)
func p_pencere() -> void:
	ok("32 tam ekranda baslar", DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN, str(DisplayServer.window_get_size()))
	Ayar.ver("tam_ekran", false); await bekle(1.5)
	var r := DisplayServer.screen_get_usable_rect(DisplayServer.window_get_current_screen()); var p := DisplayServer.window_get_position_with_decorations(); var b := DisplayServer.window_get_size_with_decorations()
	ok("32 pencere ekrana sigar", r.encloses(Rect2i(p, b)), "pencere=%s %s kullanilabilir=%s" % [p, b, r]); await foto("32_pencere")
	Ayar.ver("tam_ekran", true); await bekle(1.5)
	ok("32 tam ekrana doner", DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN)

# ------------------------------------------------------------------ yakalanma: soru boyunca seri kare
func p_yakseri() -> void:
	await yalin(3); git(Vector3(0.7, 0.05, 3.0)); o.fener_var = true; o.fener_acik = true; await bekle(0.5)
	y.ortaya_cik(Vector3(0.7, 0.02, 0.8), PI); Oyun.kural_biliniyor = true; y.soru_hakki = true; y._soru_sira = 0; y._yakala()
	for i in 10: await bekle(0.45); await foto("yak_%02d" % i)
	a._secildi.emit(1); await bekle(1.0)

# ------------------------------------------------------------------ araba: acilis gorusu, yolcu, sahne disindan bakis
func p_arabaic() -> void:
	await yalin(0); d.elektrik(true); h()._arabada_otur(); var g := OmniLight3D.new(); g.omni_range = 1.3; g.light_energy = 0.3; g.light_color = Color(0.85, 0.72, 0.45); g.shadow_enabled = false; d.yer.araba_goz.add_child(g); g.position = Vector3(0.1, -0.20, -0.62)
	o.fener_acik = false; await bekle(1.0); await foto("ic_gece"); g.queue_free()
	d.safak = 1.0; d.firtina = 0.1; var on := Kisi.kur(d.yer, "elif", d.yer.araba_yolcu.global_position, d.yer.araba_yolcu.global_rotation.y, true); on.set_physics_process(false); on.oynat("otur-loop", 0.0)
	for n in on.find_children("*_kar", "", true, false): n.visible = false
	await bekle(1.2); await foto("ic_gunduz"); bak(on.kafa_yeri()); await bekle(0.6); await foto("ic_elif"); on.yuzune_bak(o.kamera.global_position, 1.0); await bekle(1.2); await foto("ic_elif2")
	var c := Camera3D.new(); d.yer.araba.add_child(c); c.fov = 60; c.near = 0.02
	c.position = Vector3(0.05, 1.12, 0.35); c.look_at(d.yer.araba.to_global(Vector3(-0.36, 0.85, -0.2))); c.current = true; await bekle(0.5); await foto("ic_onden")
	on.global_transform = d.yer.araba_arka.global_transform; await bekle(0.4); c.position = Vector3(0.1, 1.2, 0.1); c.look_at(d.yer.araba.to_global(Vector3(-0.3, 0.8, -0.9))); await bekle(0.3); await foto("ic_arka")
	c.queue_free(); o.kamera.current = true; await bekle(0.1); h().elif_ = on; h().arkaya_don(1.5); await bekle(1.6); await foto("ic_arka_goz"); on.yuzune_bak(o.kamera.global_position, 1.5); await bekle(0.8); await foto("ic_arka_goz2"); await bekle(1.0); await foto("ic_arka_goz3")

# ------------------------------------------------------------------ yakalanma: comelik ve karanlikta (fener kapali), fotograf + olcum
func p_yakcomel() -> void:
	await yalin(3); git(Vector3(0.7, 0.05, 3.0)); d.elektrik(false); o.fener_var = true; o.fener_acik = false; Input.action_press("comel"); await bekle(1.0); print("[olc] comelik goz %.2f" % o._goz); Input.action_release("comel")
	y.ortaya_cik(Vector3(0.7, 0.02, 0.8), PI); Oyun.kural_biliniyor = true; y.soru_hakki = true; y._soru_sira = 0; y._yakala()
	await bekle(0.5); await foto("comel_0"); await bekle(1.3); await foto("comel_1")
	ok("comelik yakalanma: yaratik zeminde", absf(y.global_position.y - o.global_position.y) < 0.12, "fark %.2f goz %.2f" % [y.global_position.y - o.global_position.y, o._goz])
	a._secildi.emit(1); await bekle(1.0); ok("sonra serbest", o.durum == Oyuncu.Durum.SERBEST)

func p_yaksakli() -> void:
	## dolaptan ve yatak altindan yakalanma
	for tur in ["dolap", "yatak"]:
		await yalin(3); o.fener_var = true; var l := get_tree().get_nodes_in_group("saklanma").filter(func(x): return x.tur == tur)
		if l.is_empty(): print("[olc] tur yok: ", tur, " var olanlar: ", get_tree().get_nodes_in_group("saklanma").map(func(x): return x.tur)); continue
		var s: Saklanma = l[0]; var disa := s.cikis.global_position - s.global_position; disa.y = 0; disa = disa.normalized()
		git(s.cikis.global_position); await bekle(0.3); await s.etkiles(o); await bekle(0.6); await foto(tur + "_0")
		y.ortaya_cik(s.cikis.global_position, atan2(disa.x, disa.z)); Oyun.kural_biliniyor = true; y.soru_hakki = true; y._soru_sira = 0; y.dolap = s; s.zorla_ac(); s.bosalt(); y._yakala()
		await bekle(0.15); await foto(tur + "_1"); await bekle(0.4); await foto(tur + "_2"); await bekle(1.3); await foto(tur + "_3")
		a._secildi.emit(1); await bekle(1.2); await foto(tur + "_4"); ok(tur + " sonrasi serbest", o.durum == Oyuncu.Durum.SERBEST, str(o.global_position))

func p_ek1() -> void:
	## ayak izi, resim, ayna ortusu, testere, ampul, kiler kirisi, tunel koseleri, direk dibi, ahir cephesi
	await yalin(1); d.elektrik(false); o.fener_var = true; o.fener_acik = true
	for e in [["iz_dis", Vector3(0.1, 0, 15.0), Vector3(0.0, -0.3, 12.6)], ["iz_ic", Vector3(0.2, 0.05, 3.6), Vector3(0.3, 0.0, 2.0)], ["resim", Vector3(3.95, 0.05, 3.1), Vector3(3.95, 0.0, 2.0)], ["testere", Vector3(-3.4, -2.75, 0.4), Vector3(-4.45, -1.5, -1.0)], ["kiris", Vector3(-6.6, -2.75, -0.2), Vector3(-7.7, -0.9, -1.0)], ["tunel", Vector3(-16.2, -2.75, -1.0), Vector3(-17.0, -0.9, -3.4)], ["tunel2", Vector3(-17.0, -2.75, -1.4), Vector3(-15.0, -0.9, -0.9)], ["ahir_dis", Vector3(-24.0, 0.0, -6.0), Vector3(-32.0, 1.8, -8.0)]]:
		var q: Vector3 = e[1]; if q.y == 0.0: q.y = d.yukseklik(q.x, q.z) + 0.05
		git(q); await bekle(0.3); bak(e[2]); await bekle(0.9); await foto(e[0])
	var f: Vector3 = d.yer.fenerler[2].global_position; git(Vector3(f.x + 1.6, d.yukseklik(f.x + 1.6, f.z + 1.4) + 0.05, f.z + 1.4)); await bekle(0.3); bak(f - Vector3.UP * 1.6); await bekle(0.8); await foto("direk")
	d.elektrik(true); git(Vector3(4.2, 0.05, 0.9)); await bekle(0.3); bak(Vector3(4.2, 2.05, 2.5)); await bekle(0.8); await foto("ampul")

func p_kucak() -> void:
	await yalin(9); git(Vector3(0.1, -0.2, 12.0), PI); o.tasiyor = true; await bekle(0.5); d.yer.kucak(o, true); var i := 0
	for v in [[-0.34, -1.42, -0.42, 1.57], [-0.34, -1.42, -0.42, -1.57], [-0.30, -1.40, -0.40, 3.14], [-0.38, -1.36, -0.50, 2.4], [-0.38, -1.36, -0.50, -2.4], [-0.34, -1.46, -0.44, 0.0]]:
		d.yer._kucak.position = Vector3(v[0], v[1], v[2]); d.yer._kucak.rotation.y = v[3]; await bekle(0.4); await foto("kucak%d" % i); i += 1

func p_aynacek() -> void:
	## arabanin ic aynasina konacak goruntuler: aynanin yerinden arkaya bakis
	for e in [["gece", 0], ["gunduz", 9], ["elif", 9]]:
		await yalin(e[1]); y.gizle(); d.firtina = 0.1; if e[1] == 9: d.safak = 1.0
		var s: Hikaye = ana.hikaye if "hikaye" in ana else null
		git(d.yer.araba_cikis.global_position); await bekle(0.6)
		var kam := Camera3D.new(); d.yer.araba.add_child(kam); kam.position = Vector3(0.02, 1.24, 0.10); kam.rotation = Vector3(-0.10, 0.0, 0); kam.fov = 24.0; kam.current = true
		if e[0] == "elif": var on := Kisi.kur(d.yer, "elif", d.yer.araba_arka.global_position, d.yer.araba_arka.global_rotation.y, true); on.set_physics_process(false); on.oynat("otur-loop", 0.0)
		a.visible = false; await bekle(1.5); await foto("ayna_" + e[0]); a.visible = true; o.kamera.current = true; kam.queue_free()


func p_ek2() -> void:
	await yalin(1); d.elektrik(false); o.fener_var = true; o.fener_acik = true
	for e in [["testere", Vector3(-4.1, -2.75, 0.5), Vector3(-4.5, -1.5, -1.0)], ["ayna_ortu", Vector3(1.4, 0.05, 3.6), Vector3(0, 0, 0)]]:
		var h: Vector3 = e[2]
		if e[0] == "ayna_ortu":
			var l := d.yer.get_children().filter(func(n): return n is Node3D and n.scene_file_path.contains("ayna")); print("[olc] ayna ", l.map(func(n): return n.global_position)); if l.is_empty(): continue
			var n: Node3D = l[0]; h = n.global_position + Vector3.UP * 0.4; e[1] = n.global_position + n.global_basis.z * 1.5; e[1].y = 0.05 if h.y < 2.9 else 2.95
		git(e[1]); await bekle(0.3); bak(h); await bekle(0.9); await foto(e[0])
	await yalin(9); git(Vector3(0.1, -0.2, 12.0), PI); o.tasiyor = true; await bekle(0.5); d.yer.kucak(o, true); o.fener_acik = true; await bekle(0.5); await foto("kucak")
	await yalin(0); o.durum = Oyuncu.Durum.SAHNE; o._sekil.disabled = true; var g: Transform3D = d.yer.araba_goz.global_transform; o.global_position = g.origin - Vector3.UP * Oyuncu.GOZ; o._simdiki = o.global_position; o._onceki = o._simdiki; o.bakis = Vector2(g.basis.get_euler().y, -0.03); await bekle(1.0); await foto("araba_gece"); bak(d.yer.araba.to_global(Vector3(-0.3, 0.75, -0.2))); await bekle(0.4); await foto("araba_koltuk")

func p_ek3() -> void:
	## arabanin karda durusu, holdeki cocuk ve yaratik (k9 ile ayni isik), ayna ortusu
	await yalin(9); d.safak = 0.5; d.firtina = 0.2; y.gizle(); o.fener_acik = false; var ar: Node3D = d.yer.araba
	for e in [["araba_on", Vector3(1.0, 0, 4.6)], ["araba_yan", Vector3(3.6, 0, 0.6)]]:
		var q := ar.to_global(e[1]); q.y = d.yukseklik(q.x, q.z) + 0.05; git(q); await bekle(0.3); bak(ar.global_position + Vector3.UP * 0.4); await bekle(0.8); await foto(e[0])
	await yalin(9); d.elektrik(false); d.yer.lamba_yak(true); o.fener_acik = false; git(Vector3(0.1, 0.02, 4.0), 0.0); d.kapi.on.ac(Vector3(0, 0, 8), Kapi.Hiz.NORMAL)
	var hol := OmniLight3D.new(); d.yer.add_child(hol); hol.global_position = Vector3(0.05, 2.0, 0.15); hol.omni_range = 4.6; hol.light_energy = 2.4; hol.light_color = Color(1.0, 0.66, 0.34); hol.light_specular = 0.3
	var e2 := Kisi.kur(d.yer, "elif", Vector3(0.62, 0, -2.3), 0.0, false); e2.oynat("bekle-loop", 0.0); bak(e2.bas()); await bekle(0.8); await foto("hol_elif"); e2.queue_free()
	y.ortaya_cik(Vector3(0.42, 0, -1.4), PI); y.set_physics_process(false); y.rotation.y = PI; y.oynat("ciglik", 0.0); hol.light_energy = 3.0; await bekle(0.6); await foto("hol_yaratik"); hol.queue_free(); y.set_physics_process(true); y.gizle()
	await yalin(1); o.fener_acik = true; git(Vector3(5.3, 0.05, 1.1)); await bekle(0.3); bak(Vector3(6.77, 1.8, 1.1)); await bekle(0.8); await foto("ayna_ortu")

func p_ek4() -> void:
	await yalin(5); d.firtina = 0.3; y.gizle(); o.fener_var = true; o.fener_acik = false; var ar: Node3D = d.yer.araba
	for i in [1, 3]: var f: Vector3 = d.yer.fenerler[i].global_position; git(Vector3(f.x + 1.9, d.yukseklik(f.x + 1.9, f.z + 1.6) + 0.05, f.z + 1.6)); await bekle(0.3); bak(f - Vector3.UP * 1.2); await bekle(0.8); await foto("direk%d" % i)
	d.safak = 0.6; for e in [["araba_on", Vector3(1.0, 0, 4.6)], ["araba_yan", Vector3(3.6, 0, 0.6)]]:
		var q := ar.to_global(e[1]); q.y = d.yukseklik(q.x, q.z) + 0.05; git(q); await bekle(0.3); bak(ar.global_position + Vector3.UP * 0.4); await bekle(0.8); await foto(e[0])

func p_son() -> void:
	## eller (telsiz, uzanma, bos sol el), kiler merdiveni, kapi golgesi, araba cevresindeki kar
	await yalin(1); d.elektrik(false); y.gizle(); o.fener_var = true; o.fener_acik = true
	git(Vector3(-4.6, -2.75, 0.4)); await bekle(0.3); bak(Vector3(-4.6, -1.4, -3.0)); o.eller.telsiz(4.0); await bekle(1.6); await foto("merdiven_telsiz"); bak(Vector3(-5.6, -1.2, -4.0)); await bekle(3.2); await foto("merdiven")
	git(Vector3(-7.2, -2.75, -1.6)); await bekle(0.3); bak(Vector3(-5.2, -1.6, -4.2)); await bekle(0.8); await foto("merdiven_yan")
	for i in 3: o._uzan(); await bekle(0.16 + 0.14 * i); await foto("uzan%d" % i); await bekle(1.2)
	d.elektrik(true)
	for ad: String in d.kapi:
		var kp: Kapi = d.kapi[ad]; if not ad in ["hasan", "nine", "mutfak", "soba"]: continue
		kp.ac(kp.global_position + kp.global_basis.z, Kapi.Hiz.NORMAL)
	print("[olc] kapilar ", d.kapi.keys())
	await bekle(1.5); o.fener_acik = false
	for ad: String in d.kapi:
		var kp: Kapi = d.kapi[ad]; if not ad in ["hasan", "nine", "mutfak", "soba"]: continue
		for t: float in [1.7, -1.7]: var q: Vector3 = kp.global_position + kp.global_basis.z * t; git(q + Vector3.UP * 0.05); await bekle(0.3); bak(kp.global_position + kp.global_basis.x * 1.2 + Vector3.UP * 1.2); await bekle(0.6); await foto("golge_%s_%d" % [ad, int(t > 0)])
	await yalin(9); d.safak = 0.6; d.firtina = 0.2; y.gizle(); o.fener_acik = false; var ar: Node3D = d.yer.araba
	for e in [["araba_on", Vector3(1.6, 0, 4.2)], ["araba_yan", Vector3(3.2, 0, 0.4)], ["araba_kapi", Vector3(1.7, 0, 1.2)]]:
		var q: Vector3 = ar.to_global(e[1]); q.y = d.yukseklik(q.x, q.z) + 0.05; git(q); await bekle(0.3); bak(ar.global_position + Vector3.UP * 0.25); await bekle(0.8); await foto(e[0])

func p_kapigolge() -> void:
	## 7. bolum basi: Elif ninenin kapisinda, kanadin duvara dusen golgesi; 12. kare: Hasan'in odasi
	await yalin(7); d.elektrik(true); y.gizle(); o.fener_var = true; o.fener_acik = false
	for e in [["nine", 0.0], ["hasan", 3.0]]:
		(d.kapi[e[0]] as Kapi).ayarla(95); git(Vector3(-4.3, e[1] + 0.05, 3.9)); await bekle(0.3); bak(Vector3(-1.6, e[1] + 1.2, 3.2)); await bekle(1.0); await foto("kapigolge_" + e[0])
