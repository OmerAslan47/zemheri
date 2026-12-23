class_name Engel
extends StaticBody3D
## Oyuncunun atladigi, yaratigin parcalayip gectigi engel
var boyut := Vector3.ONE
var parcalandi := false
static func kur(ebeveyn: Node3D, p: Vector3, b: Vector3, donme := 0.0) -> Engel:
	var e := Engel.new(); e.collision_layer = 64; e.collision_mask = 0; e.boyut = b; e.set_meta("tip", "ahsap")
	var s := CollisionShape3D.new(); var k := BoxShape3D.new(); k.size = b; s.shape = k; s.position.y = b.y / 2; e.add_child(s)
	ebeveyn.add_child(e); e.position = p; e.rotation.y = donme; return e
func _physics_process(_dt: float) -> void:
	var y: Yaratik = Oyun.yaratik
	if parcalandi or not is_instance_valid(y) or not y.etkin(): return
	var q := global_transform.affine_inverse() * y.global_position
	if absf(q.x) < boyut.x / 2 + 0.5 and absf(q.z) < boyut.z / 2 + 0.75 and absf(q.y) < 1.2: parcala(y.ileri())
func onar() -> void:      # bolum yeniden kurulurken engel yerine gelir
	parcalandi = false; collision_layer = 64
	for c in get_children(): if c is Node3D: c.visible = true
func parcala(yon: Vector3) -> void:
	parcalandi = true; Ses.cal3("kapi_kirilma", global_position, 5.0, 60.0); collision_layer = 0
	for c in get_children(): if c is Node3D and not c is CollisionShape3D: c.visible = false
	for i in 14:
		var r := RigidBody3D.new(); r.collision_layer = 0; r.collision_mask = 1; r.mass = 1.2; var u := Vector3(randf_range(0.25, 0.8), randf_range(0.02, 0.03), randf_range(0.07, 0.13))
		var m := MeshInstance3D.new(); var b := BoxMesh.new(); b.size = u; m.mesh = b; m.material_override = Malzeme.al("kapi_ahsap"); r.add_child(m); var s := CollisionShape3D.new(); var k := BoxShape3D.new(); k.size = u; s.shape = k; r.add_child(s)
		r.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; r.add_to_group("enkaz")
		get_parent().add_child(r); r.global_position = global_position + Vector3(randf_range(-0.5, 0.5), randf_range(0.2, boyut.y), randf_range(-0.3, 0.3)); r.rotation = Vector3(randf(), randf() * 6.0, randf()); r.reset_physics_interpolation(); r.linear_velocity = yon * randf_range(2.0, 5.5) + Vector3(randf_range(-1.5, 1.5), randf_range(1.0, 3.5), randf_range(-1.5, 1.5)); r.angular_velocity = Vector3(randf_range(-8, 8), randf_range(-8, 8), randf_range(-8, 8))
		get_tree().create_timer(9.0).timeout.connect(r.queue_free)
