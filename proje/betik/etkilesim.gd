class_name Etkilesim
extends StaticBody3D
## Bakilip E ile kullanilan her sey. islem: Callable(oyuncu)

signal kullanildi
var metin := ""
var basili := 0.0
var aktif := true
var tek := false
var islem := Callable()
var mrk := Vector3.ZERO

static func kur(ebeveyn: Node3D, konum: Vector3, boyut: Vector3, yazi: String, is_: Callable, bas := 0.0, tek_sefer := false) -> Etkilesim:
	var e := Etkilesim.new(); e.collision_layer = 8; e.collision_mask = 0; e.metin = yazi; e.islem = is_; e.basili = bas; e.tek = tek_sefer
	var s := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = boyut; s.shape = b; e.add_child(s)
	ebeveyn.add_child(e); e.position = konum
	return e

func merkez() -> Vector3: return global_position
func etkilesim_bilgi() -> Dictionary:
	return {"metin": metin, "basili": basili} if aktif and metin != "" and is_visible_in_tree() else {}
func etkiles(o: Oyuncu) -> void:
	if not aktif: return
	if tek: aktif = false
	if islem.is_valid(): islem.call(o)
	kullanildi.emit()
