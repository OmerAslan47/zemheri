class_name Saklanma
extends StaticBody3D
## Dolap ya da yatak alti. goz: icerideki kamera konumu, cikis: cikilan nokta (dunya uzayi)

var tur := "dolap"
var goz: Marker3D
var cikis: Marker3D
var kanatlar: Array[Node3D] = []
var ac_aci := 1.75
var dolu := false
var sinir := Vector2(0.75, 0.45)
var _mesgul := false

static func kur(ebeveyn: Node3D, tur_: String, model: Node3D, boyut: Vector3, goz_yerel: Vector3, cikis_yerel: Vector3) -> Saklanma:
	## yerel eksen: on yuz +Z
	var s := Saklanma.new(); s.tur = tur_; s.collision_layer = 8 | (1 if tur_ == "dolap" else 0); s.collision_mask = 0
	ebeveyn.add_child(s)
	if model:
		s.add_child(model)
		for ad in ["kapi_sol", "kapi_sag"]:
			var n := model.find_child(ad, true, false) as Node3D
			if n: s.kanatlar.append(n)
	var c := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = boyut; c.shape = b; c.position.y = boyut.y / 2; s.add_child(c)
	s.goz = Marker3D.new(); s.add_child(s.goz); s.goz.position = goz_yerel; s.goz.rotation.y = PI       # kamera -Z bakar, on yuz +Z
	s.cikis = Marker3D.new(); s.add_child(s.cikis); s.cikis.position = cikis_yerel
	s.add_to_group("saklanma"); s.set_meta("tip", "ahsap")
	return s

func merkez() -> Vector3: return global_position + Vector3.UP * (1.0 if tur == "dolap" else 0.3)
func etkilesim_bilgi() -> Dictionary:
	if _mesgul: return {}
	if not dolu and is_instance_valid(Oyun.oyuncu) and Oyun.oyuncu.tasiyor: return {}      # Elif kucaktayken saklanilmaz
	return {"metin": "Çık"} if dolu else {"metin": "Saklan"}

func etkiles(o: Oyuncu) -> void:
	if _mesgul or (not dolu and o.tasiyor): return
	_mesgul = true
	if not dolu:
		dolu = true; _kanat(true); await get_tree().create_timer(0.22, false).timeout
		if not dolu: return      # bu arada bolum yeniden kuruldu
		if tur != "dolap": Ses.cal("kumas", -6.0)
		await o.saklan(self, goz.global_transform, sinir); _kanat(false)
	else:
		_kanat(true); await get_tree().create_timer(0.15, false).timeout
		await o.cik(cikis.global_position); dolu = false; _kanat(false)
	_mesgul = false

func zorla_ac() -> void:     # yaratik dolabi acar
	_kanat(true, 0.25)
func bosalt() -> void: dolu = false; _mesgul = false
func sifirla() -> void:      # bolum yeniden kurulurken: bos ve kapaklar kapali
	bosalt()
	for k in kanatlar: k.rotation.y = 0.0

func _kanat(a: bool, sure := 0.45) -> void:
	if tur != "dolap": return
	Ses.cal3("dolap_ac" if a else "dolap_kapat", merkez(), -7.0); Oyun.ses_cikar(merkez(), 3.5, "dolap")
	for i in kanatlar.size():
		create_tween().tween_property(kanatlar[i], "rotation:y", (ac_aci * (-1.0 if kanatlar[i].name == "kapi_sol" else 1.0)) if a else 0.0, sure).set_trans(Tween.TRANS_SINE)
