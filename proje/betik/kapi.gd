class_name Kapi
extends AnimatableBody3D
## Menteseli kapi. Her zaman acandan uzaga acilir; hareket ederken oyuncuyu itmez.

signal acildi
signal kapandi
signal denendi

enum Hiz { YAVAS, NORMAL, CARP }

var ad := ""
var tur := "ic"
var kilit := ""            # envanterdeki anahtar adi
var surgulu := false
var kapali_mesaj := ""     # hikaye kilidi: denince gosterilir
var tek_yon := 0
var aci := 0.0
var gen := 0.9
var yuk := 2.08
var eksen := "x"
var mrk := Vector3.ZERO
var yaratik_giremez := false
var kirik := false
var aktif_mi := true         # false: sahne sirasinda kullanilamaz
var surgu_node: Node3D
var _taban := 0.0
var _tw: Tween
var _hareketli := false
var _sekil: CollisionShape3D

func kur(v: Dictionary, model: Node3D) -> void:
	ad = v.ad; tur = v.tur; kilit = v.kilit; gen = v.gen; yuk = v.yuk; eksen = v.eksen
	mrk = Vector3(v.merkez[0], v.merkez[1] + 1.0, v.merkez[2])
	name = "Kapi_" + ad
	collision_layer = 16; collision_mask = 0; sync_to_physics = false
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	var yon := Vector3(0, 0, -v.taraf) if eksen == "x" else Vector3(-v.taraf, 0, 0)
	_taban = atan2(-yon.z, yon.x)
	position = Vector3(v.mentese[0], v.mentese[1], v.mentese[2]) + yon * 0.006
	rotation.y = _taban
	add_child(model)
	# golgeyi kanadin icindeki dolu levha verir: tahta aralarindan isik sizip duvarda tirtikli cizgi yapiyordu
	for m: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false): m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var g := MeshInstance3D.new(); var gm := BoxMesh.new(); gm.size = Vector3(gen - 0.02, yuk - 0.03, 0.016); gm.subdivide_width = 7; gm.subdivide_height = 17; g.mesh = gm      # bolme: cift parabol golgede buyuk ucgen egri duser
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; g.position = Vector3(gen / 2 - 0.006, yuk / 2, 0); model.add_child(g)
	_sekil = CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = Vector3(gen - 0.02, yuk - 0.02, 0.06); _sekil.shape = b
	_sekil.position = Vector3(gen / 2 - 0.006, yuk / 2, 0); add_child(_sekil)
	if tur in ["on", "arka", "tahta", "ahir"]: tek_yon = v.ac

func merkez() -> Vector3: return global_transform * Vector3(gen * 0.72, 1.05, 0)
func acik_mi() -> bool: return absf(aci) > 0.5
func kilitli() -> bool: return surgulu or kapali_mesaj != "" or kilit != ""

func etkilesim_bilgi() -> Dictionary:
	if _hareketli or kirik or not aktif_mi: return {}
	if surgulu: return {"metin": "Sürgüyü çek", "basili": 0.7}
	if kilit != "" and Oyun.var_mi(kilit): return {"metin": "Kilidi aç", "basili": 0.6}
	return {"metin": "Kapat" if acik_mi() else "Aç"}

func etkiles(o: Oyuncu) -> void:
	if surgulu:
		surgulu = false; Ses.cal3("surgu_cek", merkez(), 0.0); Oyun.ses_cikar(merkez(), 5.0, "kapi"); _surgu_goster(); denendi.emit(); return
	if kapali_mesaj != "":
		Ses.cal3("kapi_kilitli", merkez(), -2.0); Oyun.arayuz.dusun(kapali_mesaj); denendi.emit(); _titret(); return
	if kilit != "":
		if Oyun.var_mi(kilit): Ses.cal3("kilit_ac", merkez(), 0.0); kilit = ""; Oyun.ses_cikar(merkez(), 4.0, "kapi"); return
		Ses.cal3("kapi_kilitli", merkez(), -2.0); Oyun.ses_cikar(merkez(), 5.0, "kapi"); denendi.emit(); _titret(); return
	if acik_mi(): kapat(Hiz.YAVAS if o.comelmis else Hiz.NORMAL)
	else: ac(o.global_position, Hiz.YAVAS if o.comelmis else Hiz.NORMAL)

func surgule() -> void:
	surgulu = true; Ses.cal3("surgu_it", merkez(), 2.0); _surgu_goster()
func _surgu_goster() -> void:
	if surgu_node: create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS).tween_property(surgu_node, "position:x", gen - (0.02 if surgulu else 0.20), 0.18)

func yon_isareti(kimden: Vector3) -> float:
	var nrm := Vector3(1, 0, 0) if eksen == "x" else Vector3(0, 0, 1)
	var uc := Basis(Vector3.UP, _taban + PI / 2) * Vector3(1, 0, 0)       # +90 derece donunce kanadin ucu
	var ist := float(tek_yon) if tek_yon != 0 else -signf((kimden - mrk).dot(nrm))
	if ist == 0.0: ist = 1.0
	return 1.0 if uc.dot(nrm) * ist > 0 else -1.0

func ac(kimden: Vector3, hiz := Hiz.NORMAL, derece := 100.0) -> void:
	if kirik: return
	var h := yon_isareti(kimden) * deg_to_rad(derece)
	match hiz:
		Hiz.YAVAS: Ses.cal3("kapi_ac", merkez(), -13.0, 14.0, 0.92); Oyun.ses_cikar(merkez(), 2.0, "kapi"); _dondur(h, 1.55, Tween.TRANS_SINE)
		Hiz.NORMAL: Ses.cal3("kapi_ac", merkez(), -4.0); Oyun.ses_cikar(merkez(), 6.0, "kapi"); _dondur(h, 0.95, Tween.TRANS_QUAD)
		Hiz.CARP: Ses.cal3("kapi_hizli", merkez(), 2.0, 40.0); Oyun.ses_cikar(merkez(), 15.0, "kapi"); _dondur(h, 0.30, Tween.TRANS_BACK)
	acildi.emit()

func kapat(hiz := Hiz.NORMAL) -> void:
	if kirik: return
	var sure: float = [1.4, 0.75, 0.22][hiz]
	if hiz == Hiz.CARP: Ses.cal3("kapi_carp", merkez(), 4.0, 45.0); Oyun.ses_cikar(merkez(), 16.0, "kapi")
	_dondur(0.0, sure, Tween.TRANS_SINE if hiz != Hiz.CARP else Tween.TRANS_QUAD)
	if hiz != Hiz.CARP:
		await get_tree().create_timer(sure * 0.86).timeout
		Ses.cal3("kapi_kapat", merkez(), -14.0 if hiz == Hiz.YAVAS else -5.0); Oyun.ses_cikar(merkez(), 1.5 if hiz == Hiz.YAVAS else 5.0, "kapi")
	kapandi.emit()

func ayarla(derece: float) -> void:   # animasyonsuz
	if _tw: _tw.kill()
	aci = deg_to_rad(derece) * yon_isareti(mrk + (Vector3(1, 0, 0) if eksen == "x" else Vector3(0, 0, 1))); rotation.y = _taban + aci; _hareketli = false
	reset_physics_interpolation()

func kir(kimden: Vector3) -> void:
	if kirik: return
	surgulu = false; kilit = ""; kapali_mesaj = ""; Ses.cal3("kapi_kirilma", merkez(), 6.0, 60.0); Oyun.ses_cikar(merkez(), 25.0, "kirilma")
	_dondur(yon_isareti(kimden) * 1.9, 0.22, Tween.TRANS_BACK); kirik = true

func _titret() -> void:
	var t := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	for i in 5: t.tween_property(self, "rotation:y", _taban + aci + (0.012 if i % 2 == 0 else -0.008), 0.045)
	t.tween_property(self, "rotation:y", _taban + aci, 0.05)

func yumruk() -> void:
	Ses.cal3("kapi_yumruk", merkez(), 4.0, 50.0); _titret()

func _dondur(h: float, sure: float, gecis: int) -> void:
	if _tw: _tw.kill()
	_hareketli = true
	if is_instance_valid(Oyun.oyuncu): Oyun.oyuncu.add_collision_exception_with(self)
	_tw = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	_tw.tween_method(func(a: float): aci = a; rotation.y = _taban + a, aci, h, sure).set_trans(gecis).set_ease(Tween.EASE_OUT if gecis == Tween.TRANS_BACK else Tween.EASE_IN_OUT)
	_tw.tween_callback(_dondu)

func _dondu() -> void:
	_hareketli = false
	# oyuncu kanadin icindeyse carpismayi cikana kadar kapali tut
	while is_instance_valid(Oyun.oyuncu) and not _hareketli and _oyuncu_icinde(): await get_tree().physics_frame
	if is_instance_valid(Oyun.oyuncu) and not _hareketli: Oyun.oyuncu.remove_collision_exception_with(self)

func _oyuncu_icinde() -> bool:
	var p := global_transform.affine_inverse() * Oyun.oyuncu.global_position
	return p.x > -0.32 and p.x < gen + 0.32 and absf(p.z) < 0.34 and p.y > -1.8 and p.y < yuk
