class_name Malzeme
## Malzeme adi -> PBR malzeme. GLB icindeki adlar burada gercek dokularla degistirilir.

static var hiz_yuru := 0.8     # yaratik animasyonlarinin kaymadigi hizlar (m/sn), test/olc.gd ile olculdu
static var hiz_kos := 5.13
static var _on := {}

# ad: [doku klasoru, bir doku kac metre, renk carpani, puruz carpani, normal gucu]
const TABLO := {
	"zemin_tahta": ["zemin_tahta", 2.0, Color(0.72, 0.66, 0.60), 0.95, 1.0],
	"zemin_tahta_koyu": ["zemin_tahta_koyu", 2.0, Color(0.70, 0.66, 0.62), 1.0, 1.0],
	"duvar_siva": ["duvar_siva", 2.2, Color(0.80, 0.76, 0.68), 1.0, 1.0],
	"duvar_siva_yesil": ["duvar_siva_yesil", 2.2, Color(0.82, 0.84, 0.80), 1.0, 1.0],
	"duvar_ahsap": ["duvar_ahsap", 2.0, Color(0.62, 0.56, 0.50), 1.0, 1.0],
	"lambri": ["lambri", 1.6, Color(0.66, 0.62, 0.56), 1.0, 0.8],
	"tas_duvar": ["tas_duvar", 2.0, Color(0.68, 0.68, 0.70), 1.0, 1.2],
	"tas_zemin": ["tas_zemin", 2.0, Color(0.60, 0.60, 0.62), 0.85, 1.1],
	"toprak_zemin": ["toprak_zemin", 2.0, Color(0.55, 0.50, 0.46), 1.0, 1.0],
	"saman": ["saman", 1.8, Color(0.62, 0.56, 0.46), 1.0, 1.0],
	"kar": ["kar", 2.5, Color(0.92, 0.95, 1.0), 1.0, 1.0],
	"ahsap_kiris": ["ahsap_kiris", 1.4, Color(0.50, 0.43, 0.37), 1.0, 1.0],
	"pencere_ahsap": ["ahsap_kiris", 1.2, Color(0.85, 0.80, 0.72), 1.0, 0.8],
	"kapi_ahsap": ["kapi_ahsap", 1.5, Color(0.62, 0.55, 0.48), 0.95, 1.0],
	"tavan_tahta": ["tavan_tahta", 2.0, Color(0.52, 0.46, 0.41), 1.0, 0.9],
	"metal_pasli": ["metal_pasli", 0.8, Color(0.45, 0.42, 0.40), 0.9, 1.0],
	"mutfak_karo": ["mutfak_karo", 1.6, Color(0.66, 0.64, 0.60), 0.9, 1.0],
	"cati": ["cati", 2.0, Color(0.55, 0.52, 0.50), 1.0, 1.0],
	"kilim_1": ["kilim_1", 0.0, Color(0.85, 0.82, 0.80), 1.0, 1.0],
	"kilim_2": ["kilim_2", 0.0, Color(0.85, 0.82, 0.80), 1.0, 1.0],
	"perde": ["perde", 1.0, Color(0.70, 0.66, 0.60), 1.0, 0.8],
}

static func doku(klasor: String, ad: String) -> Texture2D:
	for u in ["jpg", "png"]:
		var y := "res://dokular/%s/%s.%s" % [klasor, ad, u]
		if ResourceLoader.exists(y): return load(y)
	return null

static func al(ad: String) -> Material:
	if _on.has(ad): return _on[ad]
	var m := StandardMaterial3D.new(); m.resource_name = ad
	if ad == "siyah": m.albedo_color = Color(0.005, 0.005, 0.005)
	elif ad == "cam_buzlu": m = _cam()
	elif TABLO.has(ad):
		var t: Array = TABLO[ad]
		m.albedo_color = t[2]; m.albedo_texture = doku(t[0], "renk"); m.vertex_color_use_as_albedo = true
		var n := doku(t[0], "normal")
		if n: m.normal_enabled = true; m.normal_texture = n; m.normal_scale = t[4]
		var a := doku(t[0], "arm")
		if a:
			m.ao_enabled = true; m.ao_texture = a; m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED; m.ao_light_affect = 0.35
			m.roughness_texture = a; m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN; m.roughness = t[3]
			m.metallic_texture = a; m.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE; m.metallic = 1.0
		if t[1] > 0.0: m.uv1_scale = Vector3.ONE / t[1]
		if ad == "kar": m.subsurf_scatter_enabled = true; m.subsurf_scatter_strength = 0.12; m.vertex_color_use_as_albedo = false
		if ad in ["tas_duvar", "duvar_siva", "duvar_siva_yesil", "zemin_tahta", "lambri"]:     # tekrar eden dokuyu kiran ikinci katman
			m.detail_enabled = false
	else: return null
	_on[ad] = m
	return m

static func _cam() -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.resource_name = "cam_buzlu"
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_texture = doku("cam_buzlu", "renk"); m.albedo_color = Color(0.62, 0.72, 0.85, 0.93)
	var n := doku("cam_buzlu", "normal")
	if n: m.normal_enabled = true; m.normal_texture = n
	m.roughness = 0.35; m.metallic_specular = 0.7; m.emission_enabled = true; m.emission = Color(0.10, 0.16, 0.26); m.emission_energy_multiplier = 0.22
	return m

static func uygula(kok: Node) -> void:
	for n: MeshInstance3D in kok.find_children("*", "MeshInstance3D", true, false):
		for i in n.mesh.get_surface_count():
			var m := n.mesh.surface_get_material(i)
			if m == null: continue
			var y := al(m.resource_name)
			if y: n.set_surface_override_material(i, y)

static func karakter(_kok: Node, _ad: String) -> void: pass
