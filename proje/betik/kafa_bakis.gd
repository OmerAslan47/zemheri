class_name KafaBakis
extends SkeletonModifier3D
## Animasyonun ustune binerek basi bir noktaya cevirir (oturan Elif: "bak" animasyonu ayakta oynar). Model on yuzu: +Z
var hedef := Vector3.INF
var guc := 0.0
const PAY := {"neck_01": 0.35, "head": 1.0}      # boyun donusun bir kismini alir
const EN_COK := deg_to_rad(68.0)

func _process_modification() -> void:
	if guc <= 0.001 or hedef == Vector3.INF: return
	var sk := get_skeleton(); var yerel := sk.global_transform.affine_inverse() * hedef
	for ad: String in PAY:
		var b := sk.find_bone(ad); if b < 0: continue
		var g := sk.get_bone_global_pose(b); var on := (g.basis * (sk.get_bone_global_rest(b).basis.inverse() * Vector3.BACK)).normalized()
		var yon := (yerel - g.origin).normalized(); var aci := on.angle_to(yon)
		if aci < 0.001: continue
		var q := Quaternion(on.cross(yon).normalized(), minf(aci, EN_COK) * float(PAY[ad]) * guc)
		g.basis = Basis(q) * g.basis; sk.set_bone_global_pose(b, g)
