extends Node
## Menuleri gercek fare tiklamasi ve tuslarla gezer, her ekranin goruntusunu alir. --cikti=klasor
var ana: Node
var a: Arayuz
var hata := 0
var k := ""

func ok(ad: String, kosul: bool, not_ := "") -> void:
	print("[menu] %s %s %s" % ["GECTI" if kosul else "KALDI", ad, not_]); if not kosul: hata += 1
func bekle(s: float) -> void: await get_tree().create_timer(s, true).timeout
func foto(ad: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_jpg("%s/%s.jpg" % [k, ad], 0.85)

func dugme(on: String) -> Button:
	if not is_instance_valid(a._menu): return null
	for b: Button in a._menu.find_children("*", "Button", true, false):
		if b.text.begins_with(on) and not b.is_queued_for_deletion(): return b
	return null

func tik(on: String, x := 0.5) -> bool:
	## gercek fare olayi: dugme gercekten tiklanabiliyor mu
	await bekle(0.15)
	var b := dugme(on)
	if b == null: ok("dugme '%s'" % on, false, "yok"); return false
	var p := b.get_global_rect().position + b.get_global_rect().size * Vector2(x, 0.5)
	await nokta(p)
	await bekle(0.25)
	return true

func nokta(p: Vector2) -> void:
	var h := InputEventMouseMotion.new(); h.position = p; h.global_position = p; get_viewport().push_input(h, true)
	for bas in [true, false]:
		var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.pressed = bas; e.position = p; e.global_position = p
		get_viewport().push_input(e, true); await get_tree().process_frame

func tus(kod: Key) -> void:
	for bas in [true, false]:
		var e := InputEventKey.new(); e.physical_keycode = kod; e.keycode = kod; e.pressed = bas
		Input.parse_input_event(e); await get_tree().process_frame; await get_tree().process_frame

func yedek(yol: String) -> String: return FileAccess.get_file_as_string(yol) if FileAccess.file_exists(yol) else ""
func geri_koy(yol: String, m: String) -> void:
	if m == "": DirAccess.remove_absolute(ProjectSettings.globalize_path(yol))
	else: FileAccess.open(yol, FileAccess.WRITE).store_string(m)

func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	ana = get_parent(); a = Oyun.arayuz
	k = ana.arg.get("cikti", "user://menu"); DirAccess.make_dir_recursive_absolute(k)
	ana.arg.erase("test")            # olum ve son akislari gercek oyundaki gibi calissin
	var kayit := yedek(Oyun.KAYIT); var ayar := yedek(Ayar.YOL); var eski_ayar: Dictionary = Ayar.deger.duplicate()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(Oyun.KAYIT))

	# 1) ana menu
	ana._menu(); await bekle(4.0); await foto("01_menu")
	ok("kayit yokken Devam et kapali", dugme("Devam et") != null and dugme("Devam et").disabled)

	# 2) ayarlar
	await tik("Ayarlar"); await foto("02_ayarlar")
	var s: Array = a._menu.find_children("*", "HSlider", true, false)
	ok("ayar kaydiricilari", s.size() == 8, str(s.size()))
	if s.size() == 8:
		var r: Rect2 = s[2].get_global_rect(); await nokta(r.position + r.size * Vector2(0.9, 0.5))
		ok("parlaklik tiklayinca degisti", Ayar.deger.parlaklik > 1.3, "%.2f" % Ayar.deger.parlaklik); await foto("03_parlaklik")
	var kal: int = Ayar.deger.kalite
	await tik("Grafik kalitesi"); ok("grafik kalitesi degisti", Ayar.deger.kalite == (kal + 1) % 4, dugme("Grafik kalitesi").text)
	var alt: bool = Ayar.deger.altyazi
	await tik("Altyazı"); ok("altyazi degisti", Ayar.deger.altyazi != alt)
	await tik("Altyazı")
	ok("ayar dosyaya yazildi", yedek(Ayar.YOL).contains("parlaklik"))
	for x in eski_ayar: Ayar.deger[x] = eski_ayar[x]
	Ayar.uygula()
	await tik("Geri"); ok("ayarlardan ana menuye donuldu", dugme("Yeni oyun") != null)

	# 3) kunye
	await tik("Emeği geçenler"); await foto("04_kunye"); await tik("Geri")
	ok("kunyeden donuldu", dugme("Yeni oyun") != null)

	# 4) yeni oyun
	await tik("Yeni oyun"); await bekle(3.0); await foto("05_prolog_kart")
	ok("yeni oyun basladi", a.oyunda and not is_instance_valid(a._menu) and Oyun.bolum == 0, "bolum %d" % Oyun.bolum)
	await bekle(7.0); await foto("06_prolog_araba")

	# 5) duraklat / surdur
	await tus(KEY_ESCAPE); await bekle(0.4); ok("Esc duraklatti", get_tree().paused and dugme("Devam et") != null); await foto("07_duraklat")
	await tik("Devam et"); ok("devam edince surdu", not get_tree().paused and not is_instance_valid(a._menu))

	# 6) kayit + ana menu + devam
	Oyun.hikaye.gec(3); await bekle(4.0)
	ok("bolum 3 kaydedildi", Oyun.kayit_oku().get("bolum", -1) == 3)
	await tus(KEY_ESCAPE); await bekle(0.3); await tik("Ana menü"); await bekle(3.5); await foto("08_menu_kayitli")
	ok("ana menude Devam et acik", dugme("Devam et") != null and not dugme("Devam et").disabled)
	Oyun.sifirla()
	await tik("Devam et"); await bekle(3.5); await foto("09_devam_b3")
	ok("kayittan devam", Oyun.bolum == 3 and a.oyunda and Oyun.oyuncu.kontrol, "bolum %d" % Oyun.bolum)

	# 7) duraklatma menusunden defter ve son kayittan basla
	Oyun.defter.append({"baslik": "Deneme notu", "metin": "Kapıyı açma.", "stil": "el", "resim": ""})
	await tus(KEY_ESCAPE); await bekle(0.3); await tik("Defter"); await foto("10_defter"); await tik("Deneme notu"); await bekle(0.8); await foto("11_not")
	await tus(KEY_E); await bekle(0.6); ok("not kapandi", not a._okunuyor and Oyun.oyuncu.kontrol)
	var yer0 := Oyun.oyuncu.global_position
	Oyun.oyuncu.isinla(Vector3(3.0, 0.1, 2.0), 0.0)
	await tus(KEY_ESCAPE); await bekle(0.3); await tik("Son kayıttan başla"); await bekle(3.5)
	ok("son kayittan basladi", Oyun.bolum == 3 and not get_tree().paused and Oyun.oyuncu.global_position.distance_to(yer0) < 2.0, str(Oyun.oyuncu.global_position))

	# 8) olum ekrani ve yeniden dogma
	Oyun.oyuncu.ol(); await bekle(1.3); await foto("12_olum"); await bekle(6.0); await foto("13_dirildi")
	ok("olumden sonra kayit noktasi", Oyun.oyuncu.durum == Oyuncu.Durum.SERBEST and Oyun.oyuncu.kontrol and Oyun.bolum == 3)

	# 9) jenerik ve menuye donus
	Oyun.hikaye.bitti.emit("a"); await bekle(2.0); await foto("14_jenerik_1"); await bekle(5.0); await foto("15_jenerik_2")
	await bekle(27.0); await foto("16_menu_son")
	ok("jenerikten menuye donuldu", dugme("Yeni oyun") != null)
	ok("bitince kayit silindi", not Oyun.kayit_var())

	geri_koy(Oyun.KAYIT, kayit); geri_koy(Ayar.YOL, ayar)
	print("[menu] bitti, hata=%d" % hata)
	get_tree().quit(1 if hata else 0)
