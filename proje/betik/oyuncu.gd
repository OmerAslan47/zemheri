class_name Oyuncu
extends CharacterBody3D
## Birinci sahis kontrol: agirlikli hareket, comelme, engel asma, saklanma, dinleme, firlatma, fener.

signal oldu
signal saklandi(yer: Node3D)
signal saklanmadan_cikti

enum Durum { SERBEST, SAKLI, ASIYOR, SAHNE, OLU }

const YURU := 2.15
const KOS := 4.7
const COMEL := 1.15
const YORGUN := 3.3
const BOY := 1.76
const BOY_COMEL := 1.02
const GOZ := 1.64
const GOZ_COMEL := 0.90
const YARICAP := 0.27
const MASKE := 1 | 16 | 64

var durum := Durum.SERBEST
var kontrol := true              # false: yurume/etkilesim kapali (bakis acik kalabilir)
var bakis_serbest := true
var bakis := Vector2.ZERO        # x: yatay (yaw), y: dikey (pitch)
var comelmis := false
var kosuyor := false
var fener_acik := false
var fener_var := false
var tasiyor := false             # Elif kucakta
var nefes := 1.0                 # kosma dayanikliligi
var nefes_tutuyor := false
var _tukendi := false            # cigerler bosaldi: Bosluk birakilmadan yeniden tutulmaz
var _sahne_tw: Tween             # saklanma giris/cikis hareketi
var cigerler := 1.0              # saklanirken nefes tutma
var korku := 0.0                 # 0..1 yaratik yakinligi
var hiz_carpani := 1.0
var ruzgar := Vector3.ZERO       # firtina itmesi
var saklanma_yeri: Node3D
var hedef: Node                  # bakilan etkilesim
var isik_seviyesi := 0.0

var kafa: Node3D
var salinim: Node3D
var kamera: Camera3D
var fener: SpotLight3D
var fener_hale: OmniLight3D
var eller: Node3D
var _sekil: CollisionShape3D
var _kapsul: CapsuleShape3D
var _onceki := Vector3.ZERO
var _simdiki := Vector3.ZERO
var _goz := GOZ
var _basamak_kay := 0.0
var _adim_faz := 0.0
var _son_adim := 0
var _inis := 0.0
var _inis_hiz := 0.0
var _egim := Vector2.ZERO
var _havada := 0.0
var _dusme_hizi := 0.0
var _yorgun := false
var _asma := {}
var _basili := 0.0
var _basili_bitti := false
var _isik_zaman := 0.0
var _fener_yon := Quaternion.IDENTITY
var _titre := 0.0
var _bakis_hedef := Vector3.INF
var _bakis_guc := 0.0
var _kapi_bekle := 0.0
var _nefes_ses: AudioStreamPlayer
var _kalp_ses: AudioStreamPlayer
var _nisan := 0.0
var _yay: MeshInstance3D
var _iz_sira := 0
var _izler: Array[Decal] = []
var _sak_orta := 0.0
var _sak_sinir := Vector2(0.9, 0.5)
var _fener_titreme := 0.0
var _comel_kilit := false

func _ready() -> void:
	Oyun.oyuncu = self
	collision_layer = 2; collision_mask = MASKE
	floor_snap_length = 0.35; floor_max_angle = deg_to_rad(50); floor_constant_speed = true; floor_block_on_wall = true
	safe_margin = 0.005; max_slides = 6
	_kapsul = CapsuleShape3D.new(); _kapsul.radius = YARICAP; _kapsul.height = BOY
	_sekil = CollisionShape3D.new(); _sekil.shape = _kapsul; _sekil.position.y = BOY / 2; add_child(_sekil)
	kafa = Node3D.new(); kafa.top_level = true; add_child(kafa)
	salinim = Node3D.new(); kafa.add_child(salinim)
	kamera = Camera3D.new(); kamera.near = 0.04; kamera.far = 160.0; kamera.fov = Ayar.deger.fov; salinim.add_child(kamera)
	kamera.current = true
	var din := AudioListener3D.new(); kamera.add_child(din); din.make_current()
	_fener_kur()
	eller = Eller.kur(self)
	_nefes_ses = AudioStreamPlayer.new(); _nefes_ses.bus = "Efekt"; add_child(_nefes_ses)
	_kalp_ses = AudioStreamPlayer.new(); _kalp_ses.bus = "Efekt"; add_child(_kalp_ses)
	_yay = MeshInstance3D.new(); _yay.mesh = ImmediateMesh.new(); _yay.top_level = true; _yay.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var ym := StandardMaterial3D.new(); ym.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; ym.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; ym.vertex_color_use_as_albedo = true
	_yay.material_override = ym; add_child(_yay)
	_simdiki = global_position; _onceki = _simdiki
	Ayar.degisti.connect(func(): kamera.fov = Ayar.deger.fov)

func _fener_kur() -> void:
	fener = SpotLight3D.new(); fener.top_level = true; fener.spot_range = 24.0; fener.spot_angle = 33.0; fener.spot_angle_attenuation = 0.75; fener.spot_attenuation = 0.75
	fener.light_energy = 17.0; fener.light_color = Color(1.0, 0.90, 0.74); fener.shadow_enabled = true; fener.shadow_bias = 0.03; fener.shadow_normal_bias = 1.0
	fener.light_size = 0.02; fener.light_volumetric_fog_energy = 0.14; fener.light_specular = 0.7; fener.light_projector = _fener_deseni(); fener.visible = false
	add_child(fener)
	fener_hale = OmniLight3D.new(); fener_hale.top_level = true; fener_hale.omni_range = 5.5; fener_hale.omni_attenuation = 1.3; fener_hale.light_color = Color(1.0, 0.84, 0.66)
	fener_hale.light_specular = 0.0; fener_hale.light_volumetric_fog_energy = 0.0; fener_hale.shadow_enabled = false; fener_hale.visible = false
	add_child(fener_hale)
	fener.light_cull_mask = 0xFFFFF & ~Eller.KATMAN; fener_hale.light_cull_mask = 0xFFFFF & ~Eller.KATMAN

static func _fener_deseni() -> ImageTexture:
	## eski fener camindaki halkalar: parlak merkez, lekeli kenar
	var n := 256; var im := Image.create(n, n, true, Image.FORMAT_RGB8); var g := FastNoiseLite.new(); g.seed = 7; g.frequency = 0.03
	for y in n:
		for x in n:
			var p := Vector2(x - n / 2.0 + 0.5, y - n / 2.0 + 0.5) / (n / 2.0); var r := p.length()
			var v := 0.30 + 0.75 * exp(-pow(r / 0.30, 2.0)) + 0.05 * exp(-pow((r - 0.62) / 0.05, 2.0)) + 0.03 * exp(-pow((r - 0.42) / 0.03, 2.0))
			v *= 1.0 + 0.14 * g.get_noise_2d(x, y); v *= smoothstep(1.0, 0.80, r)
			im.set_pixel(x, y, Color(v, v * lerpf(1.0, 0.93, r), v * lerpf(1.0, 0.82, r)))
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)

# ------------------------------------------------------------------ girdi
func _unhandled_input(o: InputEvent) -> void:
	if o is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		bak(-o.relative * lerpf(0.0006, 0.0042, Ayar.deger.fare))

func _tuslar() -> void:
	if not kontrol or durum == Durum.OLU or tasiyor: return
	if Input.is_action_just_pressed("fener") and fener_var and durum != Durum.SAHNE and durum != Durum.SAKLI: fener_degis()
	if Input.is_action_just_pressed("comel") and durum == Durum.SERBEST: _comel_kilit = not _comel_kilit

func bak(d: Vector2) -> void:
	if not bakis_serbest: return
	var k := 1.0 - 0.85 * _bakis_guc
	if Ayar.deger.ters_y: d.y = -d.y
	bakis.x += d.x * k
	bakis.y = clampf(bakis.y + d.y * k, -1.45, 1.45)
	if durum == Durum.SAKLI:
		bakis.x = _sak_orta + clampf(wrapf(bakis.x - _sak_orta, -PI, PI), -_sak_sinir.x, _sak_sinir.x); bakis.y = clampf(bakis.y, -_sak_sinir.y, _sak_sinir.y)
	_egim.x = clampf(_egim.x + d.x * 0.9, -0.10, 0.10); _egim.y = clampf(_egim.y + d.y * 0.9, -0.08, 0.08)

func goz_konumu() -> Vector3: return global_position + Vector3.UP * _goz
func ileri() -> Vector3: return Vector3(-sin(bakis.x), 0, -cos(bakis.x))
func bakis_yonu() -> Vector3: return -kafa.global_transform.basis.z
func sakli_mi() -> bool: return durum == Durum.SAKLI
func serbest_mi() -> bool: return durum == Durum.SERBEST and kontrol

func isinla(p: Vector3, yaw := INF) -> void:
	global_position = p; _onceki = p; _simdiki = p; velocity = Vector3.ZERO; _basamak_kay = 0.0
	if yaw != INF: bakis = Vector2(yaw, 0)
	reset_physics_interpolation()

func bakis_hedefle(p: Vector3, guc := 1.0) -> void:
	## sahnelerde bakisi yumusakca bir noktaya ceker. INF: birak
	_bakis_hedef = p; _bakis_guc = guc if p != Vector3.INF else 0.0

func sars(m: float) -> void: _titre = maxf(_titre, m)

func fener_degis(ac = null) -> void:
	fener_acik = (not fener_acik) if ac == null else ac
	Ses.cal("fener_ac" if fener_acik else "fener_kapat", -9.0)

func fener_titret(sure: float) -> void: _fener_titreme = maxf(_fener_titreme, sure)

# ------------------------------------------------------------------ fizik
func _physics_process(dt: float) -> void:
	_onceki = _simdiki
	_tuslar()
	match durum:
		Durum.SERBEST: _yurut(dt)
		Durum.ASIYOR: _as(dt)
		_: velocity = Vector3.ZERO
	if durum != Durum.SERBEST: _elini_bosalt()
	_simdiki = global_position
	_etkilesim(dt)
	_isik_olc(dt)

func girdi_yonu() -> Vector2:
	if not kontrol or durum != Durum.SERBEST: return Vector2.ZERO
	return Input.get_vector("sol", "sag", "ileri", "geri")

func _yurut(dt: float) -> void:
	var g := girdi_yonu()
	var y := Basis(Vector3.UP, bakis.x)
	var yon := y * Vector3(g.x, 0, g.y)
	# comelme: Ctrl/C ac-kapat, kosunca kalkar, tavan varsa kalkamaz
	var ister_kos := Input.is_action_pressed("kos") and kontrol and g.y < -0.3 and absf(g.x) < 0.85 and _nisan < 0.1
	if ister_kos and _comel_kilit and _kalkabilir(): _comel_kilit = false
	if _comel_kilit: comelmis = true
	elif comelmis and _kalkabilir(): comelmis = false
	kosuyor = ister_kos and not comelmis and g.length() > 0.4
	# dayaniklilik
	var hareketli := Vector2(velocity.x, velocity.z).length() > 0.5
	if kosuyor and hareketli: nefes = maxf(0.0, nefes - dt / (9.0 if not tasiyor else 30.0))
	else: nefes = minf(1.0, nefes + dt / (6.0 if hareketli else 4.0))
	if nefes <= 0.0: _yorgun = true
	elif nefes > 0.35: _yorgun = false
	var tavan := COMEL if comelmis else ((YORGUN if _yorgun else KOS) if kosuyor else YURU)
	if tasiyor: tavan *= 0.88
	if Input.is_action_pressed("dinle") and kontrol and not kosuyor: tavan *= 0.45
	tavan *= hiz_carpani * lerpf(1.0, 0.55, _nisan)
	if g.y > 0.1: tavan *= 0.78            # geri yuruyus yavas
	elif absf(g.x) > 0.5 and g.y > -0.3: tavan *= 0.88
	var istenen := yon * tavan * minf(1.0, g.length())
	var yatay := Vector3(velocity.x, 0, velocity.z)
	# agirlik: hizlanma ve durma farkli; ters yone donus once frenler
	var ivme := 0.0
	if istenen.length() > 0.05:
		ivme = 11.0 if kosuyor else 13.0
		if yatay.dot(istenen) < 0.0: ivme = 20.0
	else: ivme = 15.0 if yatay.length() > 3.0 else 12.0
	if not is_on_floor(): ivme *= 0.25
	yatay = yatay.move_toward(istenen, ivme * dt)
	velocity.x = yatay.x; velocity.z = yatay.z
	if is_on_floor():
		velocity.y = -0.5
		if _havada > 0.18: _yere_in(_dusme_hizi)
		_havada = 0.0
	else:
		velocity.y -= 14.0 * dt; _havada += dt; _dusme_hizi = -velocity.y
	if ruzgar != Vector3.ZERO and kontrol: velocity += ruzgar * dt * (3.0 if g != Vector2.ZERO else 0.6)
	_boy_ayarla(dt)
	if is_on_floor(): _basamak_cik(dt)
	var once := global_position
	move_and_slide()
	_kapi_omuz(dt, g)
	_adim(Vector2(global_position.x - once.x, global_position.z - once.z).length(), dt)
	if kontrol and Input.is_action_just_pressed("zipla") and not tasiyor: engel_as()
	_dinle_ve_firlat(dt)

func _kalkabilir() -> bool:
	var s := CapsuleShape3D.new(); s.radius = YARICAP - 0.02; s.height = BOY - 0.06
	var q := PhysicsShapeQueryParameters3D.new(); q.shape = s; q.collision_mask = 1; q.transform = Transform3D(Basis(), global_position + Vector3.UP * (BOY / 2 + 0.05))
	return get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()

func _boy_ayarla(dt: float) -> void:
	var h := BOY_COMEL if comelmis else BOY
	if not is_equal_approx(_kapsul.height, h):
		_kapsul.height = move_toward(_kapsul.height, h, dt * 4.0); _sekil.position.y = _kapsul.height / 2

func _basamak_cik(dt: float) -> void:
	var h := Vector3(velocity.x, 0, velocity.z) * dt
	if h.length() < 0.001: return      # takiliyken hiz her karede sifirlanir: ilk kare hizi (13 m/s2 / 60) 0.0036 m eder
	var d := h.normalized(); var t := global_transform; var k := KinematicCollision3D.new()
	if not test_move(t, h + d * 0.03, k) or k.get_normal().y > 0.86: return
	var yuk := 0.36
	if test_move(t, Vector3.UP * yuk, k): yuk = k.get_travel().y
	var u := t.translated(Vector3.UP * yuk)
	var i := d * maxf(h.length(), 0.09)
	if test_move(u, i): return
	u = u.translated(i)
	if test_move(u, Vector3.DOWN * yuk, k) and k.get_normal().y > 0.55:
		var c := yuk + k.get_travel().y
		if c > 0.02: global_position.y += c + 0.002; _basamak_kay -= c

func _yere_in(hiz: float) -> void:
	_inis_hiz -= clampf(hiz * 0.28, 0.2, 1.8)
	Ses.cal3("dusme", global_position, -8.0 + minf(hiz, 6.0)); Oyun.ses_cikar(global_position, 6.0 + hiz, "dusme")

func _kapi_omuz(dt: float, g: Vector2) -> void:
	## kosarken kilitsiz kapiya omuz atip gec
	_kapi_bekle = maxf(0.0, _kapi_bekle - dt)
	if not kosuyor or g == Vector2.ZERO or _kapi_bekle > 0.0: return
	for i in get_slide_collision_count():
		var c := get_slide_collision(i).get_collider()
		if c is Kapi and not c.acik_mi() and not c.kilitli():
			_kapi_bekle = 0.6; c.ac(global_position, Kapi.Hiz.CARP); sars(0.25)

# ------------------------------------------------------------------ adimlar
func zemin_tipi() -> String:
	if Oyun.dunya and Oyun.dunya.halida_mi(global_position): return "hali"
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 0.4, global_position + Vector3.DOWN * 0.5, 1)
	var r := get_world_3d().direct_space_state.intersect_ray(q)
	if r.is_empty(): return "ahsap"
	return r.collider.get_meta("tip", "ahsap")

func _adim(yol: float, _dt: float) -> void:
	var h := Vector2(velocity.x, velocity.z).length()
	if not is_on_floor() or h < 0.25: return
	var uz := 0.62 if comelmis else lerpf(0.74, 1.18, clampf((h - 1.5) / 3.2, 0, 1))
	_adim_faz += yol / uz
	if int(_adim_faz) != _son_adim:
		_son_adim = int(_adim_faz)
		var tip := zemin_tipi()
		var db := -20.0 if comelmis else (-5.0 if kosuyor else -11.5)
		var yar := 1.4 if comelmis else (11.0 if kosuyor else 4.2)
		yar *= {"kar": 0.75, "hali": 0.45, "tas": 0.9, "toprak": 0.7}.get(tip, 1.0)
		Ses.cal("adim_" + tip, db, randf_range(0.93, 1.07) * (0.94 if kosuyor else 1.0))
		if randf() < 0.35 and not comelmis: Ses.cal("kumas", -26.0 if not kosuyor else -19.0, randf_range(0.9, 1.1))
		if tip == "ahsap" and get_floor_normal().y < 0.95 and randf() < 0.28: Ses.cal("merdiven_gicirti", -17.0 if not comelmis else -25.0); yar += 1.5
		if tip == "kar": _iz_birak()
		Oyun.ses_cikar(global_position, yar, "adim")

func _iz_birak() -> void:
	if not ResourceLoader.exists("res://dokular/kar_iz/renk.png"): return
	var d: Decal
	if _izler.size() < 70:
		d = Decal.new(); d.size = Vector3(0.17, 0.5, 0.36); d.texture_albedo = load("res://dokular/kar_iz/renk.png")
		if ResourceLoader.exists("res://dokular/kar_iz/normal.png"): d.texture_normal = load("res://dokular/kar_iz/normal.png")
		d.top_level = true; d.cull_mask = 0xFFFFF & ~Eller.KATMAN; d.distance_fade_enabled = true; d.distance_fade_begin = 12.0; d.distance_fade_length = 6.0; d.normal_fade = 0.4
		Oyun.dunya.add_child(d); _izler.append(d)
	else: d = _izler[_iz_sira % 70]
	_iz_sira += 1
	var yan := 0.11 if _son_adim % 2 == 0 else -0.11
	d.global_position = global_position + Basis(Vector3.UP, bakis.x) * Vector3(yan, 0, 0); d.rotation = Vector3(0, bakis.x + yan * 0.8, 0)

# ------------------------------------------------------------------ engel asma
func engel_bul() -> Dictionary:
	var u := get_world_3d().direct_space_state; var f := ileri(); var a := global_position
	var r := {}
	for y in [0.35, 0.6, 0.85]:
		r = u.intersect_ray(PhysicsRayQueryParameters3D.create(a + Vector3.UP * y, a + Vector3.UP * y + f * 1.05, 1 | 64))
		if not r.is_empty(): break
	if r.is_empty() or r.normal.dot(f) > -0.55: return {}
	var ust: Vector3 = r.position + f * 0.14
	var t := u.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(ust.x, a.y + 1.75, ust.z), Vector3(ust.x, a.y + 0.2, ust.z), 1 | 64))
	if t.is_empty() or t.normal.y < 0.8: return {}
	var yuk: float = t.position.y - a.y
	if yuk < 0.42 or yuk > 1.28: return {}
	var k := CapsuleShape3D.new(); k.radius = YARICAP; k.height = BOY_COMEL + 0.02
	var q := PhysicsShapeQueryParameters3D.new(); q.shape = k; q.collision_mask = MASKE
	var i := 0.45
	while i <= 1.75:      # karsi tarafta inilecek bos yer ara
		var p: Vector3 = r.position + f * i
		var z := u.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, a.y + yuk + 0.5, p.z), Vector3(p.x, a.y - 1.3, p.z), 1 | 64))
		if not z.is_empty() and z.position.y < a.y + yuk - 0.3 and z.normal.y > 0.7:
			q.transform = Transform3D(Basis(), z.position + Vector3.UP * (k.height / 2 + 0.03))
			# arada duvar ya da kapali kapi varsa inilmez: asma hareketi carpismasizdir
			var yol := PhysicsRayQueryParameters3D.create(a + Vector3.UP * 1.5, Vector3(z.position.x, a.y + 1.5, z.position.z), 1 | 16)
			if u.intersect_shape(q, 1).is_empty() and u.intersect_ray(yol).is_empty(): return {"tepe": a.y + yuk, "son": z.position + Vector3.UP * 0.02, "bas": a}
		i += 0.13
	return {}

func engel_as() -> bool:
	if durum != Durum.SERBEST or not is_on_floor(): return false
	var e := engel_bul()
	if e.is_empty(): return false
	e["t"] = 0.0; e["sure"] = 0.52 if kosuyor else 0.72; e["hiz"] = Vector2(velocity.x, velocity.z).length()
	_asma = e; durum = Durum.ASIYOR
	Ses.cal("engel_as", -8.0); Oyun.ses_cikar(global_position, 7.0, "engel")
	return true

func _as(dt: float) -> void:
	_asma.t = minf(1.0, _asma.t + dt / _asma.sure)
	var t: float = _asma.t; var s := t * t * (3.0 - 2.0 * t)
	var p: Vector3 = (_asma.bas as Vector3).lerp(_asma.son, s)
	var tepe: float = _asma.tepe - 0.42      # govde toplanir: ayaklar tepenin biraz altinda kivrilir
	var kavis := sin(clampf(t * 1.06, 0, 1) * PI)
	p.y = maxf(lerpf(_asma.bas.y, _asma.son.y, s), lerpf(lerpf(_asma.bas.y, _asma.son.y, s), tepe + 0.42, kavis))
	global_position = p
	_egim.y = -0.05 * kavis; _inis = lerpf(_inis, -0.22 * kavis, 0.3)
	if t >= 1.0:
		durum = Durum.SERBEST; velocity = ileri() * minf(_asma.hiz, KOS); _inis_hiz -= 0.6
		Ses.cal("adim_" + zemin_tipi(), -4.0)

# ------------------------------------------------------------------ dinleme / firlatma
func _elini_bosalt() -> void:
	## serbest degilken nisan ve yay kalkar; dinleme yalnizca saklanirken surer
	Ses.dinleme_hedef = 1.0 if (durum == Durum.SAKLI and kontrol and Input.is_action_pressed("dinle")) else 0.0
	_nisan = 0.0; (_yay.mesh as ImmediateMesh).clear_surfaces()

func _dinle_ve_firlat(dt: float) -> void:
	Ses.dinleme_hedef = 1.0 if (Input.is_action_pressed("dinle") and kontrol and not kosuyor) else 0.0
	var nis := Input.is_action_pressed("nisan") and kontrol and Oyun.sise > 0 and not tasiyor
	_nisan = move_toward(_nisan, 1.0 if nis else 0.0, dt * 5.0)
	var m: ImmediateMesh = _yay.mesh; m.clear_surfaces()
	if _nisan > 0.5 and nis:
		var v := _atis_hizi(); var p := _atis_yeri(); var u := get_world_3d().direct_space_state
		m.surface_begin(Mesh.PRIMITIVE_LINES)
		for i in 44:
			var n := p + v * 0.028; v.y -= 9.8 * 0.028
			var r := u.intersect_ray(PhysicsRayQueryParameters3D.create(p, n, MASKE))
			if i % 2 == 0:
				m.surface_set_color(Color(1, 1, 1, 0.5 * (1.0 - i / 46.0))); m.surface_add_vertex(p)
				m.surface_set_color(Color(1, 1, 1, 0.5 * (1.0 - i / 46.0))); m.surface_add_vertex(n if r.is_empty() else r.position)
			if not r.is_empty():
				for k in 12:
					var ek := Basis(Quaternion(Vector3.UP, r.normal) if absf(r.normal.y) < 0.999 else Quaternion.IDENTITY)
					for o in 2:
						var ac := TAU * (k + o) / 12.0; m.surface_set_color(Color(1, 1, 1, 0.6)); m.surface_add_vertex(r.position + r.normal * 0.02 + ek * Vector3(cos(ac), 0, sin(ac)) * 0.12)
				break
			p = n
		m.surface_end()
		if Input.is_action_just_pressed("at"): _firlat()

func _atis_yeri() -> Vector3: return kamera.global_position + kamera.global_basis * Vector3(0.18, -0.10, -0.35)
func _atis_hizi() -> Vector3: return (bakis_yonu() + Vector3.UP * 0.18).normalized() * 11.5
func _firlat() -> void:
	Oyun.sise -= 1; Oyun.envanter_degisti.emit()
	var s := Sise.new(); Oyun.dunya.add_child(s); s.global_position = _atis_yeri(); s.reset_physics_interpolation(); s.linear_velocity = _atis_hizi() + velocity * 0.4
	s.angular_velocity = Vector3(randf_range(-9, 9), randf_range(-4, 4), randf_range(-9, 9)); s.silahli = true
	Ses.cal("firlat", -8.0); _inis_hiz -= 0.25; _egim.x -= 0.04
	if eller: eller.call("oynat", "firlat", 0.08)

# ------------------------------------------------------------------ etkilesim
func _hedef_bul() -> Node:
	if not kontrol or (durum != Durum.SERBEST and durum != Durum.SAKLI): return null
	if durum == Durum.SAKLI: return saklanma_yeri
	var u := get_world_3d().direct_space_state; var a := kamera.global_position; var d := -kamera.global_basis.z
	var q := PhysicsRayQueryParameters3D.create(a, a + d * 2.15, 1 | 8 | 16 | 32, [get_rid()]); q.collide_with_areas = false
	var r := u.intersect_ray(q)
	var vurulan: Node = null
	if not r.is_empty() and r.collider.has_method("etkilesim_bilgi") and not r.collider.etkilesim_bilgi().is_empty(): vurulan = r.collider
	# saklanma kutusu icindeki/onundeki esyayi ortebilir: nisan esyaya yakinsa esya onceliklidir
	var sak := vurulan is Saklanma
	if vurulan and not sak: return vurulan
	# kucuk nesnelerde yardimci: bakis konisi icindeki en yakin hedef
	var s := SphereShape3D.new(); s.radius = 0.55; var sq := PhysicsShapeQueryParameters3D.new(); sq.shape = s; sq.collision_mask = 8 | 32
	var iyi: Node = null; var puan := 0.975 if sak else 0.955
	for m in [0.7, 1.35]:
		sq.transform = Transform3D(Basis(), a + d * m)
		for c in u.intersect_shape(sq, 12):
			var n: Node3D = c.collider
			if (sak and n is Saklanma) or not n.has_method("etkilesim_bilgi") or n.etkilesim_bilgi().is_empty(): continue
			var mrk: Vector3 = n.merkez() if n.has_method("merkez") else n.global_position
			var yon := mrk - a
			if yon.length() > 2.1: continue
			var c2 := yon.normalized().dot(d)
			if c2 > puan:
				var e := u.intersect_ray(PhysicsRayQueryParameters3D.create(a, mrk, 1 | 16, [get_rid()]))
				if e.is_empty() or e.position.distance_to(mrk) < 0.35: puan = c2; iyi = n
	return iyi if iyi else vurulan

func _etkilesim(dt: float) -> void:
	hedef = _hedef_bul()
	var b: Dictionary = hedef.etkilesim_bilgi() if hedef else {}
	var sure: float = b.get("basili", 0.0)
	if not Input.is_action_pressed("etkiles"): _basili = 0.0; _basili_bitti = false
	elif hedef and kontrol and not _basili_bitti:
		if sure <= 0.0:
			if Input.is_action_just_pressed("etkiles"): _basili_bitti = true; _uzan(); hedef.etkiles(self)
		else:
			_basili += dt
			if _basili >= sure: _basili_bitti = true; _basili = 0.0; _uzan(); hedef.etkiles(self)
	else: _basili = 0.0
	if Oyun.arayuz: Oyun.arayuz.ipucu(b, _basili / sure if sure > 0.0 else 0.0)

func _uzan() -> void:
	if eller and durum == Durum.SERBEST: eller.call("oynat", "uzan", 0.12, 1.4)

# ------------------------------------------------------------------ saklanma
func saklan(yer: Node3D, goz: Transform3D, sinir := Vector2(0.9, 0.5)) -> void:
	durum = Durum.SAHNE; saklanma_yeri = yer; velocity = Vector3.ZERO; comelmis = false; _comel_kilit = false; cigerler = 1.0
	if fener_acik: fener_degis(false)
	_sekil.disabled = true
	_sak_orta = goz.basis.get_euler().y; _sak_sinir = sinir
	var a := global_position; var b := goz.origin - Vector3.UP * GOZ; var y0 := bakis; var hy := _sak_orta
	var t := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS); _sahne_tw = t
	t.tween_method(func(k: float):
		var s := smoothstep(0.0, 1.0, k); global_position = a.lerp(b, s); bakis = Vector2(lerp_angle(y0.x, hy, s), lerpf(y0.y, 0.0, s)); _goz = lerpf(_goz, GOZ, 0.2), 0.0, 1.0, 0.75)
	await t.finished
	durum = Durum.SAKLI; Ses.bogukluk_hedef = 0.45; saklandi.emit(yer)

func cik(p: Vector3) -> void:
	durum = Durum.SAHNE; Ses.bogukluk_hedef = 0.0; nefes_tutuyor = false
	var a := global_position; var t := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS); _sahne_tw = t
	t.tween_method(func(k: float): global_position = a.lerp(p, smoothstep(0.0, 1.0, k)), 0.0, 1.0, 0.65)
	await t.finished
	_sekil.disabled = false; saklanma_yeri = null
	if durum != Durum.OLU: durum = Durum.SERBEST
	saklanmadan_cikti.emit()

func sahne_iptal() -> void:
	## bolum yeniden kurulurken yarida kalan saklanma hareketi oyuncuyu geri cekmesin
	if _sahne_tw: _sahne_tw.kill()

# ------------------------------------------------------------------ gorunurluk (gizlilik)
func _isik_olc(dt: float) -> void:
	_isik_zaman -= dt
	if _isik_zaman > 0.0: return
	_isik_zaman = 0.2
	var s := 0.12
	if fener_acik: s = 1.0
	elif Oyun.dunya:
		var p := global_position + Vector3.UP * 1.1; var u := get_world_3d().direct_space_state
		for l: Light3D in Oyun.dunya.lambalar:
			if not is_instance_valid(l) or not l.is_visible_in_tree() or l.light_energy < 0.05: continue
			var m := l.global_position.distance_to(p); var men: float = l.omni_range if l is OmniLight3D else l.spot_range
			if m > men: continue
			if u.intersect_ray(PhysicsRayQueryParameters3D.create(l.global_position, p, 1 | 16)).is_empty(): s += pow(1.0 - m / men, 1.3) * minf(l.light_energy, 2.0) * 0.55
	isik_seviyesi = clampf(s, 0.0, 1.0)

func gorunurluk() -> float:
	if durum == Durum.SAKLI: return 0.0
	var h := Vector2(velocity.x, velocity.z).length()
	return clampf(isik_seviyesi * (0.5 if comelmis else 1.0) * lerpf(0.75, 1.25, clampf(h / KOS, 0, 1)), 0.06, 1.2)

# ------------------------------------------------------------------ kamera
func _process(dt: float) -> void:
	var kol := Input.get_vector("bak_x0", "bak_x1", "bak_y0", "bak_y1")
	if kol != Vector2.ZERO: bak(-kol * kol.length() * dt * lerpf(1.2, 4.2, Ayar.deger.fare))
	var f := Engine.get_physics_interpolation_fraction(); var p := _onceki.lerp(_simdiki, f)
	var h := Vector2(velocity.x, velocity.z).length() if durum == Durum.SERBEST else 0.0
	# goz yuksekligi: comelme gecisi yayli
	if durum != Durum.SAHNE: _goz = lerpf(_goz, (GOZ_COMEL if (comelmis or durum == Durum.ASIYOR) else GOZ), 1.0 - exp(-dt * (9.0 if comelmis else 7.0)))
	_basamak_kay = lerpf(_basamak_kay, 0.0, 1.0 - exp(-dt * 13.0))
	_inis_hiz += (-_inis * 130.0 - _inis_hiz * 15.0) * dt; _inis += _inis_hiz * dt; _inis = clampf(_inis, -0.35, 0.1)
	kafa.global_position = p + Vector3.UP * (_goz + _basamak_kay + _inis)
	if _bakis_hedef != Vector3.INF:
		var d := (_bakis_hedef - kafa.global_position).normalized(); var k := 1.0 - exp(-dt * 5.5 * _bakis_guc)
		bakis.x = lerp_angle(bakis.x, atan2(-d.x, -d.z), k); bakis.y = lerp_angle(bakis.y, asin(clampf(d.y, -1, 1)), k)
	kafa.basis = Basis.from_euler(Vector3(bakis.y, bakis.x, 0))
	# adim ritmine kilitli salinim: ayak bastiginda en alt nokta
	var s: float = Ayar.deger.sallanma; var g := clampf(h / KOS, 0.0, 1.0); var faz := _adim_faz * PI
	var gen := s * smoothstep(0.1, 1.2, h) * lerpf(0.014, 0.043, g) * (0.7 if comelmis else 1.0)
	var hed := Vector3(cos(faz) * gen * 0.75, -absf(cos(faz)) * gen + gen * 0.5, 0)
	var ned := Time.get_ticks_msec() / 1000.0; var solunum := 0.0035 + (1.0 - nefes) * 0.011 + korku * 0.004
	hed.y += sin(ned * lerpf(1.5, 4.6, 1.0 - nefes)) * solunum * (0.0 if nefes_tutuyor else 1.0)
	salinim.position = salinim.position.lerp(hed, 1.0 - exp(-dt * 22.0))
	_egim = _egim.lerp(Vector2.ZERO, 1.0 - exp(-dt * 7.0))
	var yan := velocity.dot(Basis(Vector3.UP, bakis.x).x) / KOS if durum == Durum.SERBEST else 0.0
	_titre = maxf(0.0, _titre - dt * 1.6); var tt := _titre * _titre * 0.05 + korku * korku * 0.0016
	var ro := Vector3(cos(faz * 2.0) * gen * 0.10 + randf_range(-tt, tt), randf_range(-tt, tt), -yan * 0.022 - _egim.x * 0.16 + cos(faz) * gen * 0.16 + randf_range(-tt, tt))
	salinim.rotation = salinim.rotation.lerp(ro, 1.0 - exp(-dt * 16.0))
	var fv: float = Ayar.deger.fov + (6.0 * smoothstep(3.0, KOS, h) if kosuyor else 0.0) - 9.0 * _nisan - 5.0 * Ses._dinleme
	kamera.fov = lerpf(kamera.fov, fv, 1.0 - exp(-dt * 7.0))
	_fener_guncelle(dt)
	_viucut_sesleri(dt)

func _fener_guncelle(dt: float) -> void:
	var ac := fener_acik and durum != Durum.OLU
	if _fener_titreme > 0.0:
		_fener_titreme -= dt
		if fmod(_fener_titreme * 17.0, 1.0) < 0.45 or randf() < 0.12: ac = false
	fener.visible = ac; fener_hale.visible = ac
	if not ac: _fener_yon = kamera.global_basis.get_rotation_quaternion(); return
	# fener eli bakisi az geriden izler
	_fener_yon = _fener_yon.slerp(kamera.global_basis.get_rotation_quaternion(), 1.0 - exp(-dt * 15.0))
	var b := Basis(_fener_yon)
	fener.global_transform = Transform3D(b, kamera.global_position + b * Vector3(0.20, -0.17, -0.12))
	fener.light_energy = 17.0 * (1.0 + 0.03 * sin(Time.get_ticks_msec() * 0.021)) * lerpf(1.0, randf_range(0.55, 1.0), korku * korku * 0.6)
	var a := fener.global_position; var r := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, a - b.z * 14.0, MASKE))
	var m: float = 14.0 if r.is_empty() else a.distance_to(r.position)
	fener_hale.global_position = fener_hale.global_position.lerp(a - b.z * maxf(m - 0.55, 0.25), 1.0 - exp(-dt * 18.0))
	fener_hale.light_energy = 1.25 / (1.0 + m * m * 0.10); fener_hale.omni_range = 3.5 + m * 0.35

func _viucut_sesleri(dt: float) -> void:
	# nefes: yorgunluk > korku ; saklanirken Bosluk ile tutulur
	if durum == Durum.SAKLI:
		if not Input.is_action_pressed("zipla"): _tukendi = false
		var ister := Input.is_action_pressed("zipla") and not _tukendi
		if ister and not nefes_tutuyor: nefes_tutuyor = true; Ses.cal("oyuncu_nefes_tut", -10.0)
		elif nefes_tutuyor and not ister:
			nefes_tutuyor = false; Ses.cal("oyuncu_nefes_birak", -8.0); Oyun.ses_cikar(global_position, 1.8, "nefes")
		cigerler = clampf(cigerler + (-dt / 9.0 if nefes_tutuyor else dt / 5.0), 0.0, 1.0)
		if cigerler <= 0.0 and nefes_tutuyor:       # nefes bitti: bir kez, gurultulu solur
			nefes_tutuyor = false; _tukendi = true; Ses.cal("oyuncu_nefes_birak", -8.0); Oyun.ses_cikar(global_position, 4.5, "nefes")
	var ad := ""; var db := -60.0
	if durum != Durum.OLU and not nefes_tutuyor:
		if nefes < 0.55: ad = "oyuncu_nefes_yorgun_loop"; db = lerpf(-7.0, -22.0, nefes / 0.55)
		elif korku > 0.35 or durum == Durum.SAKLI: ad = "oyuncu_nefes_korku_loop"; db = lerpf(-22.0, -11.0, maxf(korku, 0.3))
	_dongu(_nefes_ses, ad, db, dt)
	_dongu(_kalp_ses, ("kalp_hizli_loop" if korku > 0.65 else "kalp_yavas_loop") if korku > 0.2 and durum != Durum.OLU else "", lerpf(-24.0, -5.0, korku), dt)

func _dongu(p: AudioStreamPlayer, ad: String, db: float, dt: float) -> void:
	if ad == "":
		p.volume_db = move_toward(p.volume_db, -60.0, dt * 45.0)
		if p.volume_db <= -59.0 and p.playing: p.stop(); p.set_meta("ad", "")
		return
	if p.get_meta("ad", "") != ad:
		if p.playing and p.volume_db > -34.0: p.volume_db -= dt * 60.0; return
		p.stream = Ses.akis(ad); p.set_meta("ad", ad); p.volume_db = -34.0
		if p.stream: p.play()
	elif not p.playing and p.stream: p.play()
	p.volume_db = move_toward(p.volume_db, db, dt * 30.0)

func ol() -> void:
	durum = Durum.OLU; velocity = Vector3.ZERO; kontrol = false; Ses.dinleme_hedef = 0.0
	oldu.emit()
