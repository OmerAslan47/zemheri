extends Node
## Baslangic: yukleme, ana menu, bolum baslatma, olum ve son. "-- --test=ad" ile otomatik testler.

var dunya: Dunya
var oyuncu: Oyuncu
var arayuz: Arayuz
var arg := {}
var _menu_kam: Camera3D
var _mesgul := false
var _mt := 0.0

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var p := a.trim_prefix("--").split("=", true, 1); arg[p[0]] = p[1] if p.size() > 1 else "1"
	randomize(); get_tree().auto_accept_quit = true
	# fizik yumusatmasi (144 Hz ekranda takilma olmasin) yalnizca kendini ON yapanlarda: yaratik, kisi, kapi, firlayan cisimler
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	arayuz = Arayuz.new(); add_child(arayuz); arayuz.yukleme(0.02)
	await get_tree().process_frame; await get_tree().process_frame
	oyuncu = Oyuncu.new(); add_child(oyuncu); oyuncu.kontrol = false; oyuncu.global_position = Vector3(0, 0.1, 9)
	dunya = Dunya.new(); add_child(dunya)
	await dunya.kur(func(oran: float): arayuz.yukleme(oran); await get_tree().process_frame)
	var y := Yaratik.new(); add_child(y); _yeni_hikaye()
	for i in 4: await get_tree().physics_frame
	oyuncu.oldu.connect(_oldu); arayuz.menu_secimi.connect(_secim)
	_menu_kam = Camera3D.new(); _menu_kam.fov = 48; add_child(_menu_kam)
	if arg.has("test"):
		arayuz.yukleme(1.0); var t: Node = load("res://test/%s.gd" % arg.test).new(); add_child(t); return
	await _isit(); arayuz.yukleme(1.0); _menu()

func _isit() -> void:
	## golgelendiricileri ilk karede derletir: oyun icinde takilma olmaz
	for p in [[Vector3(0.6, 1.6, 4.0), 0.0], [Vector3(4.2, 1.6, 4.2), 0.0], [Vector3(-2, 1.6, 0.8), 2.3], [Vector3(-6.5, -1.3, 1.0), -0.9], [Vector3(-14, -1.3, -1), 1.57], [Vector3(-33, 1.6, -7), 1.5], [Vector3(0.4, 1.4, 40), 0.1], [Vector3(-1.8, 1.4, 46), 3.6]]:
		_menu_kam.current = true; _menu_kam.global_position = p[0]; _menu_kam.rotation = Vector3(0, p[1], 0); Oyun.yaratik.ortaya_cik(p[0] - _menu_kam.global_basis.z * 2.5 - Vector3.UP * 1.6, 0.0)
		for i in 3: await get_tree().process_frame
	Oyun.yaratik.gizle()

func _yeni_hikaye() -> Hikaye:
	if is_instance_valid(Oyun.hikaye): remove_child(Oyun.hikaye); Oyun.hikaye.free()
	var h := Hikaye.new(); add_child(h); Oyun.hikaye = h; h.bitti.connect(_bitti); return h

func _menu() -> void:
	get_tree().paused = false; arayuz.temizle(); Ses.hepsini_kes(0.8); _yeni_hikaye()
	var h := Oyun.hikaye; h.o = oyuncu; h.d = dunya; h.y = Oyun.yaratik; h.a = arayuz; h.yer = dunya.yer; h.dunyayi_kur(0); h.ortam_serbest = false
	oyuncu.kontrol = false; oyuncu.durum = Oyuncu.Durum.SAHNE; oyuncu.fener_acik = false; oyuncu.isinla(Vector3(-2.6, 0.0, 19.5), 0.0); dunya.firtina = 0.75; dunya.yer.sundurma_isigi(true)
	_menu_kam.current = true; _mt = 0.0; Ses.ortam({"ruzgar_dis_loop": -9.0}, 2.0); Ses.muzik({"ana_tema_loop": -9.0}, 3.0); arayuz.karart(0.0, 2.5); arayuz.ana_menu()

func _process(dt: float) -> void:
	if _menu_kam and _menu_kam.current:
		_mt += dt; _menu_kam.global_position = Vector3(-4.6 + sin(_mt * 0.05) * 0.5, 1.35 + sin(_mt * 0.31) * 0.03, 20.5 - minf(_mt * 0.02, 1.5)); _menu_kam.look_at(Vector3(-3.2, 2.7 + sin(_mt * 0.23) * 0.02, 0.0))

func _secim(ad: String) -> void:
	if _mesgul: return
	match ad:
		"yeni": Oyun.sifirla(); Oyun.kaydet(0); await baslat(0)      # eski kayit hemen silinir: "Devam et" onceki oyuna donmez
		"devam", "tekrar": Oyun.kayittan_yukle(); await baslat(Oyun.bolum)
		"ana": _mesgul = true; await arayuz.karart(1.0, 0.6); _mesgul = false; _menu()

func baslat(n: int) -> void:
	_mesgul = true; get_tree().paused = false; await arayuz.karart(1.0, 0.7); arayuz.temizle(); Ses.sus()
	var h := _yeni_hikaye(); oyuncu.kamera.current = true; arayuz.oyunda = true
	if not arg.has("test"): Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_mesgul = false; h.baslat(n)

func _oldu() -> void:
	if _mesgul or arg.has("test"): return
	_mesgul = true; Ses.hepsini_kes(1.2); await arayuz.olum_ekrani(); await get_tree().create_timer(0.7).timeout; Oyun.kayittan_yukle(); _mesgul = false; await baslat(Oyun.bolum)

func _bitti(_son: String) -> void:
	if arg.has("test"): return
	Ses.hepsini_kes(3.0); Ses.muzik({"ana_tema_loop": -8.0}, 3.0); await arayuz.jenerik(); DirAccess.remove_absolute(ProjectSettings.globalize_path(Oyun.KAYIT)); _menu()
