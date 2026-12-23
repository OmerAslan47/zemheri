extends "res://test/film.gd"
## film.gd'nin sik ve buyuk kareli hali: son gorsel denetim. --cikti=klasor --bas=N --bit=N --son=a|b
var _t := 0.0
func _process(dt: float) -> void:
	_gecen = -1e9; super(dt)
	_t += dt
	if y == null or o == null: return
	var v := y.goz() - o.kamera.global_position
	var goruyor := y.visible and v.length() < 25.0 and v.normalized().dot(-o.kamera.global_basis.z) > 0.8
	if _t < (0.9 if goruyor else 2.2): return
	_t = 0.0; _sira += 1
	get_viewport().get_texture().get_image().save_jpg("%s/%04d_b%d%s.jpg" % [_klasor, _sira, Oyun.bolum, "_y" if goruyor else ""], 0.88)
