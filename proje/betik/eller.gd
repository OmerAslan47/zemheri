class_name Eller
extends Node3D
## Birinci sahis kollar: fener (sag), telsiz (sol). Model kamera uzayinda hazirlandi: orijin goz, ileri -Z.

const KATMAN := 2                 # yalniz eller: fener isigi ve lekeler bu katmana dusmez
const TEK_SEFERLIK := ["uzan", "firlat", "telsiz_kaldir", "telsiz_indir"]

var o: Oyuncu
var model: Node3D
var anim: AnimationPlayer
var iskelet: Skeleton3D
var _fener: Array[Node] = []
var _telsiz: Array[Node] = []
var _cam: StandardMaterial3D
var _dolgu: OmniLight3D
var _telsiz_kalan := 0.0          # >0: telsiz agizda
var _telsiz_yukari := false
var _sag_kol := -1

static func kur(oyuncu: Oyuncu) -> Eller:
	if not ResourceLoader.exists("res://modeller/karakter/eller.glb"): return null
	var e := Eller.new(); e.o = oyuncu; e.name = "Eller"; oyuncu.kamera.add_child(e); return e

func _ready() -> void:
	process_priority = 10          # AnimationPlayer'dan sonra: sag kolu gizleyebilmek icin
	model = load("res://modeller/karakter/eller.glb").instantiate(); add_child(model)
	anim = model.find_child("AnimationPlayer", true, false); iskelet = model.find_child("Skeleton3D", true, false)
	if iskelet: _sag_kol = iskelet.find_bone("upperarm_r")
	for m: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		m.layers = KATMAN; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.extra_cull_margin = 2.0
		for i in m.mesh.get_surface_count():
			var kaynak := m.mesh.surface_get_material(i) as StandardMaterial3D
			if kaynak == null: continue
			var mt := kaynak.duplicate() as StandardMaterial3D
			mt.use_z_clip_scale = true; mt.z_clip_scale = 0.3       # duvarin icine girmez
			mt.use_fov_override = true; mt.fov_override = 74.0      # kosarken gorus acisi buyuyunce eller esnemez
			m.set_surface_override_material(i, mt)
			if kaynak.resource_name == "fener_cam": _cam = mt
		if m.name.begins_with("fener"): _fener.append(m)
		if m.name.begins_with("telsiz"): _telsiz.append(m)
	_dolgu = OmniLight3D.new(); _dolgu.light_cull_mask = KATMAN; _dolgu.shadow_enabled = false; _dolgu.omni_range = 1.0
	_dolgu.light_energy = 0.22; _dolgu.light_color = Color(1.0, 0.86, 0.68); _dolgu.position = Vector3(0.0, 0.02, -0.14); _dolgu.light_volumetric_fog_energy = 0.0; add_child(_dolgu)
	oynat("bekle")

func oynat(ad: String, gecis := 0.2, hiz := 1.0) -> void:
	if anim == null or not anim.has_animation(ad): return
	if anim.current_animation == ad and anim.is_playing(): anim.speed_scale = hiz; return
	anim.speed_scale = hiz; anim.play(ad, gecis)

func telsiz(sure := 2.4) -> void:
	## telsiz konusmasi surdukce cagrilir: eli agiza kaldirir
	_telsiz_kalan = maxf(_telsiz_kalan, sure)

func _process(dt: float) -> void:
	if o == null or anim == null: return
	_telsiz_kalan = maxf(0.0, _telsiz_kalan - dt)
	var telsizde := _telsiz_kalan > 0.0
	var gorun := not o.tasiyor and o.durum != Oyuncu.Durum.OLU and o.durum != Oyuncu.Durum.SAKLI and Oyun.arayuz.oyunda and not Oyun.arayuz._okunuyor
	if o.durum == Oyuncu.Durum.SAHNE and not telsizde and not _telsiz_yukari: gorun = false
	var tek := anim.is_playing() and anim.current_animation in TEK_SEFERLIK
	if not o.fener_var and not telsizde and not _telsiz_yukari and not tek: gorun = false
	visible = gorun
	if not gorun: _telsiz_yukari = telsizde; return
	for n in _fener: (n as Node3D).visible = o.fener_var
	for n in _telsiz: (n as Node3D).visible = telsizde or _telsiz_yukari
	_dolgu.visible = o.fener_acik
	if _cam: _cam.emission_energy_multiplier = 2.5 if o.fener_acik else 0.0
	if telsizde != _telsiz_yukari and not tek:
		_telsiz_yukari = telsizde
		oynat("telsiz_kaldir" if telsizde else "telsiz_indir", 0.15)
	elif not tek:
		if _telsiz_yukari: oynat("telsiz_konus", 0.2)
		else:
			var h := Vector2(o.velocity.x, o.velocity.z).length() if o.durum == Oyuncu.Durum.SERBEST else 0.0
			if h < 0.35: oynat("bekle", 0.3)
			elif h < 3.0: oynat("yuru", 0.25, clampf(h / Oyuncu.YURU, 0.55, 1.3))
			else: oynat("kos", 0.2, clampf(h / Oyuncu.KOS, 0.7, 1.15))
	if iskelet and _sag_kol >= 0 and not o.fener_var: iskelet.set_bone_pose_scale(_sag_kol, Vector3.ONE * 0.001)
	elif iskelet and _sag_kol >= 0 and iskelet.get_bone_pose_scale(_sag_kol).x < 0.5: iskelet.set_bone_pose_scale(_sag_kol, Vector3.ONE)
