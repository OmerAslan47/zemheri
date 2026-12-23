class_name Dunya
extends Node3D
## Mekan: ev, kiler, tunel, ahir, arazi, hava, isik, carpisma, yol agi.

var kapilar: Array[Kapi] = []
var kapi := {}
var lambalar: Array[Light3D] = []
var elektrik_lambalari: Array[Light3D] = []
var ampuller: Array[MeshInstance3D] = []
var elektrik_acik := true
var cevre: WorldEnvironment
var ortam: Environment
var ay: DirectionalLight3D
var kar: GPUParticles3D
var kar_uzak: GPUParticles3D
var kar_firtina: GPUParticles3D
var firtina := 1.0            # 0 sakin .. 1.6 agir
var safak := 0.0              # 0 gece .. 1 gun dogumu
var haliler: Array[AABB] = []
var bolge := ""
var ev_veri: Dictionary
var yer: Yerlesim
var _gurultu := FastNoiseLite.new()
var _ic := 0.0                # 0 disarida .. 1 iceride (yumusatilmis)
var _yeralti := 0.0
var _titreyen := {}

const EV := AABB(Vector3(-7.2, -0.35, -5.2), Vector3(14.4, 6.1, 10.4))
const AHIR := AABB(Vector3(-42.1, -0.3, -14.1), Vector3(10.2, 6.0, 9.2))
const DELIKLER := [Rect2(-7.1, -5.1, 14.2, 10.2), Rect2(-42.0, -14.0, 10.0, 9.0)]
const PATIKA := [Vector2(0, 5.5), Vector2(0.4, 11), Vector2(-0.6, 18), Vector2(0, 27), Vector2(1.6, 34), Vector2(0.2, 42), Vector2(1.5, 50)]
const ARKA_YOL := [Vector2(0.5, -5.8), Vector2(-1.5, -9.5), Vector2(-9, -12.5), Vector2(-17, -11), Vector2(-25, -7.2), Vector2(-31.6, -7)]
const YAN_YOL := [Vector2(-31, -6), Vector2(-21, 0.5), Vector2(-12.5, 6.5), Vector2(-5, 9), Vector2(0, 7.5)]

func kur(ilerleme: Callable) -> void:
	Oyun.dunya = self
	_gurultu.seed = 1961; _gurultu.frequency = 0.045; _gurultu.fractal_octaves = 4
	ev_veri = JSON.parse_string(FileAccess.get_file_as_string("res://veri/ev.json"))
	for ad in ["ev_ic", "ev_cam", "ev_dis", "kiler", "ahir"]:
		var n: Node3D = load("res://modeller/ev/%s.glb" % ad).instantiate(); add_child(n); Malzeme.uygula(n)
		if ad == "ev_cam":
			for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false): m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	await ilerleme.call(0.15)
	_carpisma(); _kapilar()
	await ilerleme.call(0.25)
	_arazi()
	await ilerleme.call(0.4)
	_cevre(); _kar_yagisi()
	yer = Yerlesim.new(); add_child(yer)
	await yer.kur(self, ilerleme)
	await ilerleme.call(0.85)
	_kat_isaretle()
	_yol_agi()
	await ilerleme.call(0.97)

# ------------------------------------------------------------------ carpisma
func _govde(tip: String) -> StaticBody3D:
	var b := StaticBody3D.new(); b.collision_layer = 1; b.collision_mask = 0; b.set_meta("tip", tip); b.name = "Carp_" + tip; b.add_to_group("yol"); add_child(b); return b

func _carpisma() -> void:
	var g := {}
	for c in ev_veri.carpisma:
		if not g.has(c.tip): g[c.tip] = _govde(c.tip)
		var a := Vector3(c.min[0], c.min[1], c.min[2]); var b := Vector3(c.max[0], c.max[1], c.max[2])
		var s := CollisionShape3D.new(); var k := BoxShape3D.new(); k.size = b - a; s.shape = k; s.position = (a + b) / 2; g[c.tip].add_child(s)
	for r in ev_veri.rampa:
		var a := Vector3(r.a[0], r.a[1], r.a[2]); var b := Vector3(r.b[0], r.b[1], r.b[2])
		_rampa(g["ahsap" if r.tip == "ahsap" else "tas"], a, b, r.gen)
	var kk: Dictionary = ev_veri.korkuluk
	var a := Vector3(kk.a[0], kk.a[1], kk.a[2]); var b := Vector3(kk.b[0], kk.b[1], kk.b[2]); var d := b - a
	var s := CollisionShape3D.new(); var k := BoxShape3D.new(); k.size = Vector3(kk.gen, kk.yuk, d.length()); s.shape = k
	s.transform = Transform3D(Basis.looking_at(d.normalized(), Vector3.UP), (a + b) / 2); g["ahsap"].add_child(s)

func _rampa(govde: StaticBody3D, a: Vector3, b: Vector3, gen: float) -> void:
	var d := b - a; var y := Vector3(-d.z, 0, d.x).normalized() * gen / 2
	var alt := Vector3.DOWN * 0.22; var s := CollisionShape3D.new(); var k := ConvexPolygonShape3D.new()
	k.points = PackedVector3Array([a + y, a - y, b + y, b - y, a + y + alt, a - y + alt, b + y + alt, b - y + alt]); s.shape = k; govde.add_child(s)

func kutu_carp(ebeveyn: Node3D, konum: Vector3, boyut: Vector3, tip := "ahsap", yol := true, donme := 0.0) -> StaticBody3D:
	var b := StaticBody3D.new(); b.collision_layer = 1; b.collision_mask = 0; b.set_meta("tip", tip)
	if yol: b.add_to_group("yol")
	var s := CollisionShape3D.new(); var k := BoxShape3D.new(); k.size = boyut; s.shape = k; b.add_child(s); ebeveyn.add_child(b); b.position = konum; b.rotation.y = donme
	return b

func _kapilar() -> void:
	for v in ev_veri.kapilar:
		var dosya: String = {"ic": "kapi_ic", "on": "kapi_on", "arka": "kapi_arka", "tahta": "kapi_tahta", "ahir": "kapi_ahir"}[v.tur]
		if v.ad == "tunel": dosya = "kapi_tunel"
		var m: Node3D = load("res://modeller/ev/%s.glb" % dosya).instantiate(); Malzeme.uygula(m)
		var k := Kapi.new(); add_child(k)
		if v.kilit in ["surgu", "surgu_kiler"]:
			v = v.duplicate(); v.kilit = ""
			var s: Node3D = load("res://modeller/ev/surgu.glb").instantiate(); Malzeme.uygula(s); m.add_child(s)
			var ic := -1.0      # surgu kanadin ic yuzunde
			k.kur(v, m); s.position = Vector3(v.gen - 0.20, 1.22, 0.05 * ic * _ic_yuz(k)); s.rotation.y = 0.0 if s.position.z > 0 else PI; k.surgu_node = s
		else: k.kur(v, m)
		kapilar.append(k); kapi[v.ad] = k

func _ic_yuz(k: Kapi) -> float:
	## kanadin yerel +Z'si evin disina bakiyorsa +1
	var z := (k.global_basis * Vector3(0, 0, 1)); var merkez := EV.get_center()
	if k.ad == "tunel": merkez = Vector3(-3, -1.5, -1)
	return 1.0 if z.dot(k.mrk - merkez) > 0 else -1.0

# ------------------------------------------------------------------ arazi
func _yol_uzak(p: Vector2, yol: Array) -> float:
	var m := 99.0
	for i in yol.size() - 1:
		m = minf(m, p.distance_to(Geometry2D.get_closest_point_to_segment(p, yol[i], yol[i + 1])))
	return m

func patika_uzak(x: float, z: float) -> float:
	var p := Vector2(x, z); return minf(_yol_uzak(p, PATIKA), minf(_yol_uzak(p, ARKA_YOL) + 0.2, _yol_uzak(p, YAN_YOL) + 0.35))

func yukseklik(x: float, z: float) -> float:
	var n := _gurultu.get_noise_2d(x, z); var n2 := _gurultu.get_noise_2d(x * 4.0 + 90, z * 4.0)
	var y := -0.26 + n * 0.55 + n2 * 0.08
	var pu := patika_uzak(x, z); var pt := smoothstep(2.6, 0.5, pu)
	y = lerpf(y + 0.10, -0.30 + n2 * 0.05, pt)
	var dx := maxf(maxf(-7.2 - x, x - 7.2), 0.0); var dz := maxf(maxf(-5.2 - z, z - 5.2), 0.0); var de := Vector2(dx, dz).length()
	y = lerpf(y, -0.27 + n2 * 0.04, smoothstep(3.0, 0.6, de)) + 0.42 * exp(-de / 0.55) * (1.0 - pt)      # duvar dibi kar yiginlari
	var ax := maxf(maxf(-42.2 - x, x + 31.8), 0.0); var az := maxf(maxf(-14.2 - z, z + 4.8), 0.0); var da := Vector2(ax, az).length()
	y = lerpf(y, -0.10 + n2 * 0.03, smoothstep(3.5, 0.8, da)) + 0.40 * exp(-da / 0.6) * (1.0 - pt)
	if z > 46.5: y = lerpf(y, -0.34 + n2 * 0.05, smoothstep(46.5, 48.0, z) * smoothstep(57.5, 55.5, z))        # yol
	var ks := maxf(maxf(-49.0 - x, x - 22.0), maxf(-23.0 - z, z - 57.0))       # dis sirtlar
	if ks > 0.0: y += minf(ks * ks * 0.035, 5.0) + minf(ks, 4.0) * 0.12
	return y

func _arazi() -> void:
	const A := 0.5; const NX := 220; const NZ := 220; var ox := -70.0; var oz := -38.0
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in NZ + 1:
		for i in NX + 1:
			var x := ox + i * A; var z := oz + j * A
			st.set_color(Color(smoothstep(1.5, 0.2, patika_uzak(x, z)) * 0.9 + (0.55 * smoothstep(48, 49.5, z) * smoothstep(56, 54.5, z)), 0, 0))
			st.set_uv(Vector2(x, z)); st.add_vertex(Vector3(x, yukseklik(x, z), z))
	for j in NZ:
		for i in NX:
			var c := Vector2(ox + (i + 0.5) * A, oz + (j + 0.5) * A)
			if DELIKLER.any(func(r: Rect2): return r.has_point(c)): continue
			var k := j * (NX + 1) + i
			for v in [k, k + 1, k + NX + 2, k, k + NX + 2, k + NX + 1]: st.add_index(v)
	st.generate_normals(); st.generate_tangents()
	var m := MeshInstance3D.new(); m.mesh = st.commit(); m.name = "Arazi"; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m)
	var sm := ShaderMaterial.new(); sm.shader = load("res://golge/kar_zemin.gdshader")
	sm.set_shader_parameter("kar_renk", Malzeme.doku("kar", "renk")); sm.set_shader_parameter("kar_normal", Malzeme.doku("kar", "normal"))
	sm.set_shader_parameter("ezik_renk", Malzeme.doku("kar_ezik", "renk")); sm.set_shader_parameter("ezik_normal", Malzeme.doku("kar_ezik", "normal"))
	m.material_override = sm
	var b := _govde("kar"); var s := CollisionShape3D.new(); s.shape = m.mesh.create_trimesh_shape(); b.add_child(s)
	for d in [[Vector3(-14, 2, 58), Vector3(80, 10, 1)], [Vector3(-14, 2, -24), Vector3(80, 10, 1)], [Vector3(-50, 2, 17), Vector3(1, 10, 84)], [Vector3(22.5, 2, 17), Vector3(1, 10, 84)]]: kutu_carp(self, d[0], d[1], "kar", false)

func coklu(yol: String, yerler: Array, golge := true, menzil := 0.0) -> void:
	## ayni modelden cok sayida (agac vb.) tek cizimde
	if yerler.is_empty() or not ResourceLoader.exists(yol): return
	var k: Node3D = load(yol).instantiate()
	for n: MeshInstance3D in k.find_children("*", "MeshInstance3D", true, false) + ([k] if k is MeshInstance3D else []):
		var yerel := Transform3D.IDENTITY; var q: Node = n
		while q != null and q is Node3D: yerel = q.transform * yerel; q = q.get_parent()
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = n.mesh; mm.instance_count = yerler.size()
		for i in yerler.size(): mm.set_instance_transform(i, yerler[i] * yerel)
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if golge else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if menzil > 0.0: mi.visibility_range_end = menzil
		add_child(mi)
	k.queue_free()

# ------------------------------------------------------------------ hava ve isik
func _cevre() -> void:
	cevre = WorldEnvironment.new(); ortam = Environment.new(); cevre.environment = ortam; add_child(cevre)
	var sky := Sky.new()
	if ResourceLoader.exists("res://dokular/gokyuzu/gece.hdr"):
		var pm := PanoramaSkyMaterial.new(); pm.panorama = load("res://dokular/gokyuzu/gece.hdr"); pm.energy_multiplier = 1.0; sky.sky_material = pm
	else: sky.sky_material = ProceduralSkyMaterial.new()
	ortam.sky = sky; ortam.background_mode = Environment.BG_COLOR; ortam.background_color = Color(0.012, 0.018, 0.030)
	ortam.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; ortam.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	ortam.tonemap_mode = Environment.TONE_MAPPER_AGX; ortam.tonemap_exposure = 1.25; ortam.tonemap_agx_contrast = 1.35
	ortam.ssao_enabled = true; ortam.ssao_radius = 0.9; ortam.ssao_intensity = 2.6; ortam.ssao_power = 1.6; ortam.ssao_light_affect = 0.25
	ortam.ssil_enabled = true; ortam.ssil_radius = 4.0; ortam.ssil_intensity = 1.3
	ortam.glow_enabled = true; ortam.glow_intensity = 0.5; ortam.glow_bloom = 0.04; ortam.glow_hdr_threshold = 1.1; ortam.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	ortam.volumetric_fog_enabled = true; ortam.volumetric_fog_length = 42.0; ortam.volumetric_fog_detail_spread = 1.8; ortam.volumetric_fog_anisotropy = 0.45
	ortam.volumetric_fog_temporal_reprojection_amount = 0.92; ortam.volumetric_fog_sky_affect = 1.0
	ortam.adjustment_enabled = true; ortam.adjustment_contrast = 1.04; ortam.adjustment_saturation = 0.88
	ay = DirectionalLight3D.new(); ay.rotation_degrees = Vector3(-48, -32, 0); ay.light_color = Color(0.55, 0.68, 0.95); ay.light_energy = 0.12; ay.shadow_enabled = true
	ay.directional_shadow_max_distance = 40.0; ay.light_volumetric_fog_energy = 0.6; ay.light_angular_distance = 3.0; add_child(ay)

func _kar_yagisi() -> void:
	kar = _kar_katmani(6500, Vector3(8, 4.5, 8), 0.015, 0.034, 2.4)
	kar_uzak = _kar_katmani(7000, Vector3(19, 8, 19), 0.04, 0.085, 4.0)
	# tipi: yere yakin, hizli, ruzgar yonunde cizgilesen taneler
	kar_firtina = _kar_katmani(4200, Vector3(11, 2.6, 11), 0.008, 0.019, 1.3)
	var m: ParticleProcessMaterial = kar_firtina.process_material; m.direction = Vector3(-0.92, -0.14, 0.36); m.spread = 7.0; m.initial_velocity_min = 9.0; m.initial_velocity_max = 14.0; m.turbulence_noise_strength = 1.4
	kar_firtina.transform_align = GPUParticles3D.TRANSFORM_ALIGN_DISABLED; m.particle_flag_align_y = true
	var s := (kar_firtina.draw_pass_1 as QuadMesh).material as ShaderMaterial; s.set_shader_parameter("cizgi", true); s.set_shader_parameter("uzama", 9.0)

func _kar_katmani(n: int, kutu: Vector3, b0: float, b1: float, omur: float) -> GPUParticles3D:
	var p := GPUParticles3D.new(); p.amount = n; p.lifetime = omur; p.preprocess = omur; p.local_coords = false; p.fixed_fps = 60; p.interpolate = true
	p.visibility_aabb = AABB(-kutu * 3, kutu * 6); p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ParticleProcessMaterial.new(); m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; m.emission_box_extents = kutu
	m.gravity = Vector3.ZERO; m.direction = Vector3(-0.85, -0.42, 0.35); m.spread = 14; m.initial_velocity_min = 3.0; m.initial_velocity_max = 6.0
	m.turbulence_enabled = true; m.turbulence_noise_strength = 2.4; m.turbulence_noise_scale = 3.2; m.turbulence_influence_min = 0.06; m.turbulence_influence_max = 0.16
	m.scale_min = b0; m.scale_max = b1
	var cv := CurveTexture.new(); var c := Curve.new(); c.add_point(Vector2(0, 0)); c.add_point(Vector2(0.12, 1)); c.add_point(Vector2(0.85, 1)); c.add_point(Vector2(1, 0)); cv.curve = c; m.alpha_curve = cv
	p.process_material = m; var q := QuadMesh.new(); q.size = Vector2.ONE; var s := ShaderMaterial.new(); s.shader = load("res://golge/kar_tane.gdshader")
	var ay := yukseklik(1.4, 51.6)      # son kutu: araba kabini (yerlesim.araba)
	s.set_shader_parameter("kutu_min", [EV.position, AHIR.position, Vector3(-60, -20, -60), Vector3(-1.55, -0.4, 5.0), Vector3(0.54, ay + 0.12, 50.66)]); s.set_shader_parameter("kutu_max", [EV.end, AHIR.end, Vector3(60, -0.5, 60), Vector3(1.55, 2.6, 6.6), Vector3(2.22, ay + 1.33, 53.18)])
	q.material = s; p.draw_pass_1 = q; add_child(p)
	return p

func lamba(konum: Vector3, menzil := 6.5, enerji := 1.5, elektrik := true, renk := Color(1.0, 0.79, 0.54), golge := true) -> OmniLight3D:
	var l := OmniLight3D.new(); l.omni_shadow_mode = OmniLight3D.SHADOW_DUAL_PARABOLOID; l.omni_range = menzil; l.light_energy = enerji; l.light_color = renk; l.shadow_enabled = golge; l.omni_attenuation = 1.15; l.light_size = 0.04
	l.shadow_blur = 1.8; l.shadow_bias = 0.04; l.shadow_normal_bias = 1.2; l.light_volumetric_fog_energy = 0.5; l.distance_fade_enabled = true; l.distance_fade_begin = 22.0; l.distance_fade_shadow = 13.0; l.distance_fade_length = 5.0
	l.set_meta("e", enerji); add_child(l); l.position = konum; lambalar.append(l)
	if elektrik:
		elektrik_lambalari.append(l)
		var m := MeshInstance3D.new(); var s := SphereMesh.new(); s.radius = 0.032; s.height = 0.075; s.radial_segments = 14; s.rings = 8; m.mesh = s; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var mt := ShaderMaterial.new(); mt.shader = load("res://golge/ampul.gdshader"); m.material_override = mt; l.add_child(m); ampuller.append(m)
		var kablo := MeshInstance3D.new(); var c := CylinderMesh.new(); c.top_radius = 0.004; c.bottom_radius = 0.004; c.height = 0.42; kablo.mesh = c; kablo.position.y = 0.27; kablo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; kablo.material_override = Malzeme.al("siyah"); l.add_child(kablo)
		var du := MeshInstance3D.new(); var d := CylinderMesh.new(); d.top_radius = 0.016; d.bottom_radius = 0.021; d.height = 0.05; du.mesh = d; du.position.y = 0.055; du.material_override = Malzeme.al("siyah"); du.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; l.add_child(du)
	return l

func elektrik(ac: bool, titreyerek := false) -> void:
	elektrik_acik = ac
	for i in elektrik_lambalari.size():
		var l := elektrik_lambalari[i]
		if titreyerek: _titret_lamba(l, ac)
		else: l.visible = ac

func _titret_lamba(l: Light3D, son: bool) -> void:
	for i in randi_range(3, 7):
		l.visible = not l.visible
		if l.global_position.distance_to(Oyun.oyuncu.global_position) < 6.0 and l.visible: Ses.cal3("elektrik_kivilcim", l.global_position, -14.0, 10.0)
		await get_tree().create_timer(randf_range(0.03, 0.17)).timeout
	l.visible = son

func titret(sure: float) -> void:
	for l in elektrik_lambalari: _titreyen[l] = sure

func halida_mi(p: Vector3) -> bool:
	for h in haliler: if h.has_point(p + Vector3.UP * 0.05): return true
	return false

func bolge_bul(p: Vector3) -> String:
	if p.y < -0.45: return "tunel" if p.x < -8.1 else "kiler"
	if absf(p.x) < 7.1 and absf(p.z) < 5.1: return "ust" if p.y > 2.6 else "alt"
	if AHIR.has_point(p + Vector3.UP * 0.5): return "ahir"
	return "dis"

func _process(dt: float) -> void:
	var c := get_viewport().get_camera_3d()
	if c == null or ortam == null: return
	var p := c.global_position; bolge = bolge_bul(p)
	var ic_h := 0.0 if bolge == "dis" else (0.75 if bolge == "ahir" else 1.0)
	if bolge == "dis" and is_instance_valid(kapi.get("on")) and kapi["on"].acik_mi(): ic_h = 0.45 * smoothstep(3.0, 0.0, p.distance_to(Vector3(0, 1.6, 5.2)))
	_ic = move_toward(_ic, ic_h, dt * 1.6); _yeralti = move_toward(_yeralti, 1.0 if bolge in ["kiler", "tunel"] else 0.0, dt * 1.2)
	_kat_lambalari(p)
	var gd := smoothstep(0.0, 1.0, safak); var f := firtina
	# ortam isigi: dista kar mavisi, icte neredeyse zifiri
	var dis_r := Color(0.235, 0.26, 0.31).lerp(Color(0.62, 0.60, 0.66), gd); var ic_r := Color(0.10, 0.115, 0.15).lerp(Color(0.42, 0.44, 0.52), gd)
	ortam.ambient_light_color = dis_r.lerp(ic_r, _ic).lerp(Color(0.11, 0.12, 0.155), _yeralti)
	ortam.ambient_light_energy = lerpf(lerpf(0.72, 1.0, gd), lerpf(0.22, 0.55, gd), _ic) * lerpf(1.0, 0.85, _yeralti)
	var sis_r := Color(0.092, 0.102, 0.122).lerp(Color(0.62, 0.56, 0.58), gd)
	ortam.background_color = sis_r * 0.55
	var t := Time.get_ticks_msec() * 0.001; var saganak := 1.0 + clampf(f - 0.95, 0.0, 0.6) * 1.1 * maxf(0.0, sin(t * 0.63) * sin(t * 1.71 + 1.3))
	ortam.volumetric_fog_density = saganak * lerpf(lerpf(0.030, 0.150, clampf(f, 0, 1.6) / 1.6) * lerpf(1.0, 0.55, gd), 0.012, _ic) + 0.012 * _yeralti
	ortam.volumetric_fog_albedo = Color(0.75, 0.82, 0.95); ortam.volumetric_fog_emission = sis_r; ortam.volumetric_fog_emission_energy = lerpf(0.75, 0.0, maxf(_ic, _yeralti))
	ay.light_energy = lerpf(0.16, 0.65, gd) * (1.0 - _yeralti); ay.light_color = Color(0.66, 0.74, 0.92).lerp(Color(1.0, 0.72, 0.52), gd)
	var kp := p + Vector3(2.5, 1.5, -1.0) * minf(f, 1.0)
	for e: GPUParticles3D in [kar, kar_uzak]:
		e.global_position = kp; e.visible = _ic < 0.98 and _yeralti < 0.5
		e.speed_scale = lerpf(0.35, 1.45, minf(f, 1.5) / 1.5); e.amount_ratio = clampf(0.25 + f * 0.6, 0.1, 1.0)
	kar_firtina.global_position = Vector3(p.x + 5.0, p.y - 0.2, p.z - 2.0); kar_firtina.visible = _ic < 0.98 and _yeralti < 0.5 and f > 0.95
	kar_firtina.amount_ratio = clampf((f - 0.95) * 2.0, 0.1, 1.0)
	for l: Light3D in _titreyen.keys():
		_titreyen[l] -= dt; l.light_energy = l.get_meta("e") * (randf_range(0.05, 1.0) if _titreyen[l] > 0.0 else 1.0)
		if _titreyen[l] <= 0.0: _titreyen.erase(l)

func _kat_lambalari(p: Vector3) -> void:
	## goruntu hizi: icerideyken baska kattaki oda lambalari cizilmez (oyun mantigi etkilenmez)
	var ic := bolge in ["alt", "ust", "kiler", "tunel"]
	for l in lambalar:
		var y := l.global_position.y; var acik := true
		if ic and absf(l.global_position.x) > 1.6:
			if y > 2.9: acik = p.y > 2.4
			elif y > -0.45: acik = p.y > -0.9 and p.y < 3.9
			else: acik = p.y < 2.4
		RenderingServer.instance_set_visible(l.get_instance(), acik and l.is_visible_in_tree())

const KAT_BITI := {"alt": 1 << 9, "ust": 1 << 10, "kiler": 1 << 11}

func _kat_isaretle() -> void:
	## goruntu hizi: oda lambalari (merdiven boslugu haric) baska kattaki karakteri gormez, golge haritasi bosuna yeniden cizilmez
	for l: Light3D in lambalar:
		var p := l.global_position
		if absf(p.x) <= 1.6 or absf(p.x) >= 7.1 or absf(p.z) >= 5.1: continue
		var kat := "ust" if p.y > 2.9 else ("alt" if p.y > -0.45 else "kiler")
		for k: String in KAT_BITI:
			if k != kat: l.light_cull_mask &= ~KAT_BITI[k]

func karakter_katmani(model: Node3D, p: Vector3) -> void:
	## karakter bir katin tabaninda duruyorsa o katin bitine gecer; merdivende ve disarida butun isiklar gorur
	var k := 1
	if absf(p.x) < 7.1 and absf(p.z) < 5.1:
		if p.y > 2.7: k = KAT_BITI.ust
		elif absf(p.y) < 0.3: k = KAT_BITI.alt
		elif p.y < -2.5: k = KAT_BITI.kiler
	if model.get_meta("kat", 1) == k: return
	model.set_meta("kat", k)
	for n: VisualInstance3D in model.find_children("*", "VisualInstance3D", true, false): n.layers = k

# ------------------------------------------------------------------ yaratigin yol agi
func _yol_agi() -> void:
	var h := get_world_3d().navigation_map
	NavigationServer3D.map_set_cell_size(h, 0.1); NavigationServer3D.map_set_cell_height(h, 0.05); NavigationServer3D.map_set_edge_connection_margin(h, 0.3)
	var n := NavigationMesh.new(); n.cell_size = 0.1; n.cell_height = 0.05; n.agent_radius = 0.3; n.agent_height = 1.8; n.agent_max_climb = 0.35; n.agent_max_slope = 48.0
	n.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS; n.geometry_collision_mask = 1; n.geometry_source_geometry_mode = NavigationMesh.SOURCE_GEOMETRY_GROUPS_EXPLICIT; n.geometry_source_group_name = "yol"
	n.filter_baking_aabb = AABB(Vector3(-46, -4, -20), Vector3(64, 11, 74)); n.region_min_size = 4.0; n.detail_sample_distance = 4.0
	var r := NavigationRegion3D.new(); r.navigation_mesh = n; add_child(r)
	var k := NavigationMeshSourceGeometryData3D.new(); NavigationServer3D.parse_source_geometry_data(n, k, self); NavigationServer3D.bake_from_source_geometry_data(n, k)
	r.navigation_mesh = n

static func buhar_yap() -> GPUParticles3D:
	## soguk havada nefes buhari
	var p := GPUParticles3D.new(); p.amount = 9; p.lifetime = 1.5; p.one_shot = true; p.explosiveness = 0.35; p.emitting = false; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ParticleProcessMaterial.new(); m.direction = Vector3(0, 0.05, 1); m.spread = 9; m.initial_velocity_min = 0.35; m.initial_velocity_max = 0.6; m.gravity = Vector3(0, 0.10, 0); m.damping_min = 0.4; m.damping_max = 0.6; m.scale_min = 0.6; m.scale_max = 1.1; m.angle_max = 360
	var c := Curve.new(); c.add_point(Vector2(0, 0.25)); c.add_point(Vector2(1, 1.0)); var ct := CurveTexture.new(); ct.curve = c; m.scale_curve = ct
	var a := Curve.new(); a.add_point(Vector2(0, 0)); a.add_point(Vector2(0.15, 1)); a.add_point(Vector2(1, 0)); var at := CurveTexture.new(); at.curve = a; m.alpha_curve = at; p.process_material = m
	var q := QuadMesh.new(); q.size = Vector2(0.26, 0.26); var mt := StandardMaterial3D.new(); mt.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mt.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; mt.billboard_keep_scale = true; mt.vertex_color_use_as_albedo = true; mt.albedo_color = Color(0.85, 0.9, 1.0, 0.16)
	var g := GradientTexture2D.new(); g.fill = GradientTexture2D.FILL_RADIAL; g.fill_from = Vector2(0.5, 0.5); g.fill_to = Vector2(0.5, 0.0); var gr := Gradient.new(); gr.set_color(0, Color(1, 1, 1, 1)); gr.set_color(1, Color(1, 1, 1, 0)); g.gradient = gr; mt.albedo_texture = g; mt.roughness = 1.0; mt.proximity_fade_enabled = true; mt.proximity_fade_distance = 0.15; q.material = mt; p.draw_pass_1 = q
	return p
