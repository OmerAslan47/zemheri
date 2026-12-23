class_name Arayuz
extends CanvasLayer
## Altyazi, ipucu, gorev, not okuma, secim, menuler, karartma, son islem.

signal _secildi(i: int)
signal _okundu
signal menu_secimi(ad: String)

var son: ShaderMaterial
var _kok: Control
var _nokta: Control
var _ipucu: HBoxContainer
var _ipucu_yazi: Label
var _halka: Control
var _alt_kim: Label
var _alt: Label
var _alt_kutu: VBoxContainer
var _alt_kalan := 0.0
var _gorev: Label
var _gorev_kalan := 0.0
var _bildir: Label
var _ogret: Label
var _kaydet: Label
var _kara: ColorRect
var _kart: VBoxContainer
var _kart1: Label
var _kart2: Label
var _sise: Label
var _dalga: Control
var _dalgalar: Array = []
var _not: Control
var _sec: Control
var _menu: Control
var _duraklat := false
var _halka_o := 0.0
var _okunuyor := false
var oyunda := false
var _geri := Callable()          # acik menude Esc'in yaptigi
var _odak_durdu := false         # secim ekraninda pencere odagi gitti diye duraklatildi

var f_baslik: FontVariation
var f_govde: Font
var f_el: FontVariation
var f_daktilo: Font

const RENK := Color(0.91, 0.89, 0.85)
const SOLUK := Color(0.66, 0.67, 0.70)
const BUZ := Color(0.62, 0.76, 0.90)

func _ready() -> void:
	Oyun.arayuz = self; layer = 10; process_mode = PROCESS_MODE_ALWAYS
	f_baslik = FontVariation.new(); f_baslik.base_font = load("res://yazi/baslik.ttf"); f_baslik.variation_opentype = {"wght": 500}
	f_govde = load("res://yazi/govde.ttf"); f_daktilo = load("res://yazi/daktilo.ttf")
	f_el = FontVariation.new(); f_el.base_font = load("res://yazi/elyazi.ttf"); f_el.variation_opentype = {"wght": 500}
	var cl := CanvasLayer.new(); cl.layer = 5; add_child(cl)
	var r := ColorRect.new(); r.set_anchors_preset(Control.PRESET_FULL_RECT); r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	son = ShaderMaterial.new(); son.shader = load("res://golge/son.gdshader"); r.material = son; cl.add_child(r)
	_kok = Control.new(); _kok.set_anchors_preset(Control.PRESET_FULL_RECT); _kok.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(_kok)
	_dalga = Control.new(); _dalga.set_anchors_preset(Control.PRESET_FULL_RECT); _dalga.mouse_filter = Control.MOUSE_FILTER_IGNORE; _dalga.draw.connect(_dalga_ciz); _kok.add_child(_dalga)
	_nokta = Control.new(); _nokta.set_anchors_preset(Control.PRESET_CENTER); _nokta.mouse_filter = Control.MOUSE_FILTER_IGNORE; _nokta.draw.connect(_nokta_ciz); _kok.add_child(_nokta)
	_ipucu = HBoxContainer.new(); _ipucu.add_theme_constant_override("separation", 14); _yer(_ipucu, Control.PRESET_CENTER_BOTTOM, Vector2(0, -250)); _ipucu.alignment = BoxContainer.ALIGNMENT_CENTER; _kok.add_child(_ipucu)
	_halka = Control.new(); _halka.custom_minimum_size = Vector2(38, 38); _halka.draw.connect(_halka_ciz); _ipucu.add_child(_halka)
	_ipucu_yazi = _etiket("", 27, RENK); _ipucu.add_child(_ipucu_yazi); _ipucu.modulate.a = 0
	_alt_kutu = VBoxContainer.new(); _alt_kutu.add_theme_constant_override("separation", 0); _yer(_alt_kutu, Control.PRESET_CENTER_BOTTOM, Vector2(0, -92)); _kok.add_child(_alt_kutu)
	_alt_kim = _etiket("", 22, BUZ, true); _alt = _etiket("", 32, RENK, true); _alt.custom_minimum_size.x = 1250; _alt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; _alt_kutu.add_child(_alt_kim); _alt_kutu.add_child(_alt)
	_gorev = _etiket("", 25, RENK); _gorev.position = Vector2(64, 56); _gorev.modulate.a = 0; _kok.add_child(_gorev)
	_bildir = _etiket("", 25, RENK); _yer(_bildir, Control.PRESET_CENTER_RIGHT, Vector2(-64, 0)); _bildir.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; _bildir.modulate.a = 0; _kok.add_child(_bildir)
	_ogret = _etiket("", 26, SOLUK, true); _yer(_ogret, Control.PRESET_CENTER_TOP, Vector2(0, 120)); _ogret.modulate.a = 0; _kok.add_child(_ogret)
	_kaydet = _etiket("Kaydedildi", 20, SOLUK); _yer(_kaydet, Control.PRESET_BOTTOM_RIGHT, Vector2(-56, -44)); _kaydet.modulate.a = 0; _kok.add_child(_kaydet)
	_sise = _etiket("", 24, SOLUK); _yer(_sise, Control.PRESET_BOTTOM_LEFT, Vector2(64, -50)); _kok.add_child(_sise)
	_kara = ColorRect.new(); _kara.color = Color.BLACK; _kara.set_anchors_preset(Control.PRESET_FULL_RECT); _kara.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(_kara)
	_kart = VBoxContainer.new(); _yer(_kart, Control.PRESET_CENTER, Vector2.ZERO); _kart.alignment = BoxContainer.ALIGNMENT_CENTER; add_child(_kart)
	_kart1 = _etiket("", 26, SOLUK, true); _kart2 = _etiket("", 76, RENK, true); _kart2.add_theme_font_override("font", f_baslik); _kart.add_child(_kart1); _kart.add_child(_kart2); _kart.modulate.a = 0
	Ses.altyazi.connect(_altyazi); Oyun.gorev_degisti.connect(_gorev_goster)
	Oyun.envanter_degisti.connect(func(): _sise.text = "" if Oyun.sise == 0 else "Şişe  " + "I".repeat(Oyun.sise))
	Ayar.degisti.connect(func(): son.set_shader_parameter("parlaklik", Ayar.deger.parlaklik)); son.set_shader_parameter("parlaklik", Ayar.deger.parlaklik)

func _yer(c: Control, p: int, k: Vector2) -> void:
	c.set_anchors_preset(p); c.grow_horizontal = Control.GROW_DIRECTION_BOTH; c.grow_vertical = Control.GROW_DIRECTION_BOTH
	if p in [Control.PRESET_CENTER_RIGHT, Control.PRESET_BOTTOM_RIGHT]: c.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	if p == Control.PRESET_BOTTOM_LEFT: c.grow_horizontal = Control.GROW_DIRECTION_END
	c.offset_left = k.x; c.offset_right = k.x; c.offset_top = k.y; c.offset_bottom = k.y; c.mouse_filter = Control.MOUSE_FILTER_IGNORE

func _etiket(m: String, b: int, r: Color, orta := false) -> Label:
	var l := Label.new(); l.text = m; l.add_theme_font_override("font", f_govde); l.add_theme_font_size_override("font_size", b); l.add_theme_color_override("font_color", r)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85)); l.add_theme_constant_override("shadow_offset_x", 1); l.add_theme_constant_override("shadow_offset_y", 2); l.add_theme_constant_override("shadow_outline_size", 6)
	if orta: l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

# ------------------------------------------------------------------ oyun ici
func _nokta_ciz() -> void:
	var o: Oyuncu = Oyun.oyuncu; var a := 0.0
	if is_instance_valid(o) and oyunda and o.kontrol: a = 0.95 if o.hedef else 0.28
	_nokta.draw_circle(Vector2.ZERO, 3.0 if is_instance_valid(o) and o.hedef else 1.8, Color(0.95, 0.95, 0.95, a), true, -1, true)

func _halka_ciz() -> void:
	var c := Vector2(19, 19); _halka.draw_circle(c, 18, Color(0.03, 0.04, 0.05, 0.72), true, -1, true); _halka.draw_arc(c, 17, 0, TAU, 40, Color(0.85, 0.85, 0.85, 0.55), 1.5, true)
	if _halka_o > 0.0: _halka.draw_arc(c, 17, -PI / 2, -PI / 2 + TAU * _halka_o, 40, Color(0.95, 0.95, 0.95), 4.0, true)
	var t := "E" if Input.get_connected_joypads().is_empty() else "X"
	var g := f_govde.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 23); _halka.draw_string(f_govde, c + Vector2(-g.x / 2, 8), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 23, RENK)

func ipucu(b: Dictionary, oran: float) -> void:
	var g: bool = not b.is_empty() and not _okunuyor
	if g: _ipucu_yazi.text = b.metin + ("  (basılı tut)" if b.get("basili", 0.0) > 0.0 and oran <= 0.0 else "")
	_ipucu.modulate.a = move_toward(_ipucu.modulate.a, 1.0 if g else 0.0, 0.14); _halka_o = oran; _halka.queue_redraw(); _nokta.queue_redraw()

func _altyazi(kim: String, metin: String, sure: float) -> void:
	if not Ayar.deger.altyazi: return
	_alt_kim.text = kim; _alt.text = metin; _alt.add_theme_color_override("font_color", RENK); _alt_kalan = sure

func dusun(m: String, sure := 0.0) -> void:
	## seslendirilmemis ic dusunce
	_alt_kim.text = ""; _alt.text = m; _alt.add_theme_color_override("font_color", SOLUK); _alt_kalan = sure if sure > 0.0 else 1.6 + m.length() * 0.05

func _gorev_goster(m: String) -> void:
	if m == "": _gorev.modulate.a = 0; _gorev_kalan = 0; return
	_gorev.text = m; _gorev_kalan = 6.5

func bildir(m: String) -> void:
	_bildir.text = m; var t := create_tween(); t.tween_property(_bildir, "modulate:a", 1.0, 0.25); t.tween_interval(2.4); t.tween_property(_bildir, "modulate:a", 0.0, 0.8)
var _ogret_t: Tween
func ogret(m: String, sure := 5.0) -> void:
	if _ogret_t: _ogret_t.kill()
	_ogret.text = m; _ogret_t = create_tween(); var t := _ogret_t; t.tween_property(_ogret, "modulate:a", 1.0, 0.4); t.tween_interval(sure); t.tween_property(_ogret, "modulate:a", 0.0, 0.8)
func kayit_goster() -> void:
	var t := create_tween(); t.tween_property(_kaydet, "modulate:a", 0.8, 0.4); t.tween_interval(1.6); t.tween_property(_kaydet, "modulate:a", 0.0, 0.8)

func dalga(p: Vector3) -> void:
	if Ses._dinleme > 0.4: _dalgalar.append([p, 0.0])
func _dalga_ciz() -> void:
	## dinleme modu: yaratigin adimlari ekran uzerinde yonune gore halka olarak belirir
	var k := get_viewport().get_camera_3d()
	if k == null: return
	for d in _dalgalar:
		var p: Vector3 = d[0] + Vector3.UP * 0.9; var yer := k.global_transform.affine_inverse() * p; var b := get_viewport().get_visible_rect().size; var c: Vector2
		if yer.z < -0.1: c = k.unproject_position(p).clamp(Vector2(70, 70), b - Vector2(70, 70))
		else: c = b / 2 + Vector2(signf(yer.x) * (b.x / 2 - 70), 0)
		var m := yer.length(); var a: float = (1.0 - d[1]) * clampf(1.4 - m / 18.0, 0.0, 1.0) * Ses._dinleme
		_dalga.draw_arc(c, lerpf(8, 62.0 / maxf(1.0, m * 0.18), d[1]), 0, TAU, 48, Color(0.80, 0.90, 1.0, a * 0.75), 2.5, true)
		_dalga.draw_circle(c, 5.0 * (1.0 - d[1]), Color(0.8, 0.9, 1.0, a * 0.5), true, -1, true)

func _process(dt: float) -> void:
	if not get_tree().paused:
		_alt_kalan -= dt; _gorev_kalan -= dt
	_alt_kutu.modulate.a = move_toward(_alt_kutu.modulate.a, 1.0 if _alt_kalan > 0.0 else 0.0, dt * 6.0)
	var gs := _gorev_kalan > 0.0 or (Input.is_action_pressed("gunluk") and oyunda)
	if Oyun.gorev != "": _gorev.modulate.a = move_toward(_gorev.modulate.a, 1.0 if gs else 0.0, dt * 2.0)
	_sise.modulate.a = 1.0 if oyunda else 0.0
	for d in _dalgalar: d[1] += dt * 1.5
	_dalgalar = _dalgalar.filter(func(d): return d[1] < 1.0); _dalga.queue_redraw()
	son.set_shader_parameter("dinle", Ses._dinleme)
	if is_instance_valid(Oyun.oyuncu) and is_instance_valid(Oyun.dunya):
		son.set_shader_parameter("korku", Oyun.oyuncu.korku * 0.75)
		var b: float = son.get_shader_parameter("buz") if son.get_shader_parameter("buz") != null else 0.0
		son.set_shader_parameter("buz", move_toward(b, clampf(Oyun.dunya.firtina * 0.7, 0, 1) if Oyun.dunya.bolge == "dis" and oyunda else 0.0, dt * 0.22))

func _unhandled_input(o: InputEvent) -> void:
	if o.is_action_pressed("duraklat"):
		if is_instance_valid(_menu):
			if _geri.is_valid(): _geri.call()
		elif _okunuyor: _okundu.emit()
		elif oyunda and _sec == null: duraklat_menu()
		get_viewport().set_input_as_handled()
	elif _okunuyor and (o.is_action_pressed("etkiles") or o.is_action_pressed("gec") or o.is_action_pressed("at")): _okundu.emit(); get_viewport().set_input_as_handled()
	elif _sec and not get_tree().paused:
		for i in 5: if o.is_action_pressed("s%d" % (i + 1)): _secildi.emit(i); return

func _notification(n: int) -> void:
	## Alt+Tab: oyun arkada akmasin
	if n == NOTIFICATION_APPLICATION_FOCUS_OUT:
		if not oyunda or get_tree().paused or Oyun.otomatik: return
		if _sec: get_tree().paused = true; _odak_durdu = true      # secim ekraninda menu acilmaz, yalnizca sure durur
		else: duraklat_menu.call_deferred()      # bildirim yayilirken dugum eklenemez
	elif n == NOTIFICATION_APPLICATION_FOCUS_IN and _odak_durdu:
		_odak_durdu = false; get_tree().paused = false

# ------------------------------------------------------------------ karartma ve bolum karti
func karart(hedef: float, sure := 1.0) -> void:
	var t := create_tween(); t.tween_property(_kara, "color:a", hedef, maxf(sure, 0.01)); await t.finished

func kart(ust: String, baslik: String, sure := 3.0) -> void:
	_kart1.text = ust; _kart2.text = baslik
	var t := create_tween(); t.tween_property(_kart, "modulate:a", 1.0, 1.2); t.tween_interval(sure); t.tween_property(_kart, "modulate:a", 0.0, 1.2); await t.finished

# ------------------------------------------------------------------ not okuma
func oku(baslik: String, metin: String, stil := "el", resim := "", kaydet := true) -> void:
	if kaydet and not Oyun.defter.any(func(d): return d.baslik == baslik): Oyun.defter.append({"baslik": baslik, "metin": metin, "stil": stil, "resim": resim})
	var o: Oyuncu = Oyun.oyuncu; var ok := o.kontrol; var ob := o.bakis_serbest; o.kontrol = false; o.bakis_serbest = false
	_okunuyor = true; Ses.cal("kagit_al", -6.0)
	_not = Control.new(); _not.set_anchors_preset(Control.PRESET_FULL_RECT); _not.mouse_filter = Control.MOUSE_FILTER_IGNORE; (self if get_tree().paused else _kok).add_child(_not)
	var p := ColorRect.new(); p.color = Color(0, 0, 0, 0.72); p.set_anchors_preset(Control.PRESET_FULL_RECT); p.mouse_filter = Control.MOUSE_FILTER_IGNORE; _not.add_child(p)
	var boy := Vector2(660, 860)
	var k := TextureRect.new(); k.mouse_filter = Control.MOUSE_FILTER_IGNORE; k.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	if resim != "" and ResourceLoader.exists(resim):
		k.texture = load(resim); k.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; boy = Vector2(980, 800)
	else: k.texture = Malzeme.doku("kagit_%d" % (1 + absi(hash(baslik)) % 3), "renk"); k.stretch_mode = TextureRect.STRETCH_SCALE
	k.set_anchors_preset(Control.PRESET_CENTER); k.offset_left = -boy.x / 2; k.offset_right = boy.x / 2; k.offset_top = -boy.y / 2 - 20; k.offset_bottom = boy.y / 2 - 20; k.modulate = Color(0.86, 0.84, 0.80); _not.add_child(k)
	if resim == "":
		var l := Label.new(); l.text = metin; l.set_anchors_preset(Control.PRESET_FULL_RECT); l.offset_left = 66; l.offset_right = -60; l.offset_top = 64; l.offset_bottom = -56; l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.add_theme_font_override("font", f_el if stil == "el" else f_daktilo); l.add_theme_font_size_override("font_size", 33 if stil == "el" else 22); l.add_theme_color_override("font_color", Color(0.10, 0.10, 0.20) if stil == "el" else Color(0.09, 0.08, 0.07)); l.add_theme_constant_override("line_spacing", 2 if stil == "el" else 7); k.add_child(l)
	elif metin != "":
		var l := _etiket(metin, 27, RENK, true); _yer(l, Control.PRESET_CENTER_BOTTOM, Vector2(0, -92)); _not.add_child(l)
	var a := _etiket("[E]  Bırak", 22, SOLUK, true); _yer(a, Control.PRESET_CENTER_BOTTOM, Vector2(0, -44)); _not.add_child(a)
	_not.modulate.a = 0; k.pivot_offset = boy / 2; k.rotation = 0.05; var t := create_tween().set_parallel(); t.tween_property(_not, "modulate:a", 1.0, 0.22); t.tween_property(k, "rotation", -0.008, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	await get_tree().create_timer(0.35).timeout
	if Oyun.otomatik: get_tree().create_timer(0.05).timeout.connect(func(): _okundu.emit())
	await _okundu
	Ses.cal("kagit_al", -12.0, 0.9); var t2 := create_tween(); t2.tween_property(_not, "modulate:a", 0.0, 0.18); await t2.finished
	_not.queue_free(); _okunuyor = false; o._basili_bitti = true; o.kontrol = ok; o.bakis_serbest = ob

# ------------------------------------------------------------------ secim
func sec(secenek: Array, sure := 0.0, soru := "") -> int:
	## secilen sirayi verir; sure dolarsa -1
	while _okunuyor: _okundu.emit(); await get_tree().process_frame      # acik not once kapanir: kontrol durumu karismasin
	var o: Oyuncu = Oyun.oyuncu; var ok := o.kontrol; o.kontrol = false
	var fare := Input.mouse_mode; Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_sec = VBoxContainer.new(); _sec.add_theme_constant_override("separation", 12); _yer(_sec, Control.PRESET_CENTER_BOTTOM, Vector2(0, -210)); _kok.add_child(_sec)
	_alt_yeri(-450.0)      # altyazi ve ipucu dugmelerin altinda kalmaz
	if soru != "": var l := _etiket(soru, 46, RENK, true); l.add_theme_font_override("font", f_baslik); _sec.add_child(l)
	if _alt.text == soru: _alt_kalan = 0.0; _alt_kutu.modulate.a = 0.0      # soru zaten baslikta: iki kez yazilmaz
	var ilk: Button
	for i in secenek.size():
		var b := _dugme("%d.  %s" % [i + 1, secenek[i]], 29); b.custom_minimum_size = Vector2(620, 56); b.pressed.connect(func(): _secildi.emit(i)); _sec.add_child(b)
		if ilk == null: ilk = b
	var cub: ColorRect
	if sure > 0.0:
		var h := CenterContainer.new(); cub = ColorRect.new(); cub.color = Color(0.85, 0.30, 0.24); cub.custom_minimum_size = Vector2(620, 4); h.add_child(cub); _sec.add_child(h)
		var t := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_STOP); t.tween_property(cub, "custom_minimum_size:x", 0.0, sure); t.tween_callback(func(): _secildi.emit(-1)); _sec.set_meta("t", t)
	if not Input.get_connected_joypads().is_empty(): ilk.grab_focus()
	if Oyun.otomatik: get_tree().create_timer(0.1).timeout.connect(func(): _secildi.emit(Oyun.hikaye.oto_cevap(secenek)))
	var r: int = await _secildi
	while r >= secenek.size(): r = await _secildi
	if _sec.has_meta("t"): _sec.get_meta("t").kill()
	_sec.queue_free(); _sec = null; _alt_yeri(-92.0); Input.mouse_mode = fare; o.kontrol = ok; Ses.cal("tus", -14.0)
	return r

func _alt_yeri(y: float) -> void: _alt_kutu.offset_top = y; _alt_kutu.offset_bottom = y

func _dugme(m: String, b := 32) -> Button:
	var d := Button.new(); d.text = m; d.add_theme_font_override("font", f_govde); d.add_theme_font_size_override("font_size", b)
	for e in [["normal", 0.0, 0.0], ["hover", 0.10, 1.0], ["pressed", 0.18, 1.0], ["focus", 0.10, 1.0], ["disabled", 0.0, 0.0]]:
		var s := StyleBoxFlat.new(); s.bg_color = Color(0.7, 0.82, 0.95, e[1]) if e[1] > 0 else Color(0.02, 0.03, 0.04, 0.55); s.border_color = Color(BUZ, e[2]); s.border_width_left = 3; s.content_margin_left = 22; s.content_margin_right = 22; s.content_margin_top = 7; s.content_margin_bottom = 7
		d.add_theme_stylebox_override(e[0], s)
	d.add_theme_color_override("font_color", RENK); d.add_theme_color_override("font_hover_color", Color.WHITE); d.add_theme_color_override("font_focus_color", Color.WHITE); d.add_theme_color_override("font_disabled_color", Color(0.4, 0.4, 0.42)); d.alignment = HORIZONTAL_ALIGNMENT_LEFT
	d.mouse_entered.connect(func(): if not d.disabled: Ses.cal("tus", -24.0, 1.3)); d.pressed.connect(func(): Ses.cal("tus", -12.0))
	return d

# ------------------------------------------------------------------ menuler
func _menu_ac(karanlik: float) -> VBoxContainer:
	# duraklatma menusu karartmanin ustunde; ana menu altinda (acilista karanliktan belirir)
	menu_kapat(); _menu = Control.new(); _menu.set_anchors_preset(Control.PRESET_FULL_RECT); add_child(_menu); move_child(_menu, -1 if get_tree().paused else _kara.get_index())
	var p := ColorRect.new(); p.color = Color(0.0, 0.004, 0.01, karanlik); p.set_anchors_preset(Control.PRESET_FULL_RECT); _menu.add_child(p)
	var v := VBoxContainer.new(); v.set_anchors_preset(Control.PRESET_CENTER_LEFT); v.offset_left = 150; v.grow_vertical = Control.GROW_DIRECTION_BOTH; v.add_theme_constant_override("separation", 8); _menu.add_child(v)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	return v
func menu_kapat() -> void:
	if is_instance_valid(_menu): _menu.queue_free()
	_menu = null; _geri = Callable()

func _baslik_ekle(v: VBoxContainer, m: String, b: int, bosluk := 26) -> void:
	var l := _etiket(m, b, RENK); l.add_theme_font_override("font", f_baslik); v.add_child(l); var s := Control.new(); s.custom_minimum_size.y = bosluk; v.add_child(s)

func _ekle(v: VBoxContainer, m: String, f: Callable, acik := true) -> Button:
	var b := _dugme(m); b.custom_minimum_size.x = 430; b.disabled = not acik; b.pressed.connect(f); v.add_child(b); return b

func ana_menu() -> void:
	oyunda = false; var v := _menu_ac(0.0)
	_baslik_ekle(v, "ZEMHERİ", 132, 0); var a := _etiket("Gece adını çağırana kapı açma.", 28, SOLUK); v.add_child(a); var s := Control.new(); s.custom_minimum_size.y = 60; v.add_child(s)
	var ilk := _ekle(v, "Devam et", func(): menu_secimi.emit("devam"), Oyun.kayit_var())
	var y := _ekle(v, "Yeni oyun", func(): menu_secimi.emit("yeni"))
	_ekle(v, "Ayarlar", func(): ayar_menu(ana_menu)); _ekle(v, "Emeği geçenler", func(): kunye_menu(ana_menu)); _ekle(v, "Çık", func(): get_tree().quit())
	(y if ilk.disabled else ilk).grab_focus.call_deferred()
	var n := _etiket("Kulaklıkla ve karanlık odada oyna.", 21, SOLUK); _yer(n, Control.PRESET_BOTTOM_RIGHT, Vector2(-56, -40)); _menu.add_child(n)

func duraklat_menu() -> void:
	get_tree().paused = true; _odak_durdu = false; var v := _menu_ac(0.72); _geri = _surdur; _baslik_ekle(v, "Duraklatıldı", 64)
	if Oyun.gorev != "": v.add_child(_etiket(Oyun.gorev, 25, SOLUK))
	_ekle(v, "Devam et", _surdur).grab_focus.call_deferred(); _ekle(v, "Defter", func(): defter_menu(), not Oyun.defter.is_empty()); _ekle(v, "Ayarlar", func(): ayar_menu(duraklat_menu)); _ekle(v, "Son kayıttan başla", func(): _surdur(); menu_secimi.emit("tekrar")); _ekle(v, "Ana menü", func(): _surdur(); menu_secimi.emit("ana"))

func _surdur() -> void:
	menu_kapat(); get_tree().paused = false; Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if is_instance_valid(Oyun.oyuncu): Oyun.oyuncu._basili_bitti = true

func defter_menu() -> void:
	var v := _menu_ac(0.86); _geri = duraklat_menu; _baslik_ekle(v, "Defter", 64)
	# not okunurken oyun duraklatilmis kalir: arkadaki sahne akip hareket kilidini bozmasin
	for d in Oyun.defter: _ekle(v, d.baslik, func(): menu_kapat(); await oku(d.baslik, d.metin, d.stil, d.resim, false); if get_tree().paused: defter_menu())
	_ekle(v, "Geri", duraklat_menu).grab_focus.call_deferred()

func ayar_menu(geri: Callable) -> void:
	var v := _menu_ac(0.80); _geri = geri; _baslik_ekle(v, "Ayarlar", 64, 14)
	for e in [["fare", "Fare hassasiyeti", 0.05, 1.0], ["fov", "Görüş açısı", 60.0, 95.0], ["parlaklik", "Parlaklık", 0.7, 1.6], ["sallanma", "Kamera sallanması", 0.0, 1.0], ["ses_genel", "Genel ses", 0.0, 1.0], ["ses_muzik", "Müzik", 0.0, 1.0], ["ses_efekt", "Efektler", 0.0, 1.0], ["ses_konusma", "Konuşmalar", 0.0, 1.0]]:
		var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 24); var l := _etiket(e[1], 26, RENK); l.custom_minimum_size.x = 320; h.add_child(l)
		var s := HSlider.new(); s.min_value = e[2]; s.max_value = e[3]; s.step = (e[3] - e[2]) / 40.0; s.value = Ayar.deger[e[0]]; s.custom_minimum_size = Vector2(420, 34); s.size_flags_vertical = Control.SIZE_SHRINK_CENTER; s.value_changed.connect(func(x: float): Ayar.ver(e[0], x)); h.add_child(s); v.add_child(h)
	for e in [["kalite", "Grafik kalitesi", ["Düşük", "Orta", "Yüksek", "Ultra"]], ["altyazi", "Altyazı", ["Kapalı", "Açık"]], ["ters_y", "Ters dikey bakış", ["Kapalı", "Açık"]], ["tam_ekran", "Tam ekran", ["Kapalı", "Açık"]], ["vsync", "Dikey eşitleme", ["Kapalı", "Açık"]]]:
		var b := _ekle(v, "", func(): pass); var yaz := func(): b.text = "%s:   %s" % [e[1], e[2][int(Ayar.deger[e[0]])]]
		yaz.call(); b.custom_minimum_size.x = 640; b.add_theme_font_size_override("font_size", 26)
		b.pressed.connect(func(): Ayar.ver(e[0], (int(Ayar.deger[e[0]]) + 1) % 4 if e[0] == "kalite" else not Ayar.deger[e[0]]); yaz.call())
	_ekle(v, "Geri", geri).grab_focus.call_deferred()

func kunye_menu(geri: Callable) -> void:
	var v := _menu_ac(0.86); _geri = geri; _baslik_ekle(v, "ZEMHERİ", 72)
	for m in ["Anadolu'daki Karakoncolos anlatılarından esinlenmiştir.", "Hikâye, kod ve mekân bu oyun için üretildi. Konuşmalar yapay seslendirmedir.", "Ses ve müzikte Freesound (FSD50K) ve VSCO 2 CE (CC0) kayıtları da kullanıldı.", "Dokular ve bazı modeller: Poly Haven, ambientCG (CC0)", "Motor: Godot Engine (MIT)   Yazı tipleri: SIL Open Font License", "Tüm kaynak listesi oyun klasöründeki KAYNAKLAR dosyasında."]: v.add_child(_etiket(m, 26, SOLUK))
	_ekle(v, "Geri", geri).grab_focus.call_deferred()

func olum_ekrani() -> void:
	oyunda = false; var t := create_tween(); t.tween_method(func(x: float): son.set_shader_parameter("olum", x), 0.0, 1.0, 1.4); await karart(1.0, 2.2); son.set_shader_parameter("olum", 0.0)

var _delik: ColorRect
func delik(ac: bool) -> void:
	## gozetleme deligi maskesi
	if is_instance_valid(_delik): _delik.queue_free()
	if not ac: return
	_delik = ColorRect.new(); _delik.set_anchors_preset(Control.PRESET_FULL_RECT); _delik.mouse_filter = Control.MOUSE_FILTER_IGNORE; var m := ShaderMaterial.new(); var s := Shader.new()
	s.code = "shader_type canvas_item; void fragment(){ vec2 c=(UV-0.5)*vec2(1.0/ (SCREEN_PIXEL_SIZE.x/SCREEN_PIXEL_SIZE.y),1.0); vec2 q=abs(c); float r=length(max(q-vec2(0.17,0.15),0.0))+0.03*sin(atan(c.y,c.x)*9.0)*0.3; COLOR=vec4(vec3(0.012,0.009,0.006),smoothstep(0.10,0.17,r)); }"
	m.shader = s; _delik.material = m; add_child(_delik); move_child(_delik, 1)

var _yuk: Control
func yukleme(oran: float) -> void:
	## acilis yuklemesi: ince cizgi
	if not is_instance_valid(_yuk):
		_kara.color.a = 1.0; _yuk = Control.new(); _yuk.set_anchors_preset(Control.PRESET_FULL_RECT); _yuk.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(_yuk)
		var l := _etiket("ZEMHERİ", 84, RENK, true); l.add_theme_font_override("font", f_baslik); _yer(l, Control.PRESET_CENTER, Vector2(0, -30)); _yuk.add_child(l)
		var z := ColorRect.new(); z.color = Color(1, 1, 1, 0.12); z.set_anchors_preset(Control.PRESET_CENTER); z.offset_left = -180; z.offset_right = 180; z.offset_top = 60; z.offset_bottom = 62; _yuk.add_child(z)
		var c := ColorRect.new(); c.name = "Cizgi"; c.color = Color(BUZ, 0.9); c.set_anchors_preset(Control.PRESET_CENTER); c.offset_left = -180; c.offset_right = -180; c.offset_top = 60; c.offset_bottom = 62; _yuk.add_child(c)
	(_yuk.get_node("Cizgi") as ColorRect).offset_right = -180 + 360 * oran
	if oran >= 1.0: _yuk.queue_free()

func temizle() -> void:
	## yarida kalan not, secim, altyazi ve maskeleri kaldirir
	menu_kapat(); delik(false); _okunuyor = false; _alt_kalan = 0.0; _gorev_kalan = 0.0; oyunda = false; son.set_shader_parameter("olum", 0.0)
	if is_instance_valid(_not): _not.queue_free()
	if is_instance_valid(_sec):
		if _sec.has_meta("t"): _sec.get_meta("t").kill()
		_sec.queue_free()
	_sec = null; _alt_yeri(-92.0); _odak_durdu = false; _kart.modulate.a = 0.0

func jenerik() -> void:
	## son yazilari
	oyunda = false; _kara.color.a = 1.0
	for s in [["ZEMHERİ", "bir gece hikâyesi"], ["", "Anadolu'daki Karakoncolos anlatılarından esinlenmiştir."], ["", "Hasan'a, kapıda kalanlara\nve kapıyı açanlara."], ["", "Dokular ve bazı modeller\nPoly Haven  ·  ambientCG  (CC0)"], ["", "Ses ve müzik kayıtları\nFreesound (FSD50K)  ·  VSCO 2 CE  (CC0)"],["", "Godot Engine  ·  Blender\nTüm kaynaklar KAYNAKLAR dosyasında."], ["Oynadığın için teşekkürler.", ""]]:
		_kart1.text = s[1] if s[0] == "" else ""; _kart2.text = s[0]
		var l := s[1] as String; if s[0] != "" and l != "": _kart1.text = l
		var t := create_tween(); t.tween_property(_kart, "modulate:a", 1.0, 1.0); t.tween_interval(2.6); t.tween_property(_kart, "modulate:a", 0.0, 1.0); await t.finished
