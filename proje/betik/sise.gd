class_name Sise
extends RigidBody3D
## Alinip firlatilan sise. Kirilinca sesi yaratigi ceker.

var silahli := false
static var _mesh: Mesh

func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	collision_layer = 32; collision_mask = 1 | 16 | 32; mass = 0.4; contact_monitor = true; max_contacts_reported = 2; continuous_cd = true
	var s := CollisionShape3D.new(); var c := CapsuleShape3D.new(); c.radius = 0.038; c.height = 0.25; s.shape = c; add_child(s)
	var m := MeshInstance3D.new(); m.mesh = _govde(); add_child(m)
	body_entered.connect(_carpti)

static func _govde() -> Mesh:
	if _mesh: return _mesh
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); st.set_smooth_group(0)
	var pr := [Vector2(0.0, -0.125), Vector2(0.034, -0.125), Vector2(0.037, -0.118), Vector2(0.037, 0.03), Vector2(0.030, 0.055), Vector2(0.015, 0.082), Vector2(0.0135, 0.115), Vector2(0.0165, 0.117), Vector2(0.0165, 0.125), Vector2(0.010, 0.125)]
	var n := 18
	for i in pr.size() - 1:
		for k in n:
			var a := TAU * k / n; var b := TAU * (k + 1) / n
			var p := func(q: Vector2, t: float) -> Vector3: return Vector3(q.x * cos(t), q.y, q.x * sin(t))
			for v in [p.call(pr[i], a), p.call(pr[i + 1], a), p.call(pr[i + 1], b), p.call(pr[i], a), p.call(pr[i + 1], b), p.call(pr[i], b)]: st.add_vertex(v)
	st.generate_normals(); st.index()
	var mt := StandardMaterial3D.new(); mt.albedo_color = Color(0.10, 0.22, 0.12, 0.78); mt.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mt.roughness = 0.08; mt.metallic_specular = 0.9; mt.cull_mode = BaseMaterial3D.CULL_DISABLED
	st.set_material(mt); _mesh = st.commit()
	return _mesh

func merkez() -> Vector3: return global_position
func etkilesim_bilgi() -> Dictionary: return {} if silahli else ({"metin": "Şişeyi al"} if Oyun.sise < 3 else {"metin": "Üstünde yer yok"})
func etkiles(_o: Oyuncu) -> void:
	if Oyun.sise >= 3: return
	Oyun.sise += 1; Oyun.envanter_degisti.emit(); Ses.cal("nesne_al", -8.0)
	if not Oyun.bayrak.get("sise_ogrendi", false):
		Oyun.bayrak["sise_ogrendi"] = true; Oyun.arayuz.ogret("Sağ tık: nişan al    Sol tık: fırlat", 6.0)
	queue_free()

func _carpti(_b: Node) -> void:
	if not silahli: return
	silahli = false
	var p := global_position
	Ses.cal3("sise_kir", p, 6.0, 45.0); Oyun.ses_cikar(p, 17.0, "sise")
	var k := GPUParticles3D.new(); k.amount = 26; k.one_shot = true; k.explosiveness = 1.0; k.lifetime = 1.1; k.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ParticleProcessMaterial.new(); m.direction = Vector3.UP; m.spread = 80; m.initial_velocity_min = 0.8; m.initial_velocity_max = 3.2; m.scale_min = 0.4; m.scale_max = 1.3; m.angular_velocity_max = 600; m.particle_flag_rotate_y = true
	k.process_material = m; var t := PrismMesh.new(); t.size = Vector3(0.022, 0.03, 0.003); t.material = _govde().surface_get_material(0); k.draw_pass_1 = t
	get_parent().add_child(k); k.global_position = p; k.emitting = true
	get_tree().create_timer(2.0).timeout.connect(k.queue_free)
	queue_free()
