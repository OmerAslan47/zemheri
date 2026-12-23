extends Node
## Karakter animasyonlarinin kaymadan yurudugu hizi olcer: yere basan ayagin geriye gidis hizi.
func _ready() -> void:
	for ad: String in ["yaratik", "elif", "karabas", "eller"]:
		var yol := "res://modeller/karakter/%s.glb" % ad
		if not ResourceLoader.exists(yol): continue
		var m: Node3D = load(yol).instantiate(); add_child(m)
		var an := m.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var sk := m.find_child("Skeleton3D", true, false) as Skeleton3D
		var kemik := []
		if sk:
			for i in sk.get_bone_count(): kemik.append(sk.get_bone_name(i))
		print("[olc] ", ad, " animasyon: ", an.get_animation_list() if an else [], "  kemik sayisi: ", kemik.size())
		var ayak := kemik.filter(func(k: String): var s := k.to_lower(); return s.begins_with("foot") or s.contains("ayak") or s.contains("paw") or s.contains("pati") or s.begins_with("toe"))
		print("[olc] ", ad, " ayak kemikleri: ", ayak)
		var kutu := AABB()
		for n: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false): kutu = n.get_aabb() if kutu.size == Vector3.ZERO else kutu.merge(n.get_aabb())
		print("[olc] ", ad, " boyut: ", kutu.size.snappedf(0.01))
		if an == null or sk == null: m.queue_free(); continue
		for a: String in an.get_animation_list():
			if not (a.contains("yuru") or a.contains("kos") or a.contains("walk") or a.contains("run")): continue
			var boy := an.get_animation(a).length; an.play(a); var n := 90; var hizlar := []
			for f in ayak:
				var b := sk.find_bone(f); var p: Array[Vector3] = []
				for i in n:
					an.seek(boy * i / n, true); sk.force_update_all_bone_transforms()
					p.append(sk.global_transform * sk.get_bone_global_pose(b).origin)
				var alt := 99.0; for q in p: alt = minf(alt, q.y)
				var top := 0.0; var say := 0
				for i in n:
					var v := (p[(i + 1) % n] - p[i]) / (boy / n)
					if p[i].y < alt + 0.035 and v.z < -0.05: top += -v.z; say += 1
				if say > 3: hizlar.append(snappedf(top / say, 0.01))
			print("[olc] ", ad, " ", a, " sure=", snappedf(boy, 0.01), " sn  basan ayak hizlari=", hizlar)
		m.queue_free()
	get_tree().quit()
