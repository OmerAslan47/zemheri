extends Node
## Belirli noktalardan goruntu alir: --yer=ad1,ad2  cikti: --cikti=klasor
const YER := {
	"on": [Vector3(0.6, 0.0, 17), 0.0, 0.12, false], "hol": [Vector3(0.7, 0.05, 4.3), 0.0, 0.0, false], "hol_fener": [Vector3(0.7, 0.05, 4.3), 0.0, 0.0, true],
	"soba": [Vector3(2.0, 0.05, 0.7), -2.3, -0.05, false], "soba2": [Vector3(6.3, 0.05, 4.3), 0.85, -0.05, false], "mutfak": [Vector3(2.1, 0.05, -0.6), -0.95, -0.08, false], "nine": [Vector3(-2.1, 0.05, 0.7), 2.3, -0.08, false], "nine2": [Vector3(-6.3, 0.05, 4.3), -0.9, -0.08, false], "sandik": [Vector3(-2.2, 0.05, -0.6), 1.1, -0.05, false],
	"ust": [Vector3(0.7, 3.05, 4.2), 0.0, -0.05, false], "hasan": [Vector3(-2.1, 3.05, 0.7), 2.3, -0.1, false], "misafir": [Vector3(2.0, 3.05, 0.7), -2.3, -0.08, false], "dokuma": [Vector3(2.0, 3.05, -0.7), -0.9, -0.08, false], "ust_sandik": [Vector3(-2.2, 3.05, -4.2), 2.1, -0.08, false],
	"kiler": [Vector3(-6.3, -2.75, -3.8), -2.3, -0.05, true], "kiler2": [Vector3(0.7, -2.75, 1.2), 0.9, 0.0, true], "tunel": [Vector3(-9.0, -2.75, -1.0), 1.57, 0.0, true], "tunel2": [Vector3(-19, -2.75, -9.5), 1.57, 0.0, true], "ahir": [Vector3(-32.8, 0.05, -7.0), 1.35, 0.05, true], "ahir2": [Vector3(-41.0, 0.05, -13.2), -2.2, 0.05, true],
	"arka": [Vector3(0.5, -0.25, -6.5), 0.9, 0.05, true], "arka2": [Vector3(-14, -0.2, -11.6), 1.35, 0.05, true], "patika": [Vector3(0.4, -0.2, 40), 0.1, 0.03, true], "araba": [Vector3(-1.8, -0.2, 46.5), 3.6, -0.05, true], "yan": [Vector3(-16, -0.2, 3), -1.2, 0.05, false], "mezar": [Vector3(-9, -0.2, 11), 0.9, -0.08, true], "kuyu": [Vector3(5, -0.2, 17), -0.7, -0.08, true],
}
func _ready() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	var a: Dictionary = get_parent().arg; var o := Oyun.oyuncu; Oyun.arayuz.karart(0.0, 0.01); Oyun.arayuz._kok.visible = false; o.fener_var = true
	var k: String = a.get("cikti", "user://foto"); DirAccess.make_dir_recursive_absolute(k)
	Oyun.dunya.elektrik(a.get("elektrik", "1") == "1"); Oyun.dunya.firtina = float(a.get("firtina", "0.8")); Oyun.dunya.safak = float(a.get("safak", "0"))
	if a.has("yaratik"): var p: PackedStringArray = a.yaratik.split(","); Oyun.yaratik.ortaya_cik(Vector3(float(p[0]), float(p[1]), float(p[2])), float(p[3])); if p.size() > 4: Oyun.yaratik.oynat(p[4], 0.0)
	for ad: String in (YER.keys() if a.get("yer", "hepsi") == "hepsi" else Array(a.yer.split(","))):
		var y: Array = YER[ad]; o.isinla(y[0], y[1]); o.bakis.y = y[2]; o._goz = Oyuncu.GOZ; o.fener_acik = y[3] if not a.has("fener") else a.fener == "1"; Oyun.dunya._ic = 1.0 if Oyun.dunya.bolge_bul(o.global_position) != "dis" else 0.0; Oyun.dunya._yeralti = 1.0 if y[0].y < -1 else 0.0
		for i in 45: await get_tree().process_frame
		var bas := Time.get_ticks_usec(); for i in 30: await get_tree().process_frame
		var ms := (Time.get_ticks_usec() - bas) / 30000.0
		get_viewport().get_texture().get_image().save_jpg("%s/%s.jpg" % [k, ad], 0.88)
		print("[foto] %s %.1f ms  gpu=%.1f vram=%dMB cizim=%d" % [ad, ms, RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	get_tree().quit()
