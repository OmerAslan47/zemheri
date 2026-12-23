extends Node
## Butun sesler: 2B/3B efekt, ortam gecisleri, muzik katmanlari, diyalog kanallari (telsiz, kaset, kapi arkasi).

signal altyazi(kim: String, metin: String, sure: float)
signal konusma_bitti(id: String)

var diyalog := {}
var _onbellek := {}
var _son := {}
var _ortam := {}      # ad -> AudioStreamPlayer
var _muzik := {}
var _son_konus := ""
var _konusan: Node    # suanki diyalog calicisi
var _cizirti: AudioStreamPlayer
var _dinleme := 0.0
var dinleme_hedef := 0.0
var bogukluk_hedef := 0.0   # 0..1 : dolap icinde / sok aninda dunya boguklasir
var _bogukluk := 0.0
var _kisma := 0.0           # 0..1 : biri konusurken muzik ve ortam geri cekilir

const KISI := {
	"yusuf": "Yusuf", "elif": "Elif", "sahte": "Elif", "zehra": "Zehra Nine", "nermin": "Nermin", "hasan": "Hasan",
	"meryem": "Meryem", "yaratik": "???", "yaratik_yusuf": "Yusuf?",
}

func _enter_tree() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	# Master <- Dunya <- (Efekt, Ortam, Yaratik) ; Master <- Muzik ; Master <- Konusma <- (Telsiz, Kaset, Kapi, Ruzgar)
	for e in [["Dunya", "Master"], ["Efekt", "Dunya"], ["Ortam", "Dunya"], ["Yaratik", "Dunya"], ["Muzik", "Master"], ["Konusma", "Master"],
			["Telsiz", "Konusma"], ["Kaset", "Konusma"], ["KapiArkasi", "Konusma"], ["RuzgarSes", "Konusma"]]:
		AudioServer.add_bus(); var i := AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, e[0]); AudioServer.set_bus_send(i, e[1])
	_efekt("Telsiz", [_gecir(420, true), _gecir(2900, false), _bozul(AudioEffectDistortion.MODE_OVERDRIVE, 0.38, -2.0), _gecir(3400, false)])
	_efekt("Kaset", [_gecir(170, true), _gecir(5200, false), _koro(), _bozul(AudioEffectDistortion.MODE_ATAN, 0.12, 0.0), _yanki(0.18, 0.12)])
	_efekt("KapiArkasi", [_gecir(1500, false), _yanki(0.25, 0.16)])
	_efekt("RuzgarSes", [_gecir(260, true), _gecir(2100, false), _yanki(0.85, 0.55)])
	_efekt("Efekt", [_yanki(0.32, 0.07)])
	_efekt("Yaratik", [_yanki(0.42, 0.12)])
	_efekt("Ortam", [_gecir(18000, false)])
	_efekt("Dunya", [_gecir(20000, false)])
	_efekt("Muzik", [AudioEffectAmplify.new()])
	var one := AudioEffectAmplify.new(); one.volume_db = 2.0; _efekt("Konusma", [one])      # ses ayari veriyolu seviyesini kullanir, kazanc efekt olarak eklenir
	# bant ve telsiz suzgecleri sesi 5-6 dB zayiflatiyor, geri veriliyor
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Telsiz"), 3.0); AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Kaset"), 4.0)
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("RuzgarSes"), -4.0)      # genis yankisi sesi cok one cikariyor
	var s := AudioEffectHardLimiter.new(); s.ceiling_db = -0.6; AudioServer.add_bus_effect(0, s)
	diyalog = JSON.parse_string(FileAccess.get_file_as_string("res://veri/diyalog.json"))

func _efekt(bus: String, l: Array) -> void:
	for e in l: AudioServer.add_bus_effect(AudioServer.get_bus_index(bus), e)
func _gecir(hz: float, yuksek: bool) -> AudioEffect:
	var e: AudioEffectFilter = AudioEffectHighPassFilter.new() if yuksek else AudioEffectLowPassFilter.new()
	e.cutoff_hz = hz; e.db = AudioEffectFilter.FILTER_12DB; return e
func _bozul(mod: int, guc: float, son: float) -> AudioEffect:
	var e := AudioEffectDistortion.new(); e.mode = mod as AudioEffectDistortion.Mode; e.drive = guc; e.post_gain = son; e.keep_hf_hz = 9000; return e
func _yanki(oda: float, islak: float) -> AudioEffect:
	var e := AudioEffectReverb.new(); e.room_size = oda; e.wet = islak; e.dry = 1.0; e.damping = 0.6; e.hipass = 0.15; return e
func _koro() -> AudioEffect:   # bant dalgalanmasi
	var e := AudioEffectChorus.new(); e.voice_count = 1; e.dry = 0.75; e.wet = 0.35
	e.set_voice_delay_ms(0, 14.0); e.set_voice_rate_hz(0, 0.55); e.set_voice_depth_ms(0, 1.6); return e

func akis(ad: String) -> AudioStream:
	if _onbellek.has(ad): return _onbellek[ad]
	var r: AudioStream
	for k in ["efekt", "ortam", "muzik", "diyalog"]:
		var y := "res://ses/%s/%s.ogg" % [k, ad]
		if ResourceLoader.exists(y):
			r = load(y)
			if r is AudioStreamOggVorbis: r.loop = ad.ends_with("_loop")
			break
	if r == null: print("ses yok: ", ad)
	_onbellek[ad] = r
	return r

func cesit(ad: String) -> String:
	## "adim_kar" -> "adim_kar_3" (ayni ses art arda gelmez)
	var n := 0
	while ["efekt", "ortam", "muzik"].any(func(k): return ResourceLoader.exists("res://ses/%s/%s_%d.ogg" % [k, ad, n + 1])): n += 1
	if n == 0: return ad
	var i := randi_range(1, n)
	if n > 1 and _son.get(ad, 0) == i: i = i % n + 1
	_son[ad] = i
	return "%s_%d" % [ad, i]

func cal(ad: String, db := 0.0, perde := 1.0, bus := "Efekt") -> AudioStreamPlayer:
	var s := akis(cesit(ad))
	var p := AudioStreamPlayer.new(); p.stream = s; p.volume_db = db; p.pitch_scale = perde; p.bus = bus
	add_child(p); p.finished.connect(p.queue_free); p.play()
	if s == null: p.queue_free()
	return p

func cal3(ad: String, konum: Vector3, db := 0.0, menzil := 25.0, perde := 1.0, bus := "Efekt") -> AudioStreamPlayer3D:
	var s := akis(cesit(ad))
	var p := _uc(s, db, menzil, perde, bus)
	var kok: Node = Oyun.dunya if is_instance_valid(Oyun.dunya) else self
	kok.add_child(p); p.global_position = konum
	if s == null: p.queue_free(); return p
	_engel(p); p.finished.connect(p.queue_free); p.play()
	return p

func dongu3(ad: String, ebeveyn: Node3D, db := 0.0, menzil := 12.0, bus := "Efekt") -> AudioStreamPlayer3D:
	var s := akis(ad); var p := _uc(s, db, menzil, 1.0, bus)
	ebeveyn.add_child(p)
	if s: p.play(randf() * s.get_length() * 0.9)
	return p

func _uc(s: AudioStream, db: float, menzil: float, perde: float, bus: String) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new(); p.stream = s; p.volume_db = db; p.pitch_scale = perde; p.bus = bus
	p.max_distance = menzil; p.unit_size = clampf(menzil * 0.12, 1.2, 6.0); p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	p.attenuation_filter_cutoff_hz = 9000; p.attenuation_filter_db = -18; p.panning_strength = 1.25
	return p

func _engel(p: AudioStreamPlayer3D) -> void:
	## duvar arkasindaki sesler kisik ve boguk
	if not is_instance_valid(Oyun.oyuncu) or not Oyun.oyuncu.is_inside_tree(): return
	var a := Oyun.oyuncu.goz_konumu(); var b := p.global_position
	if a.distance_to(b) < 1.5: return
	var q := PhysicsRayQueryParameters3D.create(a, b + (a - b).normalized() * 0.3, 1 | 16)
	if not Oyun.oyuncu.get_world_3d().direct_space_state.intersect_ray(q).is_empty():
		p.volume_db -= 5.0; p.attenuation_filter_cutoff_hz = 2200; p.attenuation_filter_db = -26

# ---------------------------------------------------------------- ortam ve muzik
func _katman(sozluk: Dictionary, bus: String, istenen: Dictionary, sure: float) -> void:
	for ad in istenen:
		if not sozluk.has(ad):
			var s := akis(ad)
			if s == null: continue
			var p := AudioStreamPlayer.new(); p.stream = s; p.bus = bus; p.volume_db = -60.0; add_child(p)
			p.play(); sozluk[ad] = p
			p.finished.connect(func(): if sozluk.get(ad) == p: sozluk.erase(ad); p.queue_free())
		var p2: AudioStreamPlayer = sozluk[ad]
		var h: float = istenen[ad]
		if p2.has_meta("h") and is_equal_approx(p2.get_meta("h"), h): continue
		p2.set_meta("h", h); _gecis(p2, h, sure, false)
	for ad in sozluk.keys():
		if not istenen.has(ad):
			var p3: AudioStreamPlayer = sozluk[ad]; sozluk.erase(ad); _gecis(p3, -60.0, sure, true)

func _gecis(p: AudioStreamPlayer, db: float, sure: float, sil: bool) -> void:
	if p.has_meta("t") and is_instance_valid(p.get_meta("t")): p.get_meta("t").kill()
	var t := create_tween(); p.set_meta("t", t)
	var b := db_to_linear(p.volume_db); var h := db_to_linear(db)
	t.tween_method(func(v: float): p.volume_db = linear_to_db(maxf(v, 0.0001)), b, h, maxf(sure, 0.02))
	if sil: t.tween_callback(p.queue_free)

func ortam(istenen: Dictionary, sure := 2.0) -> void: _katman(_ortam, "Ortam", istenen, sure)
func muzik(istenen: Dictionary, sure := 3.0) -> void: _katman(_muzik, "Muzik", istenen, sure)

# ---------------------------------------------------------------- diyalog
func konus(id: String, kaynak: Node3D = null, db := 0.0) -> void:
	## await Ses.konus("p01")
	var d: Dictionary = diyalog.get(id, {})
	if d.is_empty(): push_error("diyalog yok: " + id); return
	_son_konus = id; sus()
	if d.get("ton", "") == "fisilti": db += 5.0      # fisilti yine kisik ama ruzgarin altinda kaybolmaz
	var kanal: String = d.kanal
	var s := akis(id)
	var sure: float = s.get_length() if s else 1.2 + d.metin.length() * 0.055
	var bus: String = {"telsiz": "Telsiz", "kaset": "Kaset", "kapi": "KapiArkasi", "ruzgar": "RuzgarSes"}.get(kanal, "Konusma")
	if kanal == "telsiz": telsiz_ac(); _el_telsiz(sure + 2.2)
	altyazi.emit(KISI.get(d.karakter, ""), d.metin, sure + 0.35)
	var p: Node
	if kaynak and is_instance_valid(kaynak):
		var u := _uc(s, db + 6.0, 40.0, 1.0, bus); u.unit_size = 5.0; kaynak.add_child(u); p = u
	else:
		var u := AudioStreamPlayer.new(); u.stream = s; u.volume_db = db; u.bus = bus; add_child(u); p = u
	_konusan = p
	if s: p.play()
	var gecen := 0.0      # oyun zamani: duraklatinca akmaz, testte hizli kosar
	while is_instance_valid(p) and _konusan == p and gecen < sure:
		await get_tree().process_frame
		if get_tree().paused:
			if is_instance_valid(p) and "stream_paused" in p: p.stream_paused = true
			continue
		if is_instance_valid(p) and p.stream_paused: p.stream_paused = false
		gecen += get_process_delta_time()
		if Oyun.otomatik and not Oyun.gercek_sure and gecen > 0.06: break
	if Oyun.gercek_sure and _konusan != p and gecen < sure - 0.4: print("[ses] KESILDI %s %.1f/%.1f s, yerine %s" % [id, gecen, sure, _son_konus])
	if kanal == "telsiz": telsiz_kapat()
	if is_instance_valid(p): p.queue_free()
	if _konusan == p: _konusan = null
	konusma_bitti.emit(id)

func konusuyor() -> bool: return is_instance_valid(_konusan)

func sus() -> void:
	if is_instance_valid(_konusan): _konusan.queue_free()
	_konusan = null

func _el_telsiz(sure: float) -> void:
	if is_instance_valid(Oyun.oyuncu) and Oyun.oyuncu.eller: Oyun.oyuncu.eller.call("telsiz", sure)

func telsiz_ac() -> void:
	_el_telsiz(3.0)
	cal("telsiz_ac", -8.0)
	if not is_instance_valid(_cizirti):
		_cizirti = AudioStreamPlayer.new(); _cizirti.stream = akis("telsiz_cizirti_loop"); _cizirti.bus = "Konusma"; add_child(_cizirti)
	_cizirti.volume_db = -27.0; _cizirti.play()
func telsiz_kapat() -> void:
	if is_instance_valid(_cizirti): _cizirti.stop()
	cal("telsiz_kapat", -10.0)

func _process(dt: float) -> void:
	# dinleme modu: ortam ve muzik cekilir, yaratik one cikar
	_dinleme = move_toward(_dinleme, dinleme_hedef, dt * 3.5)
	_bogukluk = move_toward(_bogukluk, bogukluk_hedef, dt * 2.5)
	_kisma = move_toward(_kisma, 1.0 if konusuyor() else 0.0, dt * (6.0 if konusuyor() else 0.8))      # hizli kisilir, yavas acilir: replikler arasi inip cikmaz
	var io := AudioServer.get_bus_index("Ortam"); var im := AudioServer.get_bus_index("Yaratik")
	AudioServer.set_bus_volume_db(io, -16.0 * _dinleme - 6.0 * _kisma)
	AudioServer.set_bus_volume_db(im, 9.0 * _dinleme - 7.0 * _kisma)
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Efekt"), -7.0 * _kisma)
	(AudioServer.get_bus_effect(AudioServer.get_bus_index("Muzik"), 0) as AudioEffectAmplify).volume_db = -12.0 * _kisma
	(AudioServer.get_bus_effect(io, 0) as AudioEffectFilter).cutoff_hz = lerpf(18000.0, 700.0, _dinleme)
	var id := AudioServer.get_bus_index("Dunya")
	(AudioServer.get_bus_effect(id, 0) as AudioEffectFilter).cutoff_hz = 20000.0 * pow(0.045, _bogukluk)

func hepsini_kes(sure := 0.6) -> void:
	sus(); ortam({}, sure); muzik({}, sure); dinleme_hedef = 0.0; bogukluk_hedef = 0.0
	if is_instance_valid(_cizirti): _cizirti.stop()
