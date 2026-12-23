extends Node
## tek bir yuruyusu dener: --a=x,y,z --b=x,y,z
func _ready() -> void:
	var p: Node = load("res://test/pilot.gd").new(); p.set_script(load("res://test/pilot.gd")); p.o = Oyun.oyuncu; p.y = Oyun.yaratik; p.d = Oyun.dunya
	p.set_process(false); Oyun.otomatik = true; Oyun.hikaye.free(); p.set_meta("elle", 1); add_child(p)
	var v := func(s: String) -> Vector3: var l := s.split_floats(","); return Vector3(l[0], l[1], l[2])
	var arg: Dictionary = get_parent().arg; var o := Oyun.oyuncu; Oyun.arayuz.oyunda = true
	for k: Kapi in Oyun.dunya.kapilar: k.kilit = ""; k.kapali_mesaj = ""; k.surgulu = false
	for i in 100: await get_tree().physics_frame
	o.kontrol = true; o.isinla(v.call(arg.a), 0.0); await get_tree().create_timer(0.3).timeout
	print("[kuru] ", await p.yuru(v.call(arg.b), arg.has("kos")), " ", o.global_position); get_tree().quit()
