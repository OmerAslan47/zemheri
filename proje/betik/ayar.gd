extends Node
## Ayarlar, tus atamalari ve goruntu kalitesi.

signal degisti

const YOL := "user://ayarlar.cfg"
var deger := {
	"fare": 0.5, "ters_y": false, "fov": 74.0, "sallanma": 1.0, "altyazi": true, "parlaklik": 1.0,
	"ses_genel": 1.0, "ses_muzik": 0.9, "ses_efekt": 1.0, "ses_konusma": 1.0,
	"kalite": 2, "tam_ekran": true, "vsync": true,
}

const TUSLAR := {
	"ileri": [KEY_W, KEY_UP], "geri": [KEY_S, KEY_DOWN], "sol": [KEY_A, KEY_LEFT], "sag": [KEY_D, KEY_RIGHT],
	"kos": [KEY_SHIFT], "comel": [KEY_CTRL, KEY_C], "etkiles": [KEY_E], "fener": [KEY_F], "dinle": [KEY_Q],
	"zipla": [KEY_SPACE], "duraklat": [KEY_ESCAPE], "gunluk": [KEY_TAB], "gec": [KEY_ENTER],
	"s1": [KEY_1, KEY_KP_1], "s2": [KEY_2, KEY_KP_2], "s3": [KEY_3, KEY_KP_3], "s4": [KEY_4, KEY_KP_4], "s5": [KEY_5, KEY_KP_5],
}
const KOL_TUS := {
	"etkiles": JOY_BUTTON_X, "comel": JOY_BUTTON_B, "zipla": JOY_BUTTON_A, "fener": JOY_BUTTON_DPAD_UP, "kos": JOY_BUTTON_LEFT_STICK,
	"dinle": JOY_BUTTON_RIGHT_SHOULDER, "duraklat": JOY_BUTTON_START, "gunluk": JOY_BUTTON_BACK, "gec": JOY_BUTTON_Y,
}

func _enter_tree() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	for ad in TUSLAR:
		InputMap.add_action(ad, 0.25)
		for k in TUSLAR[ad]:
			var o := InputEventKey.new(); o.physical_keycode = k; InputMap.action_add_event(ad, o)
	for ad in KOL_TUS:
		var o := InputEventJoypadButton.new(); o.button_index = KOL_TUS[ad]; InputMap.action_add_event(ad, o)
	for e in [["ileri", JOY_AXIS_LEFT_Y, -1.0], ["geri", JOY_AXIS_LEFT_Y, 1.0], ["sol", JOY_AXIS_LEFT_X, -1.0], ["sag", JOY_AXIS_LEFT_X, 1.0],
			["bak_y0", JOY_AXIS_RIGHT_Y, -1.0], ["bak_y1", JOY_AXIS_RIGHT_Y, 1.0], ["bak_x0", JOY_AXIS_RIGHT_X, -1.0], ["bak_x1", JOY_AXIS_RIGHT_X, 1.0],
			["nisan", JOY_AXIS_TRIGGER_LEFT, 1.0], ["at", JOY_AXIS_TRIGGER_RIGHT, 1.0]]:
		if not InputMap.has_action(e[0]): InputMap.add_action(e[0], 0.18)
		var o := InputEventJoypadMotion.new(); o.axis = e[1]; o.axis_value = e[2]; InputMap.action_add_event(e[0], o)
	for e in [["nisan", MOUSE_BUTTON_RIGHT], ["at", MOUSE_BUTTON_LEFT]]:
		var o := InputEventMouseButton.new(); o.button_index = e[1]; InputMap.action_add_event(e[0], o)
	yukle()

func yukle() -> void:
	var c := ConfigFile.new()
	if c.load(YOL) != OK: return
	for k in deger:
		var v = c.get_value("ayar", k, deger[k])
		if typeof(v) == typeof(deger[k]): deger[k] = v

func kaydet() -> void:
	var c := ConfigFile.new()
	for k in deger: c.set_value("ayar", k, deger[k])
	c.save(YOL)

func ver(ad: String, v) -> void:
	deger[ad] = v
	uygula()
	kaydet()

func _ready() -> void:
	uygula()

func _pencereyi_yerlestir() -> void:
	## 1080p pencere baslik cubuguyla ekrana sigmaz: kullanilabilir alanin %80'i, 16:9, ortada
	var r := DisplayServer.screen_get_usable_rect(DisplayServer.window_get_current_screen())
	var g := int(minf(r.size.x * 0.8, r.size.y * 0.8 * 16.0 / 9.0)); var b := Vector2i(g, g * 9 / 16)
	DisplayServer.window_set_size(b); DisplayServer.window_set_position(r.position + (r.size - b) / 2)

func uygula() -> void:
	if DisplayServer.get_name() != "headless" and not OS.get_cmdline_user_args().has("--pencere"):
		var m := DisplayServer.WINDOW_MODE_FULLSCREEN if deger.tam_ekran else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode() != m:
			DisplayServer.window_set_mode(m)
			if m == DisplayServer.WINDOW_MODE_WINDOWED: _pencereyi_yerlestir()
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if deger.vsync else DisplayServer.VSYNC_DISABLED)
	for e in [["Master", "ses_genel"], ["Muzik", "ses_muzik"], ["Dunya", "ses_efekt"], ["Konusma", "ses_konusma"]]:
		var i := AudioServer.get_bus_index(e[0])
		if i >= 0:
			AudioServer.set_bus_volume_db(i, linear_to_db(maxf(deger[e[1]], 0.0001)))
			AudioServer.set_bus_mute(i, deger[e[1]] < 0.005)
	var v := get_viewport()
	if v:
		# 0 dusuk, 1 orta, 2 yuksek, 3 ultra
		var k: int = deger.kalite
		v.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2
		v.scaling_3d_scale = [0.5, 0.59, 0.67, 0.85][k]
		v.fsr_sharpness = 0.35
		v.use_debanding = true
		v.positional_shadow_atlas_size = [2048, 4096, 4096, 8192][k]
		# 16 lambanin golgesi varsayilan bolmeye sigmiyor ve her karede yeniden ciziliyordu: yuva sayisi artirildi
		for i in 4: v.set_positional_shadow_atlas_quadrant_subdiv(i, Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_16)
	degisti.emit()
