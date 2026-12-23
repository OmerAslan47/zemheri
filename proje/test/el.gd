extends Node
## Birinci sahis ellerin her animasyonundan goruntu. --cikti=klasor
var k := ""

func foto(ad: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_jpg("%s/%s.jpg" % [k, ad], 0.85)
func bekle(s: float) -> void: await get_tree().create_timer(s).timeout

func _ready() -> void:
	var a: Dictionary = get_parent().arg; var o := Oyun.oyuncu
	k = a.get("cikti", "user://el"); DirAccess.make_dir_recursive_absolute(k)
	Oyun.arayuz.karart(0.0, 0.01); Oyun.arayuz.oyunda = true; o.fener_var = true; o.fener_acik = true; o.kontrol = true; o.durum = Oyuncu.Durum.SERBEST
	Oyun.dunya.elektrik(true); o.isinla(Vector3(0.7, 0.05, 4.3), 0.0)
	print("[el] eller: ", o.eller != null)
	await bekle(1.5); await foto("bekle")
	Input.action_press("ileri"); await bekle(0.7); await foto("yuru"); Input.action_release("ileri")
	o.isinla(Vector3(0.7, 0.05, 4.3), 0.0); Input.action_press("ileri"); Input.action_press("kos"); await bekle(0.6); await foto("kos"); Input.action_release("ileri"); Input.action_release("kos")
	o.isinla(Vector3(0.7, 0.05, 4.3), 0.0); await bekle(0.8)
	o.eller.oynat("uzan", 0.1); await bekle(0.45); await foto("uzan"); await bekle(1.2)
	o.eller.telsiz(3.0); await bekle(1.2); await foto("telsiz"); await bekle(2.6)
	o.eller.oynat("firlat", 0.05); await bekle(0.5); await foto("firlat"); await bekle(1.0)
	o.isinla(Vector3(1.0, 0.05, 2.0), -PI / 2); await bekle(1.0); await foto("duvar_dibi")
	o.fener_acik = false; await bekle(0.8); await foto("fener_kapali")
	Oyun.dunya.elektrik(false); o.fener_acik = true; o.isinla(Vector3(-2.6, 0.05, -2.0), 1.4); await bekle(0.8); await foto("karanlik")
	get_tree().quit()
