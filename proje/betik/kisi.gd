class_name Kisi
extends Node3D
## Elif, sahte Elif ve Karabas: yurur, takip eder, bakar. (yerel on yuz: +Z)

var model: Node3D
var anim: AnimationPlayer
var takip: Node3D
var ara := 1.5
var hiz := 0.0
var h_yuru := 1.0
var hedef := Vector3.INF
var bak := Vector3.INF
var nefesli := false
var tur := "elif"
var _yol := PackedVector3Array()
var _yol_t := 0.0
var _ad := ""
var _buhar: GPUParticles3D
var _buhar_t := 0.0
var _adim_y := 0.0

static func kur(ebeveyn: Node, tur_: String, p: Vector3, yaw := 0.0, nefes := false) -> Kisi:
	var k := Kisi.new(); k.tur = tur_; k.nefesli = nefes; ebeveyn.add_child(k); k.global_position = p; k.rotation.y = yaw; return k

var _son_cizim := Vector3.ZERO
func _notification(n: int) -> void:
	# isinlanmalarda ara kareler eski yerden kaymasin (fizik yumusatmasi acik)
	if n != NOTIFICATION_TRANSFORM_CHANGED or not is_inside_tree(): return
	if global_position.distance_squared_to(_son_cizim) > 0.09: reset_physics_interpolation()
	_son_cizim = global_position

func _ready() -> void:
	add_to_group("kisi"); physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; set_notify_transform(true)
	var y := "res://modeller/karakter/%s.glb" % ("karabas" if tur == "karabas" else "elif")
	if ResourceLoader.exists(y): model = load(y).instantiate(); add_child(model); anim = model.find_child("AnimationPlayer", true, false); Malzeme.karakter(model, tur)
	h_yuru = 0.61 if tur != "karabas" else 2.95      # olculen animasyon hizlari
	if nefesli:
		_buhar = Dunya.buhar_yap(); add_child(_buhar); _buhar.position = Vector3(0, 1.08, 0.14) if tur != "karabas" else Vector3(0, 0.75, 0.5)
	oynat("bekle-loop", 0.0)

func oynat(ad: String, gecis := 0.35, h := 1.0) -> void:
	if anim == null: return
	var g := ad
	if not anim.has_animation(g): g = ad.trim_suffix("-loop") if anim.has_animation(ad.trim_suffix("-loop")) else ad + "-loop"
	if not anim.has_animation(g): return
	anim.speed_scale = h
	if _ad == ad and anim.is_playing(): return
	_ad = ad; anim.play(g, gecis)

func bas() -> Vector3: return global_position + Vector3.UP * (1.12 if tur != "karabas" else 0.7)

func gercek_goz() -> void:
	## gercek Elif'in gozleri canli kahverengi; sahtesininki hep kapkara kalir
	for m: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in m.mesh.get_surface_count():
			var k := m.mesh.surface_get_material(i) as StandardMaterial3D
			if k and k.resource_name == "elif_goz": k = k.duplicate(); k.albedo_texture = load("res://dokular/araba_cam/goz_gercek.png"); m.set_surface_override_material(i, k)

func kafa_yeri() -> Vector3:
	## basin gercek yeri (otururken bas() yanlis kalir)
	var i := model.find_child("Skeleton3D", true, false) as Skeleton3D if model else null; var b := i.find_bone("head") if i else -1
	return i.global_transform * i.get_bone_global_pose(b).origin + Vector3.UP * 0.09 if b >= 0 else bas()

func yuzune_bak(p: Vector3, sure := 1.2) -> void:
	## basini yavasca p'ye cevirir; govde animasyonu surer
	var i := model.find_child("Skeleton3D", true, false) as Skeleton3D if model else null
	if i == null: return
	var m := i.get_node_or_null("KafaBakis") as KafaBakis
	if m == null: m = KafaBakis.new(); m.name = "KafaBakis"; i.add_child(m)
	m.hedef = p; create_tween().tween_property(m, "guc", 1.0, sure).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)

func git(p: Vector3, h := 1.4) -> void: hedef = p; hiz = h; _yol_t = 0.0; takip = null
func vardi() -> bool: return hedef == Vector3.INF

func _physics_process(dt: float) -> void:
	if model: Oyun.dunya.karakter_katmani(model, global_position)
	var h := 0.0; var yer := hedef
	if takip and is_instance_valid(takip):
		var m := global_position.distance_to(takip.global_position); yer = takip.global_position
		if m > ara: h = clampf((m - ara) * 2.0 + 0.6, 0.6, 2.2 if tur == "elif" else 4.6)      # Elif cocuk: kosu animasyonu yok
		if m > 14.0: _yakina_isinla()
	elif hedef != Vector3.INF:
		if global_position.distance_to(hedef) < 0.25: hedef = Vector3.INF
		else: h = hiz
	if h > 0.0:
		_yol_t -= dt
		if _yol_t <= 0.0 or _yol.is_empty(): _yol = NavigationServer3D.map_get_path(get_world_3d().navigation_map, global_position, yer, true); _yol_t = 0.35
		while _yol.size() > 1 and Vector2(_yol[0].x - global_position.x, _yol[0].z - global_position.z).length() < 0.18: _yol.remove_at(0)
		var n: Vector3 = _yol[0] if not _yol.is_empty() else yer
		var d := n - global_position; d.y = 0; var ad := minf(h * dt, d.length())
		if d.length() > 0.01:
			global_position += d.normalized() * ad; rotation.y = lerp_angle(rotation.y, atan2(d.x, d.z), 1.0 - exp(-dt * 8.0))
		_adim_y += ad
		if _adim_y > 0.48 and tur != "karabas": _adim_y = 0.0; Ses.cal3("adim_" + Oyun.oyuncu.zemin_tipi(), global_position, -12.0, 12.0, 1.35)
		for k: Kapi in Oyun.dunya.kapilar:
			if not k.acik_mi() and not k.kilitli() and not k._hareketli and k.mrk.distance_to(global_position + Vector3.UP) < 0.95: k.ac(global_position)
	elif bak != Vector3.INF:
		var d := bak - global_position; rotation.y = lerp_angle(rotation.y, atan2(d.x, d.z), 1.0 - exp(-dt * 3.0))
	elif takip: var d2 := takip.global_position - global_position; rotation.y = lerp_angle(rotation.y, atan2(d2.x, d2.z), 1.0 - exp(-dt * 3.0))
	var r := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 0.6, global_position + Vector3.DOWN * 0.8, 1))
	if not r.is_empty(): global_position.y = lerpf(global_position.y, r.position.y, 1.0 - exp(-dt * 18.0))
	if takip or hedef != Vector3.INF:
		if h > 0.05: oynat("kos-loop" if tur == "karabas" else "yuru-loop", 0.25, clampf(h / h_yuru, 0.6, 3.2))
		else: oynat("bekle-loop")
	if _buhar:
		_buhar_t -= dt
		if _buhar_t <= 0.0: _buhar_t = randf_range(2.2, 3.4); _buhar.restart()

func _yakina_isinla() -> void:
	var o := Oyun.oyuncu; var p := o.global_position - o.ileri() * 2.5
	global_position = NavigationServer3D.map_get_closest_point(get_world_3d().navigation_map, p)
