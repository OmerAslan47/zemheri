extends Node
## Hangi goruntu ozelligi kac ms tutuyor: --yer=soba,on  --tam=1 (yalniz toplam olcum)
const FOTO := preload("res://test/foto.gd")

func olc(n := 60) -> Array:
	var rid := get_viewport().get_viewport_rid()
	for i in 20: await get_tree().process_frame
	var bas := Time.get_ticks_usec(); var c := 0.0; var g := 0.0
	for i in n:
		await get_tree().process_frame
		c += RenderingServer.viewport_get_measured_render_time_cpu(rid); g += RenderingServer.viewport_get_measured_render_time_gpu(rid)
	return [(Time.get_ticks_usec() - bas) / 1000.0 / n, c / n, g / n, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)]

func yaz(ad: String) -> void:
	var r := await olc()
	print("[hiz] %-16s kare %5.1f ms  cpu %5.1f  gpu %5.1f  cizim %5d  ucgen %dk" % [ad, r[0], r[1], r[2], r[3], r[4] / 1000])

func _ready() -> void:
	var a: Dictionary = get_parent().arg; var o := Oyun.oyuncu; var d := Oyun.dunya
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); Engine.max_fps = 0
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	Oyun.arayuz.karart(0.0, 0.01); Oyun.arayuz._kok.visible = false; o.fener_var = true
	var e := d.ortam
	for ad: String in String(a.get("yer", "soba,hol,ust,on")).split(","):
		var y: Array = FOTO.YER[ad]; o.isinla(y[0], y[1]); o.bakis.y = y[2]; o.fener_acik = y[3]; d._ic = 1.0 if d.bolge_bul(y[0]) != "dis" else 0.0
		for i in 40: await get_tree().process_frame
		print("[hiz] --- ", ad); await yaz("tam")
		if a.has("tam"): continue
		if a.has("golge"):
			# yaratik odada yururken: hareketli golge yeniden cizilir
			var yk := Oyun.yaratik; yk.saldirabilir = false; var bas: Vector3 = o.global_position + o.ileri() * 2.5
			yk.ortaya_cik(Vector3(bas.x, o.global_position.y, bas.z), 0.0); yk.sahne_hiz = 0.8; yk.sahne_hedef = yk.global_position + Vector3(0.6, 0, -1.6); await yaz("yaratik yururken")
			yk.gizle(); await yaz("yine sabit")
			Oyun.dunya.yer.set_process(false); await yaz("yerlesim durdu")
			get_viewport().set_positional_shadow_atlas_quadrant_subdiv(0, Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_16); await yaz("hepsi 16")
			Oyun.dunya.yer.set_process(true); Ayar.uygula(); continue
		e.ssil_enabled = false; await yaz("ssil yok"); e.ssil_enabled = true
		e.ssao_enabled = false; await yaz("ssao yok"); e.ssao_enabled = true
		e.volumetric_fog_enabled = false; await yaz("hacim sisi yok"); e.volumetric_fog_enabled = true
	get_tree().quit()
