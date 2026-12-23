class_name Yerlesim
extends Node3D
## Esyalar, isiklar, bulmacalar. Yon: model on yuzu +Z. yaw 0 guneye, PI/2 doguya, PI kuzeye, -PI/2 batiya bakar.

var d: Dunya
var dinamik: Node3D
var _onb := {}
var _kutu := {}
var araba: Node3D
var araba_goz: Marker3D
var araba_cikis: Marker3D
var araba_yolcu: Marker3D
var araba_arka: Marker3D
var pano: Node3D
var pano_yeri := Vector3(1.25, -1.5, -0.6)
var teyp: Node3D
var teyp_dugum: Node3D
var teyp_yeri := Vector3.ZERO
var teyp_calisiyor := false
var sandik: Node3D
var soba: Node3D
var soba_isik: OmniLight3D
var soba_ates: GPUParticles3D
var soba_ses: AudioStreamPlayer3D
var gaz_isik: OmniLight3D
var sundurma: OmniLight3D
var saat: Node3D
var fenerler: Array = []
var _cam_kar: GPUParticles3D
var _hane := [0, 0, 0, 0]
var _hane_y := [0.0, 0.0, 0.0, 0.0]
var _e_sigorta: Etkilesim
var _e_salter: Etkilesim
var _e_tasma: Etkilesim
var _e_soba: Etkilesim
var _e_gozet: Etkilesim
var _e_yan: Etkilesim
var _kucak: Node3D
const G := PI
const B := -PI / 2      # batiya bakar (dogu duvarina dayali)
const D := PI / 2       # doguya bakar (bati duvarina dayali)

func yol(ad: String) -> String:
	for y in ["res://modeller/ozel/%s.glb" % ad, "res://modeller/hazir/%s/%s.glb" % [ad, ad]]: if ResourceLoader.exists(y): return y
	return ""

func model(ad: String) -> Node3D:
	if not _onb.has(ad):
		var y := yol(ad)
		if y == "": print("model yok: ", ad)
		_onb[ad] = load(y) if y != "" else null
	return _onb[ad].instantiate() if _onb[ad] else Node3D.new()

func kutu(ad: String) -> AABB:
	if _kutu.has(ad): return _kutu[ad]
	var n := model(ad); var a := AABB(); var ilk := true
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []):
		var t := Transform3D.IDENTITY; var q: Node = m
		while q is Node3D: t = (q as Node3D).transform * t; q = q.get_parent()
		var b := t * m.get_aabb(); a = b if ilk else a.merge(b); ilk = false
	n.free(); _kutu[ad] = a; return a

func koy(ad: String, p: Vector3, yaw := 0.0, carp := false, olcek := 1.0, eb: Node3D = null) -> Node3D:
	var n := model(ad); (eb if eb else self).add_child(n); n.position = p; n.rotation.y = yaw; n.scale = Vector3.ONE * olcek
	if carp:
		var k := kutu(ad); var s := k.size * olcek; s.y = maxf(s.y, 0.1); var b := d.kutu_carp(eb if eb else self, p + Basis(Vector3.UP, yaw) * (k.get_center() * olcek), s, "ahsap", true, yaw); b.name = "C_" + ad
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		m.visibility_range_end = clampf(m.get_aabb().size.length() * olcek * 30.0, 14.0, 90.0)
		# yassi ya da yumusak parcalar cok ucgenli ama golgesi belli olmaz
		if m.get_aabb().size.length() * olcek < 0.22 or ad == "mektup" or String(m.name) in ["yorgan", "minderler"]: m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if ad == "cerceve_oval": _eski_foto(n)
	if ad == "ayna": _ortu(n)
	return n

func _ortu(n: Node3D) -> void:
	## yas evinde aynalar ortulur: onunde kivrimli beyaz bez
	var k := kutu("ayna"); var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var nx := 24; var ny := 18
	for j in ny + 1:
		for i in nx + 1:
			var u := float(i) / nx - 0.5; var v := float(j) / ny
			var alt := k.position.y + 0.10 - 0.07 * u - 0.035 * sin(u * 9.0 + 1.3) - 0.012 * sin(u * 23.0)      # duzensiz etek, altindan ayna cercevesi gorunur
			var yk := lerpf(k.end.y + 0.025, alt, v)
			var kivrim := (0.026 * sin(u * 15.0 + v * 3.5) + 0.010 * sin(u * 38.0 - v * 7.0) * v) * (0.15 + v)
			st.set_color(Color.WHITE * (0.84 + 0.16 * sin(u * 15.0 + v * 3.5 + 0.9) * (0.3 + 0.7 * v))); st.set_uv(Vector2(u * k.size.x, v * k.size.y) * 1.6)
			st.add_vertex(Vector3(k.get_center().x + u * k.size.x * (1.04 + 0.07 * v), yk, k.end.z + 0.02 + kivrim - 0.02 * smoothstep(0.42, 0.5, absf(u))))
	for j in ny:
		for i in nx:
			var a := j * (nx + 1) + i
			for q in [a, a + 1, a + nx + 2, a, a + nx + 2, a + nx + 1]: st.add_index(q)
	st.generate_normals(); st.generate_tangents(); var m := MeshInstance3D.new(); m.mesh = st.commit()
	var mt := StandardMaterial3D.new(); mt.albedo_color = Color(0.40, 0.39, 0.37); mt.normal_enabled = true; mt.normal_texture = Malzeme.doku("perde", "normal"); mt.normal_scale = 0.7; mt.roughness = 1.0; mt.cull_mode = BaseMaterial3D.CULL_DISABLED; mt.vertex_color_use_as_albedo = true
	m.material_override = mt; n.add_child(m)

var _foto_sira := 0
func _eski_foto(n: Node3D) -> void:
	## cerceve modelinin hazir resmi yerine konagin kendi eski fotograflari
	var yol_ := "res://dokular/hikaye/eski_foto_%d.png" % (1 + _foto_sira % 3); _foto_sira += 1
	if not ResourceLoader.exists(yol_): return
	var mt := StandardMaterial3D.new(); mt.albedo_texture = load(yol_); mt.roughness = 0.7
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for i in m.mesh.get_surface_count():
			var k := m.mesh.surface_get_material(i)
			if k and k.resource_name.ends_with("artwork"): m.set_surface_override_material(i, mt)

func hali(ad: String, p: Vector3, b: Vector2, yaw := 0.0) -> void:
	var m := MeshInstance3D.new(); var q := PlaneMesh.new(); q.size = b; q.subdivide_width = 10; q.subdivide_depth = 16; m.mesh = q; m.material_override = Malzeme.al(ad); add_child(m); m.position = p + Vector3.UP * 0.012; m.rotation.y = yaw; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var g := Vector2(b.y, b.x) if absf(sin(yaw)) > 0.7 else b; d.haliler.append(AABB(p - Vector3(g.x / 2, 0.1, g.y / 2), Vector3(g.x, 0.5, g.y)))

func leke(ad: String, p: Vector3, b: Vector3, r := Vector3.ZERO, saydam := 1.0) -> Decal:
	var t := Malzeme.doku(ad, "renk"); if t == null: return null
	var k := Decal.new(); k.cull_mask = 0xFFFFF & ~Eller.KATMAN; k.texture_albedo = t; k.texture_normal = Malzeme.doku(ad, "normal"); k.size = b; k.position = p; k.rotation = r; k.albedo_mix = saydam; k.modulate.a = saydam; k.distance_fade_enabled = true; k.distance_fade_begin = 14.0; k.distance_fade_length = 4.0; add_child(k); return k

func perde(x: float, y: float, z: float, eks: String, gen: float, yuk: float, ic: float) -> void:
	## pencerenin iki yaninda toplanmis kumas
	for yan in [-1.0, 1.0]:
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var nx := 26; var ny := 10; var en := gen * 0.34; var r := randf() * 9.0
		for j in ny + 1:
			for i in nx + 1:
				var u := float(i) / nx; var v := float(j) / ny; var bz := lerpf(1.0, 0.72, sin(v * PI * 0.62)); var a: float = yan * (gen * 0.56 - en * bz * u) + 0.0
				var c := 0.032 * sin(u * 27.0 + r + v * 0.7) * lerpf(0.55, 1.0, v); st.set_uv(Vector2(u * 1.4, v * yuk)); st.set_color(Color.WHITE * (0.72 + 0.28 * cos(u * 27.0 + r)))
				st.add_vertex(Vector3(a, -v * yuk, c) if eks == "z" else Vector3(c, -v * yuk, a))
		for j in ny:
			for i in nx:
				var k := j * (nx + 1) + i
				for q in [k, k + 1, k + nx + 2, k, k + nx + 2, k + nx + 1]: st.add_index(q)
		st.generate_normals(); st.generate_tangents(); var m := MeshInstance3D.new(); m.mesh = st.commit(); var mt: StandardMaterial3D = Malzeme.al("perde"); mt.cull_mode = BaseMaterial3D.CULL_DISABLED; m.material_override = mt; add_child(m); m.position = Vector3(x, y, z) + (Vector3(0, 0, ic * 0.09) if eks == "z" else Vector3(ic * 0.09, 0, 0))
	var k := MeshInstance3D.new(); var c := CylinderMesh.new(); c.top_radius = 0.011; c.bottom_radius = 0.011; c.height = gen * 1.3; k.mesh = c; k.material_override = Malzeme.al("ahsap_kiris"); add_child(k); k.position = Vector3(x, y + 0.01, z) + (Vector3(0, 0, ic * 0.09) if eks == "z" else Vector3(ic * 0.09, 0, 0)); k.rotation = Vector3(0, 0, PI / 2) if eks == "z" else Vector3(PI / 2, 0, 0)

func blok(p: Vector3, b: Vector3, mal: String, carp := true, r := Vector3.ZERO, eb: Node3D = null) -> MeshInstance3D:
	var m := MeshInstance3D.new(); var k := BoxMesh.new(); k.size = b; m.mesh = k; var mt := (Malzeme.al(mal) as StandardMaterial3D).duplicate() as StandardMaterial3D; mt.uv1_triplanar = true; mt.uv1_world_triplanar = true; mt.vertex_color_use_as_albedo = false; m.material_override = mt
	(eb if eb else self).add_child(m); m.position = p; m.rotation = r
	if carp: d.kutu_carp(eb if eb else self, p, b, "tas", true, r.y)
	return m

# ------------------------------------------------------------------ kalici duzen
func kur(dunya: Dunya, ilerleme: Callable) -> void:
	d = dunya
	_soba_odasi(); _mutfak(); await ilerleme.call(0.48)
	_nine(); _sandik_odasi(); _hol(); await ilerleme.call(0.56)
	_ust(); await ilerleme.call(0.64)
	_kiler(); _ahir(); await ilerleme.call(0.72)
	_disari(); _isiklar(); await ilerleme.call(0.80)

func _soba_odasi() -> void:
	soba = koy("soba", Vector3(3.3, 0, 0.64), 0.0, false); d.kutu_carp(self, Vector3(3.3, 0.45, 0.62), Vector3(0.72, 0.9, 0.6), "tas")
	blok(Vector3(3.3, 0.012, 0.75), Vector3(1.15, 0.025, 1.0), "tas_zemin", false)
	koy("sedir", Vector3(4.35, 0, 4.33), G, true); koy("sedir", Vector3(6.34, 0, 2.55), B, true); hali("kilim_1", Vector3(4.15, 0, 2.45), Vector2(2.0, 3.0), D)
	koy("masa_cekmeceli", Vector3(4.5, 0, 2.9), 0.12, true); koy("cay_takimi", Vector3(4.5, 0.53, 2.9), 0.5); koy("minder", Vector3(3.1, 0.01, 2.15), 0.3); koy("minder", Vector3(3.55, 0.01, 1.75), 1.1)
	koy("komodin", Vector3(6.45, 0, 0.42), 0.0, true, 1.05); koy("televizyon", Vector3(6.42, 0.65, 0.45), -0.35)
	koy("konsol_cekmeceli", Vector3(1.9, 0, 4.05), D, true, 0.9); koy("telefon", Vector3(1.86, 1.09, 3.85), D + 0.2); koy("saat_masa", Vector3(1.84, 1.09, 4.3), D)
	koy("cerceve_oval", Vector3(1.62, 1.72, 4.05), D); koy("ayna", Vector3(6.77, 1.45, 1.1), B); koy("sepet_genis", Vector3(2.45, 0, 0.45), 0.4); _odun(Vector3(2.45, 0.05, 0.42), 5, 0.36)
	for x in [3.05, 5.5]: perde(x, 2.28, 4.78, "z", 1.25, 1.5, -1)
	perde(6.78, 2.28, 2.5, "x", 1.25, 1.5, -1); leke("kir_leke_1", Vector3(3.3, 1.9, 0.1), Vector3(1.4, 0.4, 1.6), Vector3(PI / 2, 0, 0), 0.7)

func _odun(p: Vector3, n: int, uz: float) -> void:
	for i in n:
		var m := MeshInstance3D.new(); var c := CylinderMesh.new(); var r := randf_range(0.035, 0.055); c.top_radius = r; c.bottom_radius = r * 1.08; c.height = uz * randf_range(0.85, 1.1); c.radial_segments = 9; m.mesh = c
		var t := Malzeme.al("kabuk_") as StandardMaterial3D
		if t == null:
			t = StandardMaterial3D.new(); t.albedo_texture = Malzeme.doku("agac_kabuk", "renk"); t.albedo_color = Color(0.7, 0.62, 0.55); t.normal_enabled = true; t.normal_texture = Malzeme.doku("agac_kabuk", "normal"); t.roughness = 0.95; t.uv1_scale = Vector3(1, 0.6, 1); Malzeme._on["kabuk_"] = t
		m.material_override = t; add_child(m); var kt := i / 4; m.position = p + Vector3((i % 4 - 1.5) * 0.095 + (0.045 if kt % 2 else 0.0), 0.045 + kt * 0.085, randf_range(-0.02, 0.02)); m.rotation = Vector3(PI / 2, randf_range(-0.12, 0.12), 0)

func _mutfak() -> void:
	blok(Vector3(4.2, 0.80, -4.48), Vector3(2.3, 0.09, 0.66), "tas_zemin", false); blok(Vector3(4.2, 0.38, -4.52), Vector3(2.2, 0.76, 0.54), "tas_duvar", false); d.kutu_carp(self, Vector3(4.2, 0.43, -4.48), Vector3(2.3, 0.86, 0.66), "tas")
	koy("dolap_alcak", Vector3(2.3, 0, -4.46), 0.0, true, 0.9); koy("dolap_yuksek", Vector3(6.2, 0, -4.44), 0.0, true, 0.93)
	koy("masa_kare", Vector3(4.25, 0, -2.35), 0.08, true); koy("sandalye_mavi", Vector3(3.55, 0, -2.75), 1.9, false, 0.88); koy("sandalye_mavi", Vector3(4.9, 0, -1.95), -1.3, false, 0.88)
	var dev := koy("sandalye_beyaz", Vector3(4.9, 0.23, -3.35), 0.6); dev.rotation = Vector3(0, 0.6, PI / 2)
	for e in [["legen_bakir", Vector3(3.6, 0.845, -4.45), 0.2], ["caydanlik", Vector3(4.75, 0.845, -4.5), 0.7], ["tencere_emaye", Vector3(5.1, 0.845, -4.42), 0.0], ["kesme_tahtasi", Vector3(4.15, 0.845, -4.42), 0.1], ["surahi_emaye", Vector3(2.0, 1.07, -4.5), 0.5], ["comlek", Vector3(2.55, 1.07, -4.5), 0.0], ["kase_ahsap", Vector3(4.05, 0.80, -2.3), 0.0], ["kasik_tahta", Vector3(4.3, 0.80, -2.15), 1.0], ["gugum", Vector3(6.5, 0, -3.6), 0.0], ["kova_ahsap", Vector3(6.4, 0, -0.5), 0.6], ["sepet_kapakli", Vector3(6.0, 0, -0.35), 0.2], ["tava_bakir", Vector3(5.25, 1.5, -4.77), 0.0]]:
		var n := koy(e[0], e[1], e[2]); if e[0] == "tava_bakir": n.rotation = Vector3(-PI / 2, 0, 0)
	koy("raf_duvar", Vector3(1.78, 1.25, -1.1), D, false, 0.8); koy("supurge", Vector3(1.72, 0, -3.75), D); perde(6.78, 2.28, -2.5, "x", 1.25, 1.35, -1); perde(4.3, 2.28, -4.78, "z", 1.25, 1.35, 1); leke("kir_leke_2", Vector3(4.6, 1.5, -4.79), Vector3(1.8, 0.3, 1.2), Vector3(PI / 2, 0, 0), 0.55)

func _nine() -> void:
	_yatak("karyola", Vector3(-6.13, 0, 3.72), G, Vector3(0.95, 0, 0)); sandik = koy("sandik", Vector3(-4.0, 0, 0.42)); d.kutu_carp(self, Vector3(-4.0, 0.33, 0.42), Vector3(1.2, 0.66, 0.62))
	koy("komodin", Vector3(-5.1, 0, 4.5), G, true); teyp = koy("teyp", Vector3(-5.1, 0.622, 4.42), G); teyp_dugum = Node3D.new(); add_child(teyp_dugum); teyp_yeri = Vector3(-5.1, 0.72, 4.4); teyp_dugum.position = teyp_yeri
	_dolap(Vector3(-2.36, 0, 0.52), 0.0); koy("sallanan_sandalye", Vector3(-2.35, 0, 4.15), -2.4, true); koy("cikrik", Vector3(-4.0, 0, 4.25), D); hali("kilim_2", Vector3(-3.7, 0, 2.6), Vector2(0.85, 2.7), D)
	koy("ayna", Vector3(-1.61, 1.4, 1.75), B); koy("cerceve_oval", Vector3(-4.0, 1.6, 0.1), 0.0); koy("samdan_ahsap", Vector3(-4.95, 0.622, 4.62), 0.0)
	for x in [-3.05, -5.5]: perde(x, 2.28, 4.78, "z", 1.25, 1.5, -1)
	perde(-6.78, 2.28, 2.5, "x", 1.25, 1.5, 1)

func _yatak(ad: String, p: Vector3, yaw: float, yan: Vector3) -> Saklanma:
	## yatak + altina saklanma. yan: oyuncunun girdigi taraf (dunya ekseni)
	var k := kutu(ad); var n := koy(ad, p, yaw); var b := Basis(Vector3.UP, yaw)
	var ust := Vector3(k.size.x, 0.35, k.size.z); d.kutu_carp(self, p + Vector3(0, 0.62, 0), ust if absf(sin(yaw)) < 0.7 else Vector3(ust.z, ust.y, ust.x), "ahsap", false); d.kutu_carp(self, p + Vector3(0, 0.2, 0), (ust + Vector3(-0.2, 0.05, -0.2)) if absf(sin(yaw)) < 0.7 else Vector3(ust.z - 0.2, 0.4, ust.x - 0.2), "ahsap", true).collision_layer = 0
	var s := Saklanma.kur(self, "yatak", null, Vector3(0.5, 0.42, 1.3), Vector3(0, 0.24, -0.12), Vector3(0, 0.03, 0.62)); s.global_position = p + yan.normalized() * (k.size.x / 2 - 0.12); s.rotation.y = atan2(yan.x, yan.z); s.sinir = Vector2(1.0, 0.16); n.name = "Yatak"; b = b
	s.get_child(0).shape.size = Vector3(1.5, 0.44, 0.5); return s

func _dolap(p: Vector3, yaw: float) -> Saklanma:
	var m := model("dolap"); var s := Saklanma.kur(self, "dolap", m, Vector3(1.34, 2.3, 0.80), Vector3(0, 1.58, -0.06), Vector3(0, 0.03, 0.86)); s.position = p; s.rotation.y = yaw; s.add_to_group("yol"); return s

func _sandik_odasi() -> void:
	koy("raf_buyuk", Vector3(-5.2, 0, -3.33), 0.0, true); _dolap(Vector3(-2.02, 0, -1.45), B)
	for e in [["kasa_1", Vector3(-3.85, 0, -3.36), 0.05, 1], ["kasa_2", Vector3(-6.4, 0, -0.75), 0.1, 1], ["bavul", Vector3(-3.8, 0.35, -3.36), 0.2, 0], ["sepet_kapakli", Vector3(-5.3, 0.02, -2.75), 0.0, 0], ["supurge", Vector3(-6.7, 0, -3.3), 0.6, 0], ["kurek", Vector3(-6.72, 0, -2.75), D, 0], ["fici", Vector3(-4.05, 0, -0.5), 0.0, 1], ["merdiven_seyyar", Vector3(-3.0, 0, -0.42), 0.1, 1], ["teneke_pasli", Vector3(-4.95, 1.18, -3.35), 0.0, 0], ["siseler_1", Vector3(-5.5, 0.82, -3.35), 0.0, 0], ["siseler_3", Vector3(-5.38, 0.82, -3.3), 0.0, 0], ["kazan_bakir", Vector3(-5.0, 0.45, -3.33), 0.0, 0], ["lamba_gaz", Vector3(-5.6, 1.18, -3.33), 0.0, 0]]: koy(e[0], e[1], e[2], e[3] == 1)

func _hol() -> void:
	hali("kilim_2", Vector3(0.52, 0, 0.6), Vector2(0.95, 3.4)); koy("bank_kirmizi", Vector3(-1.14, 0, 4.15), D, true, 0.92); koy("cerceve_oval", Vector3(1.39, 1.55, 0.35), B); koy("cerceve_oval", Vector3(1.39, 1.68, -0.35), B, false, 0.8); koy("cerceve_oval", Vector3(1.39, 1.58, -0.95), B, false, 0.9)
	koy("kova_ahsap", Vector3(1.15, 0, -4.4), 0.3); koy("kurek", Vector3(-1.1, 0, -4.7), 0.0); leke("kir_leke_1", Vector3(0.4, 0.02, 4.0), Vector3(1.8, 0.4, 1.8), Vector3.ZERO, 0.7)

func _ust() -> void:
	var y := 3.0
	saat = koy("duvar_saati", Vector3(-0.9, y + 1.0, -4.70)); hali("kilim_2", Vector3(0.6, y, 2.2), Vector2(0.95, 3.4))
	koy("masa_yuvarlak", Vector3(0.9, y, 4.1), 0.0, true, 0.62); koy("samdan_ahsap", Vector3(0.9, y + 0.63, 4.1)); koy("cerceve_oval", Vector3(-1.40, y + 1.6, 1.8), D)
	# misafir odasi
	_yatak("karyola", Vector3(6.1, y, 3.72), G, Vector3(-0.95, 0, 0)); koy("komodin", Vector3(5.2, y, 4.5), G, true); koy("saat_calar", Vector3(5.2, y + 0.62, 4.5), G); koy("bavul", Vector3(4.2, y, 4.35), 2.9); koy("konsol_cekmeceli", Vector3(3.0, y, 0.42), 0.0, true, 0.9); koy("ayna", Vector3(3.0, y + 1.25, 0.1)); koy("sandalye_beyaz", Vector3(2.05, y, 4.2), 2.2, true); hali("kilim_1", Vector3(4.1, y, 2.5), Vector2(1.7, 2.5)); koy("sepet_genis", Vector3(6.4, y, 0.5))
	# dokuma odasi
	_dolap(Vector3(2.02, y, -4.02), D); koy("cikrik", Vector3(4.5, y, -1.2), 0.8, true); koy("sallanan_sandalye", Vector3(5.5, y, -1.9), -2.2, true); koy("sepet_genis", Vector3(5.0, y, -1.0)); koy("masa_boyali", Vector3(4.4, y, -4.2), 0.0, true, 0.8); koy("raf_buyuk", Vector3(6.45, y, -4.0), B, true); koy("sandik", Vector3(3.2, y, -0.42), 0.0, true); koy("kitap_dizisi", Vector3(6.45, y + 0.82, -4.0), B); koy("sepet_kapakli", Vector3(6.45, y + 1.18, -3.7), B); koy("lamba_gaz", Vector3(4.9, y + 0.77, -4.3))
	# Hasan'in odasi
	_yatak("karyola_cocuk", Vector3(-6.28, y, 3.92), G, Vector3(0.95, 0, 0)); koy("karyola_cocuk", Vector3(-3.9, y, 3.92), G, true); koy("masa_cekmeceli", Vector3(-5.2, y, 0.36), 0.0, true); koy("tabure_boyali", Vector3(-5.2, y, 0.95), 0.2, true, 0.7); koy("oyuncak_at", Vector3(-4.9, y + 0.53, 0.36), 0.5); koy("komodin", Vector3(-5.1, y, 4.5), G, true); hali("kilim_2", Vector3(-5.1, y, 2.7), Vector2(0.8, 2.2)); koy("raf_duvar", Vector3(-3.3, y + 0.9, 0.27)); koy("kitap_dizisi", Vector3(-3.3, y + 1.28, 0.25), 0.0, false, 0.62)
	leke("iz_tirnak", Vector3(-5.5, y + 0.7, 4.79), Vector3(0.7, 0.3, 0.7), Vector3(PI / 2, 0, 0)); leke("iz_tirnak", Vector3(-2.2, y + 1.1, 0.09), Vector3(0.6, 0.3, 0.6), Vector3(PI / 2, 0, 0))
	# hamam / sandik
	koy("soba_varil", Vector3(-6.3, y, -4.3), 0.0, true); koy("tekne_ahsap", Vector3(-4.8, y, -4.2), 0.0, true, 1.3); koy("kova_ahsap", Vector3(-4.0, y, -4.35)); koy("ibrik_cinko", Vector3(-5.5, y, -3.9)); koy("tabure_tornali", Vector3(-3.9, y, -3.5)); koy("ayna", Vector3(-3.2, y + 1.3, -4.78)); koy("sandik", Vector3(-6.4, y, -1.4), D, true); koy("bavul", Vector3(-5.4, y, -0.45), 0.1); koy("kanepe_ahsap", Vector3(-3.4, y, -0.5), G, true, 0.9)
	for p in [[3.05, 4.78, "z", -1], [5.5, 4.78, "z", -1], [-3.05, 4.78, "z", -1], [-5.5, 4.78, "z", -1], [0.0, 4.78, "z", -1], [4.3, -4.78, "z", 1]]: perde(p[0], y + 2.18, p[1], p[2], 1.25, 1.4, p[3])
	for p in [[6.78, 2.5, -1], [-6.78, 2.5, 1]]: perde(p[0], y + 2.18, p[1], "x", 1.25, 1.4, p[2])

func _kiler() -> void:
	var y := -2.8; pano = koy("sigorta_panosu", Vector3(1.24, y + 1.05, -0.6), B); pano_yeri = Vector3(1.15, y + 1.36, -0.6)
	koy("raf_buyuk", Vector3(-2.6, y, 1.5), G, true); koy("raf_buyuk", Vector3(-5.2, y, 1.5), G, true)
	for e in [["comlek", -2.9, 0.82], ["comlek", -5.5, 0.45], ["siseler_1", -2.35, 1.18], ["siseler_2", -2.25, 1.18], ["siseler_4", -2.5, 1.2], ["teneke_pasli", -2.2, 0.82], ["kazan_bakir", -4.8, 0.45], ["gugum", -5.0, 0.82], ["siseler_3", -5.4, 1.18], ["siseler_2", -5.25, 1.18]]: koy(e[0], Vector3(e[1], y + e[2], 1.5), randf() * 6.0, false, 0.85)
	for e in [["fici", Vector3(-7.2, y, 1.4), 0], ["fici", Vector3(-7.3, y, 0.5), 1], ["kasa_2", Vector3(-0.6, y, 1.3), D], ["kasa_1", Vector3(0.7, y, 1.55), G], ["tabure_kaba", Vector3(-3.4, y, -0.2), 0.4], ["benzin_bidonu", Vector3(0.9, y, 0.6), 0.5], ["balta", Vector3(-4.35, y, -1.1), 0.2], ["merdiven_seyyar", Vector3(-0.5, y, -4.4), 0.1]]: koy(e[0], e[1], e[2], e[0] in ["fici", "kasa_1", "kasa_2", "merdiven_seyyar"])
	for i in 3: _odun(Vector3(-2.7 + i * 0.52, y, -4.45), 20, 0.5)
	d.kutu_carp(self, Vector3(-2.2, y + 0.25, -4.45), Vector3(1.6, 0.5, 0.6)); koy("kaya_grup_1", Vector3(0.75, y - 0.2, -3.7), 0.4, true, 0.36)
	# tunel engelleri
	for e in [[Vector3(-12.6, y, -1.0), 0.0], [Vector3(-17.0, y, -5.6), D], [Vector3(-26.5, y, -9.5), 0.0]]:
		var g := Engel.kur(self, e[0], Vector3(0.5, 0.82, 1.66), e[1])
		for k in [["kasa_2", Vector3(0, 0, 0.12), 0.04], ["kasa_1", Vector3(0.0, 0.47, 0.35), 1.5], ["kasa_1", Vector3(0.02, 0.47, -0.42), 1.66]]:
			var n := model(k[0]); g.add_child(n); n.position = k[1]; n.rotation.y = k[2]
		var kir := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(0.14, 0.12, 1.9); kir.mesh = bm; kir.material_override = Malzeme.al("ahsap_kiris"); g.add_child(kir); kir.position = Vector3(0.24, 0.62, 0); kir.rotation = Vector3(0.38, 0.1, 0)
	# tunelde havalandirma deliklerinden sizan soluk ay isigi: yol okunur, kovalamada yon gosterir
	for p in [Vector3(-10.4, -0.65, -1.0), Vector3(-16.7, -0.65, -3.6), Vector3(-21.6, -0.65, -9.5)]:
		var s := SpotLight3D.new(); s.position = p; s.rotation.x = -PI / 2; s.spot_range = 3.6; s.spot_angle = 30.0; s.light_energy = 2.6; s.light_color = Color(0.55, 0.68, 0.95)
		s.shadow_enabled = false; s.light_volumetric_fog_energy = 6.0; s.distance_fade_enabled = true; s.distance_fade_begin = 24.0; add_child(s); d.lambalar.append(s); s.set_meta("e", 2.6)
	koy("fener_ahsap", Vector3(-17.8, y, -1.7), 0.4); koy("kemik", Vector3(-17.7, y, -9.2)) if yol("kemik") != "" else null

func _ahir() -> void:
	for x in [-39.3, -36.7]: for z in [-12.75]: if yol("ahir_bolme") != "": koy("ahir_bolme", Vector3(x, 0, z), D, true)
	for e in [["yemlik", Vector3(-38.0, 0, -13.4), 0.0, 1], ["yemlik", Vector3(-40.7, 0, -5.55), G, 1], ["saman_yigin", Vector3(-41.0, 0, -9.6), 0.0, 1], ["saman_balya", Vector3(-34.0, 0, -13.2), 0.2, 1], ["saman_balya", Vector3(-33.0, 0, -13.0), 1.4, 1], ["saman_balya", Vector3(-33.6, 0.45, -13.1), 0.1, 0], ["zincir", Vector3(-38.0, 2.78, -8.6), 0.0, 0], ["zincir", Vector3(-35.4, 2.78, -7.2), 0.0, 0], ["zincir", Vector3(-40.6, 2.78, -10.4), 0.0, 0], ["merdiven_ahsap", Vector3(-41.6, 0, -7.6), D, 0], ["kurek", Vector3(-32.4, 0, -10.6), B, 0], ["fici", Vector3(-33.0, 0, -5.9), 0.0, 1], ["kova_ahsap", Vector3(-37.4, 0, -11.9), 0.0, 0], ["fener_gemici", Vector3(-38.0, 1.75, -7.28), 0.0, 0], ["tabure_kaba", Vector3(-39.9, 0, -12.4), 0.0, 0]]: if yol(e[0]) != "": koy(e[0], e[1], e[2], e[3] == 1)
	var l := d.lamba(Vector3(-38.0, 1.85, -7.1), 7.0, 1.0, false, Color(1.0, 0.62, 0.32)); l.set_meta("ahir", 1)

func _disari() -> void:
	araba = Node3D.new(); add_child(araba); var ax := 1.4; var az := 51.6; araba.position = Vector3(ax, d.yukseklik(ax, az) - 0.11, az); araba.rotation.y = PI - 0.10
	var am := model("araba"); araba.add_child(am)
	for n: MeshInstance3D in am.find_children("*", "MeshInstance3D", true, false):      # cam kiragisi (araclar/ozel_esya/kiragi.py)
		for i in n.mesh.get_surface_count():
			var cm := n.mesh.surface_get_material(i) as StandardMaterial3D
			if cm and cm.resource_name == "araba_ic_ana": cm = cm.duplicate(); cm.albedo_texture = load("res://dokular/araba_cam/ic_ana.png"); cm.normal_scale = 0.6; n.set_surface_override_material(i, cm); continue      # koltuk kumasi (araclar/ozel_esya/ek_doku.py)
			if cm and cm.resource_name in ["cam", "cam_yan"]: cm = cm.duplicate(); cm.albedo_texture = load("res://dokular/araba_cam/%s.png" % ("on" if cm.resource_name == "cam" else "yan")); n.set_surface_override_material(i, cm)
	d.kutu_carp(araba, Vector3(0, 0.7, 0), Vector3(1.66, 1.4, 4.1), "tas", true)
	araba_goz = Marker3D.new(); araba.add_child(araba_goz); araba_yolcu = Marker3D.new(); araba.add_child(araba_yolcu); araba_arka = Marker3D.new(); araba.add_child(araba_arka); araba_cikis = Marker3D.new(); araba.add_child(araba_cikis)
	# [yer, olcek]: tekerlekler, iki yan boyunca ve tamponlarin altinda biriken kar
	for q in [[Vector3(0.74, 0, 1.34), Vector3(0.85, 0.75, 1.5)], [Vector3(-0.74, 0, 1.30), Vector3(0.85, 0.8, 1.4)], [Vector3(0.74, 0, -1.34), Vector3(0.85, 0.8, 1.5)], [Vector3(-0.74, 0, -1.30), Vector3(0.85, 0.75, 1.5)],
			[Vector3(0.70, 0, 0.05), Vector3(0.80, 1.35, 3.3)], [Vector3(-0.70, 0, -0.05), Vector3(0.80, 1.35, 3.3)], [Vector3(-0.03, 0, 1.90), Vector3(2.0, 1.8, 1.25)], [Vector3(0.03, 0, -1.92), Vector3(2.0, 1.7, 1.25)]]:
		var w := araba.to_global(q[0]); w.y = d.yukseklik(w.x, w.z) - 0.02; _kar_oyma(w, q[1], araba.rotation.y)
	araba_goz.position = Vector3(0.37, 1.17, -0.30); araba_goz.rotation.y = PI; araba_yolcu.position = Vector3(-0.37, 0.46, -0.08); araba_arka.position = Vector3(-0.02, 0.46, -0.86); araba_cikis.position = Vector3(1.35, 0.15, 0.3)
	ayna_goster("gece")
	# fener direkleri ve ip hatti (arka kapi -> ahir)
	var nk: Array[Vector3] = []; var yl := Dunya.ARKA_YOL; var t := 1.5; var top := 0.0
	for i in yl.size() - 1:
		var a: Vector2 = yl[i]; var b: Vector2 = yl[i + 1]; var L := a.distance_to(b)
		while t < top + L: var q := a.lerp(b, (t - top) / L); var yn := (b - a).normalized().orthogonal() * -1.35; var g := q + yn; nk.append(Vector3(g.x, d.yukseklik(g.x, g.y), g.y)); t += 5.4
		top += L
	for p in nk:
		if yol("fener_direk") != "": koy("fener_direk", p, randf() * 6.0); _kar_oyma(p)
		else: blok(p + Vector3.UP * 0.9, Vector3(0.1, 1.8, 0.1), "ahsap_kiris", false); koy("fener_gemici", p + Vector3(0, 1.5, 0.1), 0.0, false, 1.2)
		var l := d.lamba(p + Vector3(0, 1.62, 0.16), 6.5, 1.9, false, Color(1.0, 0.60, 0.28), false); l.light_volumetric_fog_energy = 0.8; fenerler.append(l)
	var im := ImmediateMesh.new(); var ipm := MeshInstance3D.new(); ipm.mesh = im; var mt := StandardMaterial3D.new(); mt.albedo_color = Color(0.32, 0.27, 0.20); mt.roughness = 1.0; mt.cull_mode = BaseMaterial3D.CULL_DISABLED; add_child(ipm); im.surface_begin(Mesh.PRIMITIVE_TRIANGLES, mt)
	for i in nk.size() - 1:
		for k in 12:
			var f := func(u: float) -> Vector3: return nk[i].lerp(nk[i + 1], u) + Vector3.UP * (1.12 - 0.22 * sin(u * PI))
			var p0: Vector3 = f.call(k / 12.0); var p1: Vector3 = f.call((k + 1) / 12.0)
			for ek in [Vector3.UP * 0.011, Vector3(0.011, 0, 0.011)]:
				for v in [p0 - ek, p0 + ek, p1 + ek, p0 - ek, p1 + ek, p1 - ek]: im.surface_set_normal(Vector3.UP); im.surface_add_vertex(v)
	im.surface_end()
	# bahce: kapi, cit, kuyu, mezarlik
	var g0 := d.yukseklik(0, 27); if yol("bahce_kapisi") != "": var bk := koy("bahce_kapisi", Vector3(0, g0, 27)); for ad in ["kanat_sol", "kanat_sag"]: var n := bk.find_child(ad, true, false) as Node3D; if n: n.rotation.y = 1.45 * (1.0 if ad == "kanat_sol" else -1.0)
	for i in range(-9, 10): if absi(i) > 0 and yol("cit") != "": var x := i * 2.0 + signf(i) * 0.6; koy("cit", Vector3(x, d.yukseklik(x, 27) - 0.05, 27), 0.0)
	for s in [-1, 1]: d.kutu_carp(self, Vector3(s * 11.7, 0.5, 27), Vector3(20.0, 2.2, 0.2))
	for i in 11: if yol("cit") != "": for x in [-18.6, 19.0]: var z := 6.0 + i * 2.0; koy("cit", Vector3(x, d.yukseklik(x, z) - 0.05, z), D)
	d.kutu_carp(self, Vector3(19.0, 0.5, 16), Vector3(0.2, 2.2, 22))
	for e in [["kuyu", Vector3(9, 0, 13), 0.4], ["mezar_tasi_1", Vector3(-13.0, 0, 14.5), 0.35], ["mezar_tasi_2", Vector3(-14.6, 0, 15.4), 0.15], ["mezar_tasi_3", Vector3(-11.7, 0, 15.8), 0.5], ["elektrik_diregi", Vector3(5.5, 0, 24.5), 0.2], ["kutuk_karli", Vector3(5.6, 0, 7.9), 0.4], ["kaya_grup_1_karli", Vector3(-9.6, -0.3, 23), 1.0], ["kaya_grup_3_karli", Vector3(12.5, -0.3, 22), 2.0], ["devrik_govde_2_karli", Vector3(-6.2, -0.1, 38), 0.5], ["kaya_grup_2_karli", Vector3(7.5, -0.4, 41), 0.5], ["devrik_govde_karli", Vector3(6.5, 0, 9.3), 0.9]]:
		if yol(e[0]) != "": var p: Vector3 = e[1]; p.y += d.yukseklik(p.x, p.z) - 0.06; koy(e[0], p, e[2], true)
	_orman()

func _orman() -> void:
	## yol kenarlari bos, uzaklastikca siklasan orman
	var rg := RandomNumberGenerator.new(); rg.seed = 22; var tur := {}; var adlar: Array = []
	var dz := DirAccess.open("res://modeller/hazir"); if dz: for a in dz.get_directories(): if (a.begins_with("cam_") or a.begins_with("ladin") or a.begins_with("koknar")) and yol(a) != "": adlar.append(a)
	var ciplak: Array = []; if dz: for a in dz.get_directories(): if a.begins_with("agac_") and yol(a) != "": ciplak.append(a)
	if adlar.is_empty(): print("agac yok"); return
	var yerler: Array[Vector2] = []
	for i in 2600:
		var p := Vector2(rg.randf_range(-62, 36), rg.randf_range(-34, 68)); var u := d.patika_uzak(p.x, p.y)
		if p.x > -21 and p.x < 20.5 and p.y > -7 and p.y < 28.5: continue      # avlu
		if Rect2(-46, -18, 19, 18).has_point(p) or (p.y > 45.5 and p.y < 58): continue
		if u < 3.4 or p.distance_to(Vector2(1.4, 51)) < 6.0: continue
		var sik := 3.0 if u < 14.0 else 3.6
		if yerler.any(func(q): return q.distance_to(p) < sik): continue
		yerler.append(p)
		var ad: String = adlar[rg.randi() % adlar.size()] if ciplak.is_empty() or rg.randf() < 0.82 else ciplak[rg.randi() % ciplak.size()]
		var uz := u > 13.0; var an := ad + ("|1" if uz else "|0")
		if not tur.has(an): tur[an] = []
		var o := rg.randf_range(0.75, 1.3); tur[an].append(Transform3D(Basis(Vector3.UP, rg.randf() * TAU).scaled(Vector3.ONE * o), Vector3(p.x, d.yukseklik(p.x, p.y) - 0.15, p.y)))
		if u < 9.0: d.kutu_carp(self, Vector3(p.x, 1.2, p.y), Vector3(0.45, 3.0, 0.45), "kar", true)
	for an: String in tur:
		var q := an.split("|"); var l := "res://modeller/hazir/%s/%s_lod1.glb" % [q[0], q[0]]; d.coklu(l if q[1] == "1" and ResourceLoader.exists(l) else yol(q[0]), tur[an], q[1] == "0")
	print("[orman] ", yerler.size(), " agac, tur ", tur.size())

func _isiklar() -> void:
	for p in [[Vector3(0.5, 2.05, 2.6), 6.0, 1.15], [Vector3(0.5, 2.05, -2.6), 5.0, 0.6], [Vector3(4.2, 2.05, 2.5), 6.5, 1.5], [Vector3(4.2, 2.05, -2.4), 6.5, 1.35], [Vector3(-4.2, 2.05, 2.5), 6.5, 1.2], [Vector3(-3.9, 2.05, -1.9), 5.5, 0.9], [Vector3(0.6, 4.95, 2.4), 5.5, 0.95], [Vector3(0.6, 4.95, -2.6), 5.0, 0.5], [Vector3(4.2, 4.95, 2.4), 6.0, 1.0], [Vector3(4.2, 4.95, -2.4), 6.0, 0.9], [Vector3(-4.2, 4.95, 2.4), 6.0, 0.7], [Vector3(-4.2, 4.95, -2.4), 5.5, 0.7], [Vector3(-2.6, -0.95, -0.4), 7.0, 1.0], [Vector3(-5.0, 2.1, -4.28), 3.5, 0.4]]: d.lamba(p[0], p[1], p[2])
	soba_isik = d.lamba(Vector3(3.3, 0.55, 1.15), 5.0, 1.1, false, Color(1.0, 0.42, 0.14)); soba_ses = Ses.dongu3("soba_loop", soba, -3.0, 12.0, "Ortam"); gaz_isik = d.lamba(Vector3(0.95, 1.32, 1.6), 7.5, 1.5, false, Color(1.0, 0.63, 0.30)); gaz_isik.visible = false
	var gl := koy("gaz_lambasi", Vector3(-1.14, 0.44, 4.1), 0.0, false, 1.1); gl.name = "GazLambasi"; gaz_isik.position = Vector3(-1.05, 0.85, 4.05)
	sundurma = d.lamba(Vector3(0, 2.2, 6.1), 9.0, 2.2, false, Color(1.0, 0.66, 0.36)); sundurma.visible = false
	soba_ates = GPUParticles3D.new(); soba_ates.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; soba_ates.amount = 14; soba_ates.lifetime = 1.3; var m := ParticleProcessMaterial.new(); m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; m.emission_box_extents = Vector3(0.12, 0.02, 0.05); m.gravity = Vector3(0, 0.5, 0); m.initial_velocity_max = 0.2; m.scale_min = 0.5; m.scale_max = 1.2; soba_ates.process_material = m; var q := QuadMesh.new(); q.size = Vector2(0.008, 0.008); var mt := StandardMaterial3D.new(); mt.emission_enabled = true; mt.emission = Color(1, 0.45, 0.1); mt.emission_energy_multiplier = 8.0; mt.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; mt.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mt.albedo_texture = _nokta_doku(); mt.emission_texture = mt.albedo_texture; mt.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY; q.material = mt; soba_ates.draw_pass_1 = q; add_child(soba_ates); soba_ates.position = Vector3(3.3, 0.5, 0.92)

func _nokta_doku() -> GradientTexture2D:
	## yuvarlak, kenari yumusak nokta (kivilcim kare gorunmesin)
	var g := Gradient.new(); g.set_color(0, Color.WHITE); g.set_color(1, Color(1, 1, 1, 0)); var t := GradientTexture2D.new(); t.gradient = g; t.width = 32; t.height = 32; t.fill = GradientTexture2D.FILL_RADIAL; t.fill_from = Vector2(0.5, 0.5); t.fill_to = Vector2(1.0, 0.5); return t

func _kar_oyma(p: Vector3, olcek := Vector3.ONE, yaw := p.x * 2.7) -> void:
	## direk dibine zeminle ayni malzemeden kar yigini
	if _oyma == null:
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); const N := 28; const H := 9
		for j in H + 1:
			for i in N:
				var a := TAU * i / N; var r := float(j) / H; var en := 0.62 * (1.0 + 0.16 * sin(a * 3.0 + 0.6) + 0.08 * sin(a * 5.0)); st.set_color(Color.BLACK); st.set_uv(Vector2(cos(a), sin(a)) * r)
				st.add_vertex(Vector3(cos(a) * r * en, 0.17 * pow(cos(r * PI / 2.0), 1.4) - 0.05 * r, sin(a) * r * en))
		for j in H:
			for i in N:
				var k := j * N + i; var k2 := j * N + (i + 1) % N
				for q in [k, k + N, k2 + N, k, k2 + N, k2]: st.add_index(q)
		st.generate_normals(); st.generate_tangents(); _oyma = st.commit()
	var m := MeshInstance3D.new(); m.mesh = _oyma; m.material_override = (d.get_node("Arazi") as MeshInstance3D).material_override; add_child(m); m.position = p; m.rotation.y = yaw; m.scale = olcek; m.visibility_range_end = 60.0

var _oyma: ArrayMesh
func _process(_dt: float) -> void:
	var t := Time.get_ticks_msec() * 0.001
	for l in [soba_isik, gaz_isik]: if l and l.visible: l.light_energy = l.get_meta("e") * (0.82 + 0.12 * sin(t * 9.0 + l.position.x) + 0.10 * sin(t * 23.7) * sin(t * 3.1))
	if teyp_calisiyor and teyp: for ad in ["makara_1", "makara_2"]: var n := teyp.find_child(ad, true, false) as Node3D; if n: n.rotate_y(-0.03)

# ------------------------------------------------------------------ hikayeye bagli, her baslangicta yeniden kurulan kisim
func h() -> Hikaye: return Oyun.hikaye
func im(ad: String) -> void: h()._im[ad] = 1

func not_koy(p: Vector3, ad: String, yaw := 0.0) -> void:
	var n := koy("mektup", p, yaw, false, 1.0, dinamik); var v: Array = Notlar.N[ad]; n.name = "Not_" + ad
	Etkilesim.kur(dinamik, p + Vector3.UP * 0.03, Vector3(0.24, 0.10, 0.28), "Oku", func(_o): Oyun.arayuz.oku(v[0], v[1], v[2]))

func esya_koy(ad: String, mdl: String, p: Vector3, r: Vector3, yazi: String, b := Vector3(0.2, 0.2, 0.2), sonra := Callable()) -> Etkilesim:
	if Oyun.var_mi(ad): return null
	var n := koy(mdl, p, 0.0, false, 1.0, dinamik); n.rotation = r
	var e := Etkilesim.kur(dinamik, p, b, yazi, Callable())
	e.islem = func(_o): Oyun.al(ad); Ses.cal("anahtar_al" if ad.begins_with("anahtar") else "nesne_al", -4.0); n.queue_free(); e.queue_free(); if sonra.is_valid(): sonra.call()
	return e

func sise_koy(p: Vector3) -> void:
	var s := Sise.new(); dinamik.add_child(s); s.position = p + Vector3.UP * 0.13; s.reset_physics_interpolation(); s.sleeping = true

func dinamik_kur(n: int) -> void:
	if is_instance_valid(dinamik): dinamik.free()
	for g in get_children(): if g is Engel: g.onar()
	get_tree().call_group("enkaz", "queue_free")
	# yarida kalan kaset cizirtisi, araba radyosu ve gosterge isigi
	for c in teyp_dugum.get_children() + araba_goz.get_children(): c.free()
	dinamik = Node3D.new(); add_child(dinamik); _e_tasma = null; _e_soba = null; _e_gozet = null; _e_yan = null; teyp_calisiyor = false
	soba_yak(n < 7); lamba_yak(n >= 8); sundurma_isigi(false); araba_kapisi(false); if is_instance_valid(_kucak): _kucak.queue_free()
	for l in fenerler: l.visible = true
	_cam(n < 4)
	# notlar
	not_koy(Vector3(4.55, 0.805, -2.45), "muhtar", 0.4); not_koy(Vector3(-5.25, 0.63, 4.62), "sandik", 2.9); not_koy(Vector3(2.2, 1.075, -4.3), "nine_defter", 0.2); not_koy(Vector3(4.2, 3.775, -4.1), "tutanak", 0.3); not_koy(Vector3(5.05, 3.625, 4.42), "karayollari", 3.0); not_koy(Vector3(-5.35, 3.535, 0.38), "hasan_defter", 0.2); not_koy(Vector3(3.7, 3.775, -4.2), "nermin", -0.2)
	_resim(Vector3(3.95, 0.028, 2.0), "elif_resmi", Vector2(0.42, 0.30), 0.5, "Elif'in resmi", "Resme bak", func(): im("resim"); if h().bir("resim_ses"): h().de("b1_04"))
	_duvar_resmi(Vector3(3.2, 4.5, -4.785), "takvim_1961", Vector2(0.26, 0.36), "Takvim yaprağı")
	var cay := Etkilesim.kur(dinamik, Vector3(4.5, 0.65, 2.9), Vector3(0.5, 0.28, 0.5), "Çay bardağına dokun", func(_o): im("cay"); h().de("b1_03"), 0.0, true); cay.aktif = n <= 1
	# mutfaktaki anahtar
	if n <= 1: esya_koy("anahtar_kiler", "anahtar_1", Vector3(1.62, 1.45, -3.35), Vector3(0, PI / 2, -PI / 2), "Kiler anahtarını al", Vector3(0.22, 0.3, 0.3))
	# sigorta panosu
	_pano(n)
	# saat
	Etkilesim.kur(dinamik, Vector3(-0.9, 4.5, -4.6), Vector3(0.5, 1.1, 0.3), "Saate bak", func(_o): im("saat"); if h().bir("saat_ses"): h().de("b2_04"))
	_sandik_kur(n); _teyp_kur()
	if n <= 5: _e_tasma = esya_koy("anahtar_hasan", "tasma", Vector3(-38.0, 1.32, -7.27), Vector3(PI / 2, 0, 0), "Tasmayı al", Vector3(0.35, 0.4, 0.3)); if _e_tasma: _e_tasma.aktif = false
	if n <= 6: esya_koy("kaset_3", "kaset", Vector3(-6.0, 3.02, 3.55), Vector3(0, 0.6, 0), "Kaseti al", Vector3(0.5, 0.25, 0.5))
	for p in [Vector3(3.95, 0.80, -2.1), Vector3(-2.0, -1.6, 1.4), Vector3(1.05, 3.63, 4.0), Vector3(-5.45, 0.82, -3.1), Vector3(5.0, 3.77, -4.0), Vector3(-0.9, 0.44, 4.35), Vector3(-6.3, 3.0, -3.6)]: sise_koy(p)
	if n <= 1:      # iceri giren ciplak ayak izleri
		var pz := 21.0; var i := 0
		while pz > -1.0:
			var x := (0.0 if pz > 5 else 0.3) + (0.13 if i % 2 else -0.13) + sin(pz * 0.5) * 0.12; var yy := d.yukseklik(x, pz) if pz > 6.6 else (0.0 if pz < 5.2 else -0.12)
			var k := leke("iz_ayak" + ("_kar" if pz > 6.6 else "") + ("" if i % 2 else "_sol"), Vector3(x, yy, pz), Vector3(0.40, 0.5, 0.40), Vector3(0, randf_range(-0.12, 0.12), 0), 0.95 if pz > 5 else lerpf(0.85, 0.15, (5.0 - pz) / 6.0)); if k: k.get_parent().remove_child(k); dinamik.add_child(k)
			pz -= 0.86; i += 1

func _resim(p: Vector3, dosya: String, b: Vector2, yaw: float, baslik: String, yazi: String, sonra := Callable()) -> void:
	var y := "res://dokular/hikaye/%s.png" % dosya; if not ResourceLoader.exists(y): print("resim yok ", dosya)
	var m := MeshInstance3D.new(); var q := PlaneMesh.new(); q.size = b; m.mesh = q; var mt := StandardMaterial3D.new(); if ResourceLoader.exists(y): mt.albedo_texture = load(y)
	mt.roughness = 0.9; mt.albedo_color = Color(0.46, 0.45, 0.43); m.material_override = mt; dinamik.add_child(m); m.position = p; m.rotation.y = yaw      # acik kagit fener altinda yanmasin
	Etkilesim.kur(dinamik, p + Vector3.UP * 0.05, Vector3(b.x + 0.1, 0.16, b.y + 0.1), yazi, func(_o): await Oyun.arayuz.oku(baslik, "", "el", y); if sonra.is_valid(): sonra.call())

func _duvar_resmi(p: Vector3, dosya: String, b: Vector2, baslik: String) -> void:
	var y := "res://dokular/hikaye/%s.png" % dosya; var m := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = b; m.mesh = q; var mt := StandardMaterial3D.new(); if ResourceLoader.exists(y): mt.albedo_texture = load(y)
	mt.roughness = 0.9; m.material_override = mt; dinamik.add_child(m); m.position = p
	Etkilesim.kur(dinamik, p, Vector3(b.x + 0.1, b.y + 0.1, 0.12), "Bak", func(_o): Oyun.arayuz.oku(baslik, "", "el", y))

# --- pano: sigorta tak, salteri kaldir
const SALTER_INIK := 1.75      # kolun modeldeki durusu "yukari" (acik); inik hali x'te +100 derece
func _pano(n: int) -> void:
	var kp := pano.find_child("kapak", true, false) as Node3D; if kp: kp.rotation.y = -1.9 if n > 1 else 0.0
	var sl := pano.find_child("salter", true, false) as Node3D; if sl: sl.rotation.x = SALTER_INIK if n <= 1 else 0.0
	if n > 1: return
	if not Oyun.var_mi("sigorta"): esya_koy("sigorta", "sigorta", Vector3(-2.85, -2.8 + 1.19, 1.32), Vector3(0, 0, PI / 2), "Yedek sigortayı al", Vector3(0.25, 0.22, 0.3), func(): if Oyun.gorev == "Raflarda yedek sigorta ara": Oyun.gorev_ver("Sigortayı panoya tak"))
	_e_sigorta = Etkilesim.kur(dinamik, pano_yeri, Vector3(0.25, 0.7, 0.55), "Panoyu aç", _pano_adim)

func _pano_adim(_o: Oyuncu) -> void:
	if h().bir("pano_acildi"):
		var kp := pano.find_child("kapak", true, false) as Node3D; Ses.cal3("dolap_ac", pano_yeri, -2.0, 12.0, 1.3); if kp: create_tween().tween_property(kp, "rotation:y", -1.9, 0.6).set_trans(Tween.TRANS_SINE)
		_e_sigorta.metin = "Sigortayı değiştir"; if not Oyun.var_mi("sigorta"): h().de("b1_14"); Oyun.gorev_ver("Raflarda yedek sigorta ara")
	elif _e_sigorta.metin == "Sigortayı değiştir":
		if not Oyun.var_mi("sigorta"): Oyun.arayuz.dusun("Önce sağlam bir sigorta bulmalıyım."); return
		Ses.cal3("sigorta_tak", pano_yeri, 0.0); Oyun.birak("sigorta"); _e_sigorta.metin = "Şalteri kaldır"; _e_sigorta.basili = 0.8
	else: _salter_kaldir(); _e_sigorta.queue_free(); im("salter")

func _salter_kaldir() -> void:
	var sl := pano.find_child("salter", true, false) as Node3D; if sl: create_tween().tween_property(sl, "rotation:x", 0.0, 0.12)
func pano_hazir() -> void:
	var sl := pano.find_child("salter", true, false) as Node3D; if sl: sl.rotation.x = SALTER_INIK
	_e_salter = Etkilesim.kur(dinamik, pano_yeri, Vector3(0.25, 0.7, 0.55), "Şalteri kaldır", func(_o): _salter_kaldir(); im("salter2"); _e_salter.queue_free(), 0.9)

# --- sifreli sandik
func _sandik_kur(n: int) -> void:
	if Oyun.bayrak.get("sandik_acik", false): n = maxi(n, 4); im("sandik_acik")
	var kp := sandik.find_child("kapak", true, false) as Node3D; if kp: kp.rotation.x = 0.0 if n < 4 else -1.35
	_hane = [0, 0, 0, 0] if n < 4 else [0, 3, 2, 0]; for i in 4: _hane_y[i] = float(_hane[i]); var hn := sandik.find_child("hane_%d" % (i + 1), true, false) as Node3D; if hn: hn.rotation.x = _hane[i] * TAU / 10.0
	if n < 4: Etkilesim.kur(dinamik, sandik.position + Vector3(0, 0.45, 0.25), Vector3(1.1, 0.5, 0.35), "Kilidi incele", sifre).name = "SandikE"
	else: _sandik_ici()

func _sandik_ici() -> void:
	if not Oyun.var_mi("anahtar_ahir") and Oyun.bolum < 5: esya_koy("anahtar_ahir", "anahtar_2", sandik.position + Vector3(0.28, 0.38, 0.0), Vector3(0, 0.6, 0), "Ahır anahtarını al", Vector3(0.3, 0.3, 0.3))
	if not Oyun.var_mi("kaset_2"): esya_koy("kaset_2", "kaset", sandik.position + Vector3(-0.32, 0.38, 0.02), Vector3(0, 0.2, 0), "Kaseti al", Vector3(0.26, 0.3, 0.3))
	_resim(sandik.position + Vector3(-0.02, 0.38, 0.02), "foto_kardesler", Vector2(0.20, 0.14), 0.1, "Kardeşler, 1961", "Fotoğrafa bak", func(): if h().bir("foto_ses"): h().de("b2_06"))

func sifre(o: Oyuncu) -> void:
	if Oyun.yaratik.durum == Yaratik.D.KOVALA: Oyun.arayuz.dusun("Şimdi olmaz!"); return
	if h().bir("sandik_ses"): h().de("b2_02")
	var kl := sandik.find_child("kilit", true, false) as Node3D; var hd: Array = []; for i in 4: hd.append(sandik.find_child("hane_%d" % (i + 1), true, false))
	var m: Vector3 = (hd[1].global_position + hd[2].global_position) / 2.0; var eski := o.global_position; var eb := o.bakis; o.durum = Oyuncu.Durum.SAHNE; o._sekil.disabled = true; var hp := m + Vector3(0, 0.10, 0.34)
	var t := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS); t.tween_method(func(k: float): var s := smoothstep(0, 1, k); o.global_position = eski.lerp(hp - Vector3.UP * Oyuncu.GOZ, s); o.bakis = Vector2(lerp_angle(eb.x, 0.0, s), lerpf(eb.y, -0.29, s)); o._goz = Oyuncu.GOZ, 0.0, 1.0, 0.6); await t.finished
	o.bakis_serbest = false; Oyun.arayuz.ogret("A D: hane seç     W S: çevir     E: bırak", 4.0); var sec := 0; var isik := OmniLight3D.new(); add_child(isik); isik.omni_range = 0.5; isik.light_energy = 0.35; isik.light_color = Color(1, 0.85, 0.6); var acildi := false; kl = kl
	while true:
		await get_tree().physics_frame
		isik.global_position = isik.global_position.lerp(hd[sec].global_position + Vector3(0, 0.05, 0.12), 0.3)
		for i in 4: _hane_y[i] = lerpf(_hane_y[i], float(_hane[i]) if absf(_hane_y[i] - _hane[i]) < 5.0 else _hane_y[i] + signf(_hane[i] - _hane_y[i]), 0.25); hd[i].rotation.x = _hane_y[i] * TAU / 10.0
		if Oyun.otomatik: _hane = [0, 3, 2, 0]
		var yn := int(Input.is_action_just_pressed("ileri")) - int(Input.is_action_just_pressed("geri"))
		if yn != 0: _hane_y[sec] -= 0.0; _hane[sec] = posmod(_hane[sec] + yn, 10); if absf(_hane_y[sec] - _hane[sec]) > 5.0: _hane_y[sec] += 10.0 * signf(_hane[sec] - _hane_y[sec])
		if yn != 0: Ses.cal("sifre_tik", -4.0, randf_range(0.95, 1.05)); Oyun.ses_cikar(o.global_position, 1.0, "tik")
		if Input.is_action_just_pressed("sag"): sec = mini(sec + 1, 3)
		if Input.is_action_just_pressed("sol"): sec = maxi(sec - 1, 0)
		if _hane == [0, 3, 2, 0]: acildi = true; break
		if Input.is_action_just_pressed("etkiles") or Input.is_action_just_pressed("duraklat") or Oyun.yaratik.durum in [Yaratik.D.KOVALA, Yaratik.D.YAKALA]: break
	if acildi:
		var tt := create_tween().set_parallel(); for i in 4: tt.tween_property(hd[i], "rotation:x", _hane[i] * TAU / 10.0, 0.2)
		await tt.finished; Ses.cal("sifre_acildi", -2.0); if h().bir("sandik_ac_ses"): h().de("b2_05")
		await get_tree().create_timer(0.5).timeout
	Oyun.arayuz.ogret("", 0.0); isik.queue_free(); o.bakis_serbest = true; o.global_position = eski; o.bakis = Vector2(0, -0.5); o._sekil.disabled = false; o._basili_bitti = true
	if o.durum == Oyuncu.Durum.SAHNE and Oyun.yaratik.durum != Yaratik.D.YAKALA: o.durum = Oyuncu.Durum.SERBEST
	if acildi:
		dinamik.get_node("SandikE").queue_free(); Ses.cal3("sandik_ac", sandik.position, 0.0); var kp := sandik.find_child("kapak", true, false) as Node3D; if kp: create_tween().tween_property(kp, "rotation:x", -1.35, 1.3).set_trans(Tween.TRANS_SINE)
		await get_tree().create_timer(1.0).timeout; _sandik_ici(); im("sandik_acik"); Oyun.bayrak["sandik_acik"] = true; Oyun.gorev_ver("Sandıktaki ahır anahtarını al")

# --- teyp
func _teyp_kur() -> void:
	var e := Etkilesim.kur(dinamik, teyp_yeri, Vector3(0.36, 0.24, 0.45), "Kaset 1'i çal", func(_o): _teyp_cal()); e.name = "TeypE"
	if Oyun.bolum >= 3 or h()._im.has("kaset1_bitti"): im("k1")
func _teyp_siradaki() -> int:
	if Oyun.var_mi("kaset_3") and not h()._im.has("kaset3_calisti"): return 3
	if Oyun.var_mi("kaset_2") and not h()._im.has("k2") and not Oyun.bayrak.get("k2", false): return 2
	return 0 if h()._im.has("k1") else 1
func _teyp_cal() -> void:
	if teyp_calisiyor: return
	# kapi calinirken ve kopek sesiyle yaratik giderken hikaye sahnesi akar
	if Oyun.bolum == 3 and not Oyun.yaratik.avda(): Oyun.arayuz.dusun("Şimdi olmaz."); return
	var k := _teyp_siradaki()
	if k == 0: Oyun.arayuz.dusun("Çalacak başka kaset yok."); return
	if k == 1: if Oyun.bolum < 2: Oyun.arayuz.dusun("Elektrik yok. Pili de bitmiş." if not d.elektrik_acik else "Önce Elif."); return
	im("k%d" % k); if k == 2: Oyun.bayrak["k2"] = true
	if k == 3: im("kaset3_calisti")
	for ad in ["tus_cal"]: var n := teyp.find_child(ad, true, false) as Node3D; if n: create_tween().tween_property(n, "position:y", n.position.y - 0.005, 0.08)
	h().kaset(k)
func _physics_process(_dt: float) -> void:
	if not is_instance_valid(dinamik): return
	var e := dinamik.get_node_or_null("TeypE") as Etkilesim
	if e and Oyun.hikaye: var k := _teyp_siradaki(); e.metin = "" if teyp_calisiyor or k == 0 else ["", "Kaset 1'i çal", "Kaset 2'yi çal", "\"Yusuf'a\" yazan kaseti çal"][k]

# --- hikayenin cagirdigi kucuk isler
func soba_yak(a: bool) -> void:
	if soba_isik: soba_isik.visible = a; soba_ates.emitting = a; soba_ses.volume_db = -3.0 if a else -60.0
	var k := soba.find_child("kor", true, false) as Node3D; if k: k.visible = a
func soba_ac(a: bool) -> void:
	if a: _e_soba = Etkilesim.kur(dinamik, Vector3(3.3, 0.5, 0.95), Vector3(0.8, 0.9, 0.5), "Sobaya odun at", func(_o): Ses.cal3("dolap_ac", soba.position, -4.0, 12.0, 1.4); im("soba_yakildi"), 0.8, true)
func lamba_yak(a: bool) -> void: if gaz_isik: gaz_isik.visible = a; var g := get_node_or_null("GazLambasi"); if g: var al := g.find_child("alev", true, false) as Node3D; if al: al.visible = a
func lamba_titret(s: float) -> void:
	var t := 0.0
	while t < s: gaz_isik.visible = randf() < 0.55; await get_tree().create_timer(0.05).timeout; t += 0.05
func sundurma_isigi(a: bool) -> void: if sundurma: sundurma.visible = a
func fener_sondur(p: Vector3) -> void: for l in fenerler: if l.global_position.distance_to(p) < 6.0: l.visible = false
func tasma_ac(a: bool) -> void: if is_instance_valid(_e_tasma): _e_tasma.aktif = a
func gozetleme_ac(a: bool) -> void:
	if a: _e_gozet = Etkilesim.kur(dinamik, Vector3(0.0, 1.5, 4.8), Vector3(0.9, 0.9, 0.3), "Delikten bak", func(_o): im("gozetle"), 0.0, true)
	elif is_instance_valid(_e_gozet): _e_gozet.queue_free()
func _cam(saglam: bool) -> void:
	var c := d.find_child("cam_mutfak", true, false) as Node3D; if c: c.visible = saglam
	if not is_instance_valid(_cam_kar): _cam_kar = d._kar_katmani(260, Vector3(0.45, 0.5, 0.05), 0.010, 0.022, 1.5); var m: ParticleProcessMaterial = _cam_kar.process_material; m.direction = Vector3(0.1, -0.15, 1); m.initial_velocity_min = 1.0; m.initial_velocity_max = 2.4; _cam_kar.position = Vector3(4.3, 1.55, -4.7); var sm := (_cam_kar.draw_pass_1 as QuadMesh).material as ShaderMaterial; var b := Vector3(-900, -900, -900); sm.set_shader_parameter("kutu_min", [b, b, b, b]); sm.set_shader_parameter("kutu_max", [b, b, b, b])
	_cam_kar.emitting = not saglam; _cam_kar.visible = not saglam
func mutfak_cami_kir() -> void: _cam(false)
func elif_yani(k: Kisi, cb: Callable) -> void: _e_yan = Etkilesim.kur(dinamik, k.global_position + Vector3.UP * 0.7, Vector3(0.7, 1.4, 0.7), "Elif'in yanına otur", func(_o): cb.call(), 1.2, true)
func elif_yani_kaldir() -> void: if is_instance_valid(_e_yan): _e_yan.queue_free()
func arabaya_bin_ac(cb: Callable) -> void: Etkilesim.kur(dinamik, araba.position + Vector3(0, 0.9, 0), Vector3(2.4, 1.6, 4.6), "Arabaya bin", func(_o): cb.call(), 0.0, true)
func araba_kapisi(a: bool) -> void:
	if araba == null: return
	var n := araba.find_child("kapi_sol_on", true, false) as Node3D; if n: n.rotation.y = -1.05 if a else 0.0
	_tavan_lambasi(a)

var _tavan_mt: StandardMaterial3D
var _tavan_isik: OmniLight3D
func _tavan_lambasi(a: bool) -> void:
	## kapi acikken arabanin tavan lambasi yanar
	if _tavan_mt == null:
		for m: MeshInstance3D in araba.find_children("*", "MeshInstance3D", true, false):
			for i in m.mesh.get_surface_count():
				var kaynak := m.mesh.surface_get_material(i) as StandardMaterial3D
				if kaynak == null or kaynak.resource_name != "tavan_isik": continue
				if _tavan_mt == null: _tavan_mt = kaynak.duplicate(); _tavan_mt.emission = Color(1.0, 0.86, 0.6); _tavan_mt.emission_energy_multiplier = 2.0
				m.set_surface_override_material(i, _tavan_mt)
		_tavan_isik = OmniLight3D.new(); araba.add_child(_tavan_isik); _tavan_isik.position = Vector3(0, 1.28, -0.2); _tavan_isik.omni_range = 2.6; _tavan_isik.light_energy = 0.7; _tavan_isik.light_color = Color(1.0, 0.84, 0.6)
	if _tavan_mt: _tavan_mt.emission_enabled = a
	_tavan_isik.visible = a
var _ayna: MeshInstance3D
func ayna_goster(ad: String) -> void:
	## ic aynadaki yansima (test/goruntu.gd p_aynacek ile cekildi): gece, gunduz, elif
	if _ayna == null:
		_ayna = MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(0.200, 0.048); _ayna.mesh = q; _ayna.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; araba.add_child(_ayna)
		_ayna.rotation.y = PI - deg_to_rad(9.0); _ayna.position = Vector3(0.02, 1.275, 0.285) + _ayna.basis.z * 0.0215; var mt := StandardMaterial3D.new(); mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; _ayna.material_override = mt
	var m := _ayna.material_override as StandardMaterial3D; m.albedo_texture = load("res://dokular/araba_cam/ayna_%s.png" % ad); m.albedo_color = Color(0.62, 0.64, 0.66)

func kucak(o: Oyuncu, a: bool) -> void:
	if is_instance_valid(_kucak): _kucak.queue_free()
	if not a or not ResourceLoader.exists("res://modeller/karakter/elif.glb"): return
	_kucak = load("res://modeller/karakter/elif.glb").instantiate(); o.salinim.add_child(_kucak); _kucak.position = Vector3(-0.42, -1.38, -0.50); _kucak.rotation.y = -2.4      # basini omza yaslar, sol altta kalir, gorusu kapatmaz
	for n in _kucak.find_children("*_kar", "", true, false): n.visible = false      # yakinda iri cokgen gorunen kar parcalari
	var an := _kucak.find_child("AnimationPlayer", true, false) as AnimationPlayer; if an: for ad in ["kucak-loop", "kucak"]: if an.has_animation(ad): an.play(ad); break
