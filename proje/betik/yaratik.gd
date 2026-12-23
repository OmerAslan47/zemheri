class_name Yaratik
extends CharacterBody3D
## Karakoncolos. Gorur (isik, mesafe, durus), duyar (yol uzakligina gore), arastirir, kovalar, arar, dolap acar.

signal kovalama_basladi
signal kovalama_bitti
signal yakaladi

enum D { YOK, SAHNE, DEVRIYE, MERAK, KOVALA, ARA, DOLAP, KAPIDA, YAKALA, DON }

const H_DEVRIYE := 1.15
const H_MERAK := 1.7
const H_ARA := 1.9
var h_kovala := 4.25

var durum := D.YOK
var farkinda := 0.0
var son_gorulen := Vector3.ZERO
var gorme_yok := 0.0
var bekle := 0.0
var bolge_noktalari: Array[Vector3] = []      # devriye noktalari (hikaye verir)
var soru_hakki := true
var saldirabilir := true
var dolap: Saklanma
var ajan: NavigationAgent3D
var model: Node3D
var anim: AnimationPlayer
var sahne_hedef := Vector3.INF
var sahne_hiz := 1.2
var _nefes: AudioStreamPlayer3D
var _anim_ad := ""
var _adim_yol := 0.0
var _tik := 0.0
var _takilma := 0.0
var _son_konum := Vector3.ZERO
var _ara_kalan := 0.0
var _ara_nokta: Array[Vector3] = []
var _gordu_sakladi := 0.0
var _kapi: Kapi
var _kendi_sesi := false     # kendi actigi/kirdigi kapinin gurultusunu duymaz
var _kapi_sure := 0.0
var _mirilti := 4.0
var _hiz := 0.0
var _merak_ses := 0.0
var _kovalama_suresi := 0.0
var _goz_isik: Array[MeshInstance3D] = []

func _ready() -> void:
	Oyun.yaratik = self
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON; set_notify_transform(true)
	collision_layer = 4; collision_mask = 1; floor_snap_length = 0.4; floor_max_angle = deg_to_rad(50)
	var s := CollisionShape3D.new(); var k := CapsuleShape3D.new(); k.radius = 0.26; k.height = 1.9; s.shape = k; s.position.y = 0.97; add_child(s)
	ajan = NavigationAgent3D.new(); ajan.path_desired_distance = 0.35; ajan.target_desired_distance = 0.5; ajan.path_height_offset = 0.0; ajan.path_max_distance = 1.5; ajan.radius = 0.3; add_child(ajan)
	if ResourceLoader.exists("res://modeller/karakter/yaratik.glb"):
		model = load("res://modeller/karakter/yaratik.glb").instantiate(); model.rotation.y = PI; add_child(model)    # govde -Z'ye bakar
		anim = model.find_child("AnimationPlayer", true, false)
		Malzeme.karakter(model, "yaratik")
	else: model = Node3D.new(); add_child(model)
	Oyun.gurultu.connect(_duydu)
	_nefes = Ses.dongu3("yaratik_nefes_loop", self, -8.0, 15.0, "Yaratik"); _nefes.position.y = 1.8
	gizle()

func goz() -> Vector3: return global_position + Vector3.UP * 1.95
func ileri() -> Vector3: return -global_basis.z
func etkin() -> bool: return durum != D.YOK
func avda() -> bool: return durum in [D.DEVRIYE, D.MERAK, D.KOVALA, D.ARA, D.DOLAP, D.KAPIDA]

var _nesil := 0      # gizle() artirir: yarida kalan yakalama/donma sahnesi yeni oyuna tasmaz
var _son_cizim := Vector3.ZERO
func _notification(n: int) -> void:
	# isinlanmalarda ara kareler eski yerden kaymasin (fizik yumusatmasi acik)
	if n != NOTIFICATION_TRANSFORM_CHANGED or not is_inside_tree(): return
	if global_position.distance_squared_to(_son_cizim) > 0.09: reset_physics_interpolation()
	_son_cizim = global_position

func gizle() -> void:
	_nesil += 1; set_physics_process(true)
	durum = D.YOK; visible = false; velocity = Vector3.ZERO; farkinda = 0.0; _nefes.stream_paused = true; global_position = Vector3(0, -60, 0)
	if is_instance_valid(Oyun.oyuncu): Oyun.oyuncu.korku = 0.0

func ortaya_cik(p: Vector3, yaw := 0.0, d := D.SAHNE) -> void:
	global_position = p; rotation = Vector3(0, yaw, 0); visible = true; velocity = Vector3.ZERO; farkinda = 0.0; _hiz = 0.0
	_nefes.stream_paused = false; durum = d; sahne_hedef = Vector3.INF; _kapi = null; bekle = 0.0; _son_konum = p
	if anim: anim.speed_scale = 1.0
	oynat("bekle-loop", 0.0)

func ava_basla(noktalar: Array[Vector3]) -> void:
	bolge_noktalari = noktalar; durum = D.DEVRIYE; bekle = 0.5; farkinda = 0.0; ajan.target_position = _nokta_sec()

func oynat(ad: String, gecis := 0.25, hiz := 1.0) -> void:
	if anim == null: return
	var g := ad
	if not anim.has_animation(g): g = ad.trim_suffix("-loop") if anim.has_animation(ad.trim_suffix("-loop")) else ad + "-loop"
	if not anim.has_animation(g): return
	anim.speed_scale = hiz
	if _anim_ad == ad and anim.is_playing(): return
	_anim_ad = ad; anim.play(g, gecis)

# ------------------------------------------------------------------ duyular
func _duydu(p: Vector3, yaricap: float, tur: String) -> void:
	if _kendi_sesi or not avda() or durum == D.DOLAP: return
	var m := global_position.distance_to(p)
	if m > yaricap * 1.6: return
	var yol := _yol_uzunlugu(p)
	if minf(yol, m * 1.7) > yaricap: return
	var yakin := 1.0 - minf(yol, m * 1.7) / yaricap
	if durum == D.KOVALA or (durum == D.KAPIDA and get_meta("onceki") == D.KOVALA):     # kovalarken kapidaysa da av surer
		if gorme_yok > 0.4 and tur != "sise": son_gorulen = p; ajan.target_position = p
		elif tur == "sise" and gorme_yok > 0.8: son_gorulen = p; ajan.target_position = p
		return
	farkinda = minf(farkinda + yakin * (0.22 if tur == "adim" else 0.3), 0.92)
	if tur == "adim" and yakin < 0.25 and durum == D.DEVRIYE and randf() < 0.5: return
	son_gorulen = p + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * (1.0 - yakin) * (0.3 if tur == "sise" else 1.4)
	if durum == D.ARA: ajan.target_position = son_gorulen; _ara_nokta.clear(); return
	if durum != D.MERAK: _merak_sesi(); bekle = 0.55
	durum = D.MERAK; ajan.target_position = son_gorulen

func _merak_sesi() -> void:
	if _merak_ses > 0.0: return
	_merak_ses = 5.0; Ses.cal3("yaratik_merak", goz(), 0.0, 24.0, 1.0, "Yaratik")

func _yol_uzunlugu(p: Vector3) -> float:
	var y := NavigationServer3D.map_get_path(get_world_3d().navigation_map, global_position, p, true)
	if y.size() < 2: return 999.0
	var t := 0.0
	for i in y.size() - 1: t += y[i].distance_to(y[i + 1])
	return t + y[y.size() - 1].distance_to(p)

func oyuncuyu_goruyor() -> bool:
	var o: Oyuncu = Oyun.oyuncu
	if o.durum == Oyuncu.Durum.SAKLI or o.durum == Oyuncu.Durum.OLU: return false
	var a := goz(); var g := o.goz_konumu(); var m := a.distance_to(g)
	if m > 22.0: return false
	if m > 1.3 and ileri().dot((g - a).normalized()) < (0.34 if durum != D.KOVALA else -0.1): return false
	var u := get_world_3d().direct_space_state
	for p: Vector3 in [g, o.global_position + Vector3.UP * 0.9, o.global_position + Vector3.UP * 0.35]:
		if u.intersect_ray(PhysicsRayQueryParameters3D.create(a, p, 1 | 16)).is_empty(): return true
	return false

func _duyu(dt: float) -> void:
	var o: Oyuncu = Oyun.oyuncu; var m := global_position.distance_to(o.global_position)
	var g := oyuncuyu_goruyor()
	if g:
		var v := o.gorunurluk(); var menzil := lerpf(3.5, 16.0, minf(v, 1.0))
		var artis := 0.0
		if m < 1.6: artis = 4.0
		elif m < menzil: artis = lerpf(2.6, 0.45, m / menzil)
		elif o.fener_acik and m < 20.0: artis = 0.25
		farkinda = minf(1.0, farkinda + artis * dt)
		if durum == D.KOVALA: gorme_yok = 0.0; son_gorulen = o.global_position
		elif farkinda >= 1.0: kovala()
		elif farkinda > 0.38 and durum in [D.DEVRIYE, D.ARA]: durum = D.MERAK; bekle = 0.7; son_gorulen = o.global_position; ajan.target_position = son_gorulen; _merak_sesi()
	else:
		gorme_yok += dt; farkinda = maxf(0.0, farkinda - dt * 0.11)
		if m < 1.05 and durum != D.KOVALA and o.durum == Oyuncu.Durum.SERBEST and absf(global_position.y - o.global_position.y) < 1.0 and _bos_hat(): farkinda = 1.0; kovala()
	# oyuncu tam goz onunde saklandiysa hatirla
	if o.durum == Oyuncu.Durum.SAKLI: _gordu_sakladi = maxf(0.0, _gordu_sakladi - dt * 0.02)
	else: _gordu_sakladi = 1.0 if (g and farkinda > 0.6) else maxf(0.0, _gordu_sakladi - dt * 0.7)

func _bos_hat() -> bool:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(global_position + Vector3.UP, Oyun.oyuncu.global_position + Vector3.UP * 0.7, 1 | 16)).is_empty()

# ------------------------------------------------------------------ ana dongu
func _physics_process(dt: float) -> void:
	if _yuz_isik and durum != D.YAKALA: _yuz_isik.visible = false
	if durum == D.YOK: return
	Oyun.dunya.karakter_katmani(model, global_position)
	_merak_ses = maxf(0.0, _merak_ses - dt)
	var o: Oyuncu = Oyun.oyuncu
	if avda() and o.durum != Oyuncu.Durum.OLU: _duyu(dt)
	var hh := 0.0
	match durum:
		D.SAHNE:
			if sahne_hedef != Vector3.INF:
				hh = sahne_hiz
				if _git(sahne_hedef, sahne_hiz, dt): sahne_hedef = Vector3.INF
			else: _dur(dt)
		D.DEVRIYE: hh = _devriye(dt)
		D.MERAK: hh = _merak(dt)
		D.KOVALA: hh = _kovala(dt)
		D.ARA: hh = _ara(dt)
		D.DOLAP: hh = _dolap(dt)
		D.KAPIDA: _kapida(dt)
		_: _dur(dt)
	_yercekimi(dt); move_and_slide()
	if hh > 0.0 and durum != D.KAPIDA: _takilma_bak(dt)
	_sesler(dt)
	if durum not in [D.YAKALA, D.DON] and _anim_ad not in ["ciglik", "egil_bak", "kapi_vur-loop"] or (durum == D.KOVALA and _hiz > 1.0): _yuru_anim()
	var m := global_position.distance_to(o.global_position)
	var kork := clampf(1.0 - m / 13.0, 0, 1) * (1.0 if durum == D.KOVALA else 0.75) if durum != D.SAHNE else 0.0
	if durum == D.KOVALA: kork = maxf(kork, 0.7)
	o.korku = move_toward(o.korku, kork, dt * 0.8)
	if durum in [D.MERAK, D.KOVALA, D.ARA] and m < 6.0 and o.fener_acik and randf() < 0.012: o.fener_titret(0.35)

func _yercekimi(dt: float) -> void:
	velocity.y = -0.5 if is_on_floor() else velocity.y - 14.0 * dt

func _yuru_anim() -> void:
	var h := Vector2(velocity.x, velocity.z).length()
	if h < 0.15: oynat("ara-loop" if durum in [D.ARA, D.MERAK] else "bekle-loop", 0.35)
	elif h < 2.6: oynat("yuru-loop", 0.3, clampf(h / Malzeme.hiz_yuru, 0.6, 2.2))
	else: oynat("kos-loop", 0.2, clampf(h / Malzeme.hiz_kos, 0.6, 1.6))

func _dur(dt: float) -> void:
	_hiz = move_toward(_hiz, 0.0, dt * 9.0); var y := Vector3(velocity.x, 0, velocity.z).move_toward(Vector3.ZERO, dt * 9.0); velocity.x = y.x; velocity.z = y.z

func don_bak(p: Vector3, dt: float, h := 6.0) -> void:
	var d := p - global_position; d.y = 0
	if d.length() > 0.05: rotation.y = lerp_angle(rotation.y, atan2(-d.x, -d.z), 1.0 - exp(-dt * h))

func _git(p: Vector3, hiz: float, dt: float) -> bool:
	if ajan.target_position.distance_to(p) > 0.25: ajan.target_position = p
	if ajan.is_navigation_finished() or global_position.distance_to(p) < 0.55: _dur(dt); return true
	var n := ajan.get_next_path_position(); var d := n - global_position; d.y = 0
	if _kapi_var_mi(): return false
	_hiz = move_toward(_hiz, hiz, dt * (7.0 if hiz > 3.0 else 3.0))
	var ist := d.normalized() * _hiz; var y := Vector3(velocity.x, 0, velocity.z).lerp(ist, 1.0 - exp(-dt * 9.0))
	velocity.x = y.x; velocity.z = y.z
	don_bak(global_position + d, dt, 9.0 if hiz > 3.0 else 5.0)
	return false

func _kapi_var_mi() -> bool:
	## yolun onundeki 1 m'yi kapali bir kanat kesiyorsa kapiyla ugrasir; yanindan gectigi kapiya dokunmaz
	var u := get_world_3d().direct_space_state; var yol := ajan.get_current_navigation_path()
	var a := global_position; var kalan := 1.0; var geri := 0.2
	for i in range(ajan.get_current_navigation_path_index(), yol.size()):
		var fark := yol[i] - a; fark.y = 0.0
		var l := minf(fark.length(), kalan)
		if l < 0.02: continue
		var d := fark.normalized(); var yan := d.cross(Vector3.UP) * 0.24
		for s: Vector3 in [Vector3.ZERO, yan, -yan]:
			var bas := a + Vector3.UP + s - d * geri
			var r := u.intersect_ray(PhysicsRayQueryParameters3D.create(bas, bas + d * (l + geri + 0.35), 16))
			var k := r.get("collider") as Kapi
			if k and not (k.acik_mi() or k.kirik or k._hareketli):
				_kapi = k; _kapi_sure = 0.0; set_meta("onceki", durum); durum = D.KAPIDA; velocity = Vector3.ZERO; _hiz = 0.0; return true
		a += d * l; kalan -= l; geri = 0.0
		if kalan <= 0.0: break
	return false

func _kapida(dt: float) -> void:
	## onundeki kapiyi acar; surguluyse yumruklar, izin varsa kirar
	_dur(dt); _kapi_sure += dt; don_bak(_kapi.mrk, dt, 10.0)
	var onceki: int = get_meta("onceki"); var av := onceki == D.KOVALA
	if _kapi.kilitli():
		if _kapi.yaratik_giremez or (_kapi.kilit != "" and not av):
			if _kapi_sure > 2.4: durum = D.ARA; _ara_kalan = 6.0; ajan.target_position = _nokta_sec(); _kapi = null
			return
		oynat("kapi_vur-loop", 0.15)
		if fmod(_kapi_sure, 0.72) < dt: _kapi.yumruk(); Oyun.oyuncu.sars(clampf(1.0 - global_position.distance_to(Oyun.oyuncu.global_position) / 10.0, 0, 0.5))
		if _kapi_sure > 3.6: _kendi_sesi = true; _kapi.kir(global_position); _kendi_sesi = false; _anim_ad = ""; durum = onceki as D; _kapi = null
	elif _kapi_sure > (0.28 if av else 0.55):
		_kendi_sesi = true; _kapi.ac(global_position, Kapi.Hiz.CARP if av else Kapi.Hiz.NORMAL); _kendi_sesi = false; durum = onceki as D; bekle = maxf(bekle, 0.12 if av else 0.5); _kapi = null

func _takilma_bak(dt: float) -> void:
	_takilma += dt
	if _takilma < 1.3: return
	if global_position.distance_to(_son_konum) < 0.25 and bekle <= 0.0:
		ajan.target_position = son_gorulen if durum == D.KOVALA else _nokta_sec()
		var g := NavigationServer3D.map_get_closest_point(get_world_3d().navigation_map, global_position + Vector3(randf_range(-0.6, 0.6), 0, randf_range(-0.6, 0.6)))
		if absf(g.y - global_position.y) < 0.6: global_position = g + Vector3.UP * 0.03
	_son_konum = global_position; _takilma = 0.0

func _nokta_sec() -> Vector3:
	## yonetmen: devriye noktalarinin yarisi oyuncunun cevresinden secilir, hemen dibinden degil
	if bolge_noktalari.is_empty(): return global_position
	var o: Vector3 = Oyun.oyuncu.global_position; var a := bolge_noktalari.duplicate(); a.shuffle()
	if randf() < 0.55:
		for p: Vector3 in a:
			var m := p.distance_to(o)
			if m > 2.5 and m < 8.0 and p.distance_to(global_position) > 2.0: return p
	for p: Vector3 in a: if p.distance_to(global_position) > 3.0: return p
	return a[0]

func _devriye(dt: float) -> float:
	if bekle > 0.0: bekle -= dt; _dur(dt); return 0.0
	if _git(ajan.target_position, H_DEVRIYE, dt): bekle = randf_range(1.8, 4.5); ajan.target_position = _nokta_sec()
	return H_DEVRIYE

func _merak(dt: float) -> float:
	if bekle > 0.0: bekle -= dt; _dur(dt); don_bak(son_gorulen, dt, 4.0); return 0.0
	if _git(son_gorulen, H_MERAK, dt): _aramaya_gec(9.0)
	return H_MERAK

func kovala() -> void:
	if durum == D.KOVALA: return
	if durum == D.KAPIDA:
		# kapiyla ugrasirken gorurse kapiyi birakmaz, acinca kovalar (yoksa her karede bastan baslayip kapida kalir)
		farkinda = 1.0; gorme_yok = 0.0; son_gorulen = Oyun.oyuncu.global_position
		if get_meta("onceki") != D.KOVALA: set_meta("onceki", D.KOVALA); _kovalama_suresi = 0.0; kovalama_basladi.emit()
		return
	durum = D.KOVALA; gorme_yok = 0.0; farkinda = 1.0; son_gorulen = Oyun.oyuncu.global_position; _kovalama_suresi = 0.0; bekle = 0.42
	Ses.cal3("yaratik_ciglik", goz(), 6.0, 60.0, 1.0, "Yaratik"); Ses.cal("sting", -7.0, 1.0, "Muzik"); Oyun.oyuncu.sars(0.35)
	oynat("ciglik", 0.12, 1.6); kovalama_basladi.emit()

func _kovala(dt: float) -> float:
	var o: Oyuncu = Oyun.oyuncu; _kovalama_suresi += dt
	if bekle > 0.0:
		bekle -= dt; _dur(dt); don_bak(o.global_position, dt, 8.0)
		if bekle <= 0.0: _anim_ad = ""
		return 0.0
	var m := global_position.distance_to(o.global_position)
	if gorme_yok < 0.35 or (gorme_yok < 1.6 and o.durum != Oyuncu.Durum.SAKLI): son_gorulen = o.global_position      # kisa sure onseziyle izler
	if o.durum == Oyuncu.Durum.SAKLI and _gordu_sakladi > 0.45:
		dolap = o.saklanma_yeri as Saklanma; durum = D.DOLAP; ajan.target_position = dolap.cikis.global_position; return h_kovala
	if saldirabilir and m < 1.12 and absf(o.global_position.y - global_position.y) < 1.2 and o.durum in [Oyuncu.Durum.SERBEST, Oyuncu.Durum.ASIYOR] and _bos_hat(): _yakala(); return 0.0
	# insafli kovalama: cok uzaksa hizlanir, dibindeyse az yavaslar
	var hz := h_kovala * (1.12 if m > 9.0 else (0.94 if m < 2.2 else 1.0))
	if _git(son_gorulen, hz, dt) and gorme_yok > 0.8: _kovalama_bitir()
	elif gorme_yok > 7.0: _kovalama_bitir()
	return hz

func _kovalama_bitir() -> void: kovalama_bitti.emit(); farkinda = 0.55; _aramaya_gec(20.0)

func _aramaya_gec(sure: float) -> void:
	durum = D.ARA; _ara_kalan = sure; _ara_nokta.clear(); bekle = randf_range(0.8, 1.6)
	Ses.cal3("yaratik_hirilti", goz(), -2.0, 22.0, 1.0, "Yaratik")
	var u := get_tree().get_nodes_in_group("saklanma"); u.sort_custom(func(a, b): return a.global_position.distance_to(son_gorulen) < b.global_position.distance_to(son_gorulen))
	for s: Saklanma in u.slice(0, 3):
		if s.global_position.distance_to(son_gorulen) < 7.0 and absf(s.global_position.y - son_gorulen.y) < 1.5: _ara_nokta.append(s.cikis.global_position)
	for i in 3:
		var p := NavigationServer3D.map_get_closest_point(get_world_3d().navigation_map, son_gorulen + Vector3(randf_range(-4, 4), 0, randf_range(-4, 4)))
		if absf(p.y - son_gorulen.y) < 1.2: _ara_nokta.append(p)
	_ara_nokta.shuffle()

func _ara(dt: float) -> float:
	_ara_kalan -= dt
	if bekle > 0.0:
		bekle -= dt; _dur(dt)
		# dolabin onunde dururken nefes sesi duyarsa acar
		var o: Oyuncu = Oyun.oyuncu
		if o.durum == Oyuncu.Durum.SAKLI and not o.nefes_tutuyor and global_position.distance_to(o.saklanma_yeri.cikis.global_position) < 1.5:
			farkinda += dt * 0.42
			if farkinda >= 1.0: dolap = o.saklanma_yeri; durum = D.DOLAP; ajan.target_position = dolap.cikis.global_position
		return 0.0
	if _ara_kalan <= 0.0: durum = D.DEVRIYE; farkinda = 0.2; ajan.target_position = _nokta_sec(); return 0.0
	if _ara_nokta.is_empty(): _ara_nokta.append(_nokta_sec())
	if _git(_ara_nokta[0], H_ARA, dt):
		_ara_nokta.pop_front(); bekle = randf_range(1.4, 2.8)
		for s: Saklanma in get_tree().get_nodes_in_group("saklanma"):
			if s.cikis.global_position.distance_to(global_position) < 0.9: _dolaptan_acil(s); don_bak(s.global_transform * Vector3(YUZ_YANA if s.tur == "dolap" else 0.0, 0, 0), 1.0, 9.0); oynat("egil_bak", 0.3); bekle = 3.2; _yari_egil(s); get_tree().create_timer(3.0, false).timeout.connect(func(): if _anim_ad == "egil_bak": _anim_ad = "")
	return H_ARA

const YUZ_YANA := 0.38      # kapaklarin orta diregi ortadaki yuzu icerden gizliyor: yaratik yana kayip panjurdan bakar
func _dolaptan_acil(s: Saklanma) -> void:
	## yuzu panjurun hemen onunde kalacak yere gecer (yari egik durusta bas govdenin 0,36 m onunde)
	if s.tur != "dolap": return
	var geri := s.global_transform * Vector3(YUZ_YANA, 0, 1.2); geri.y = global_position.y
	_kay(geri, 0.35)

func _yari_egil(s: Saklanma) -> void:
	## yataga tam egilir; dolapta yuz panjur hizasinda (1,6 m) kalsin diye egilme yarida durur
	if s.tur == "dolap": get_tree().create_timer(0.75, false).timeout.connect(func(): if _anim_ad == "egil_bak": anim.pause())

func _kay(p: Vector3, sure: float) -> void:
	create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).tween_property(self, "global_position", p, sure).set_trans(Tween.TRANS_SINE)

func _dolap(dt: float) -> float:
	var o: Oyuncu = Oyun.oyuncu
	if o.durum != Oyuncu.Durum.SAKLI: kovala(); return 0.0
	if _git(dolap.cikis.global_position, h_kovala if _gordu_sakladi > 0.4 else H_ARA, dt):
		dolap.zorla_ac(); dolap.bosalt(); _yakala()
	return H_ARA

# ------------------------------------------------------------------ yakalama ve soru
const SORULAR := [
	{"ses": "g_01", "soru": "Kimsin?", "cevap": [["Yusuf.", "c_04"], ["Yusuf Karaca.", "c_01"], ["Kimse değilim.", ""]]},
	{"ses": "g_02", "soru": "Nereden gelirsin?", "cevap": [["Karaağaç'tan.", "c_02"], ["Ninemin evinden.", "c_05"], ["Yoldan.", ""]]},
	{"ses": "g_01", "soru": "Kimsin?", "cevap": [["Bir babayım.", ""], ["Bu evin torunu.", ""], ["Karayollarından bir işçi.", ""]]},
	{"ses": "g_02", "soru": "Nereden gelirsin?", "cevap": [["Uzaktan.", ""], ["Karanlıktan.", ""], ["Evimden.", ""]]},
]
var _soru_sira := 0
var _soruyor := false
var _yuz_isik: OmniLight3D      # yakalanma karanlikta olsa da yuz gorunur

func _yakala() -> void:
	var o: Oyuncu = Oyun.oyuncu; var n := _nesil
	durum = D.YAKALA; velocity = Vector3.ZERO; _hiz = 0.0
	o.durum = Oyuncu.Durum.SAHNE; o.velocity = Vector3.ZERO; o._sekil.disabled = false
	var d := (o.global_position - global_position); d.y = 0; d = d.normalized() if d.length() > 0.05 else -global_basis.z
	# "yakala" sonunda gozler govdenin 0.85 m onunde, 1.58 m yukarida: yuz kameraya 40 cm kala durur
	var kam := o.kamera.global_position; var zemin := o.global_position.y; o.comelmis = false; o._comel_kilit = false; o.nefes_tutuyor = false
	var sy := o.saklanma_yeri as Saklanma
	if sy:
		zemin = sy.cikis.global_position.y      # saklanirken oyuncunun ayagi goz yuksekligine gore asagida durur
		if sy.tur != "dolap":      # yatagin altindan cekip ayaga diker
			var disa := sy.cikis.global_position - sy.global_position; disa.y = 0; disa = disa.normalized(); d = -disa
			kam = sy.cikis.global_position - disa * 0.35 + Vector3.UP * Oyuncu.GOZ
			create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).tween_property(o, "global_position", kam - Vector3.UP * Oyuncu.GOZ, 0.28)
	create_tween().tween_property(o, "_goz", Oyuncu.GOZ, 0.3)      # comelikken yakalaninca ayaga cekilir: yaratik zemine gomulmez
	global_position = Vector3(kam.x - d.x * 1.25, zemin + Oyuncu.GOZ - 1.62, kam.z - d.z * 1.25); rotation.y = atan2(-d.x, -d.z)
	Ses.cal3("yaratik_yakala", goz(), 4.0, 40.0, 1.0, "Yaratik"); Ses.cal("sting", -3.0, 1.0, "Muzik"); Ses.cal("oyuncu_irkilme", -5.0); o.sars(0.9)
	oynat("yakala", 0.08)
	if _yuz_isik == null:
		_yuz_isik = OmniLight3D.new(); _yuz_isik.omni_range = 1.7; _yuz_isik.light_energy = 0.55; _yuz_isik.light_color = Color(0.86, 0.90, 1.0); _yuz_isik.light_volumetric_fog_energy = 0.0; add_child(_yuz_isik); _yuz_isik.position = Vector3(0.42, 1.95, -1.35)
	_yuz_isik.visible = true
	yakaladi.emit()
	var atilis := get_tree().create_timer(0.9, false)
	while atilis.time_left > 0.0:
		if Oyun.arayuz._okunuyor: Oyun.arayuz._okundu.emit()      # acik not yuzun onunde kalmaz
		o.bakis_hedefle(yuz(), 2.4); await get_tree().physics_frame      # yuz atilirken yer degistirir
		if n != _nesil: return
	if soru_hakki and Oyun.kural_biliniyor:
		soru_hakki = false
		var s: Dictionary = SORULAR[_soru_sira % SORULAR.size()]; _soru_sira += 1
		Ses.bogukluk_hedef = 0.7; Ses.konus(s.ses)
		_soruyor = true; _soru_durusu(n)
		var sec: int = await Oyun.arayuz.sec(s.cevap.map(func(c): return c[0]), 6.5, s.soru)
		Ses.bogukluk_hedef = 0.0; _soruyor = false
		if n != _nesil: return
		if sec >= 0 and "kara" in (s.cevap[sec][0] as String).to_lower():
			if s.cevap[sec][1] != "": Ses.konus(s.cevap[sec][1])
			await _don(7.5); return
		await Ses.konus("g_05")
		if n != _nesil: return
	oynat("ciglik", 0.05, 1.8); Ses.cal3("yaratik_ciglik", yuz(), 9.0, 40.0, 1.0, "Yaratik"); o.sars(1.4)
	var ciglik := get_tree().create_timer(0.55, false)
	while ciglik.time_left > 0.0:
		o.bakis_hedefle(yuz(), 2.4); await get_tree().physics_frame
		if n != _nesil: return
	o.bakis_hedefle(Vector3.INF); o.ol()

func _soru_durusu(n: int) -> void:
	## soru boyunca yuz kameranin karsisinda kalir: atilisin yuzu dik tutan ani, hafif soluma ile
	var o: Oyuncu = Oyun.oyuncu; var yer0 := global_position; var a0 := anim.current_animation_position if anim else 0.0; var t := 0.0
	while _soruyor and n == _nesil and durum == D.YAKALA:
		t += get_physics_process_delta_time(); var k := smoothstep(0.0, 0.45, t)
		if anim: anim.speed_scale = 0.0; anim.seek(lerpf(a0, 0.70 + sin(t * 1.9) * 0.025, k), true)
		global_position = yer0 + global_basis.z * 0.16 * k + Vector3.UP * sin(t * 1.9) * 0.006
		o.bakis_hedefle(yuz() - Vector3.UP * 0.16, 1.4)      # yuz ekranin ust yarisinda, cevaplar altinda
		await get_tree().physics_frame

func yuz() -> Vector3:
	var i := model.find_child("Skeleton3D", true, false) as Skeleton3D
	if i:
		for ad in ["head", "Head", "kafa", "bas"]:
			var b := i.find_bone(ad)
			if b >= 0: return i.global_transform * i.get_bone_global_pose(b).origin + Vector3.UP * 0.08
	return goz()

func _don(sure: float) -> void:
	var o: Oyuncu = Oyun.oyuncu; var n := _nesil
	durum = D.DON; oynat("don", 0.4); Ses.cal3("yaratik_kemik", goz(), 0.0, 20.0, 1.0, "Yaratik")
	o.bakis_hedefle(Vector3.INF)
	var s := o.saklanma_yeri as Saklanma
	Ses.bogukluk_hedef = 0.0; o.durum = Oyuncu.Durum.SERBEST; o.nefes = 1.0; kovalama_bitti.emit()
	if s: _saklandigi_yerden_cikar(o, s)
	Oyun.arayuz.dusun("Kaç!")
	await get_tree().create_timer(sure, false).timeout      # duraklatinca sure islemez
	if durum != D.DON or n != _nesil: return
	son_gorulen = o.global_position; farkinda = 0.5; _anim_ad = ""; _aramaya_gec(14.0); bekle = 0.4

func _saklandigi_yerden_cikar(o: Oyuncu, s: Saklanma) -> void:
	## yatak altinda ayaklar zeminin altindadir: cikis noktasina alinmazsa oyuncu dunyadan duser.
	## Donan yaratik de cikis noktasinin dibinde kalmasin diye geri cekilir.
	var p := s.cikis.global_position; var geri := global_position - p; geri.y = 0.0
	if geri.length() < 1.25:
		var yon := geri.normalized() if geri.length() > 0.05 else s.global_basis.z
		var uzay := get_world_3d().direct_space_state; var harita := get_world_3d().navigation_map
		for aci in [0.0, 0.7, -0.7, 1.5, -1.5, 2.4, -2.4, PI]:
			var q := NavigationServer3D.map_get_closest_point(harita, p + yon.rotated(Vector3.UP, aci) * 1.35)
			if absf(q.y - p.y) < 0.5 and Vector2(q.x - p.x, q.z - p.z).length() > 1.05 and uzay.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP, q + Vector3.UP, 1 | 16)).is_empty():
				_kay(q, 0.5); break
	s.bosalt(); o.cik(p)

# ------------------------------------------------------------------ sesler
func _sesler(dt: float) -> void:
	var h := Vector2(velocity.x, velocity.z).length()
	_adim_yol += h * dt
	if _adim_yol > (0.78 if h < 2.6 else 1.35) and h > 0.2:
		_adim_yol = 0.0
		var dis := global_position.y > -0.8 and absf(global_position.x) > 7.4 and global_position.x > -31.5
		if dis: Ses.cal3("adim_kar", global_position, 2.0, 26.0, 0.72, "Yaratik")
		else: Ses.cal3("yaratik_adim", global_position, 1.0 if h < 2.6 else 6.0, 24.0 if h < 2.6 else 38.0, randf_range(0.92, 1.05), "Yaratik")
		if Oyun.arayuz: Oyun.arayuz.dalga(global_position)
		if h > 3.0: Oyun.oyuncu.sars(0.20 * clampf(1.0 - global_position.distance_to(Oyun.oyuncu.global_position) / 6.0, 0, 1))
	_mirilti -= dt
	if _mirilti <= 0.0 and durum in [D.DEVRIYE, D.ARA, D.MERAK]:
		_mirilti = randf_range(5.0, 11.0); Ses.cal3(["yaratik_hirilti", "yaratik_kemik", "yaratik_fisilti"].pick_random(), goz(), -5.0, 18.0, 1.0, "Yaratik")
