extends "res://test/pilot.gd"
## Pilotu pencerede oynatir ve goruntu alir (sahne denetimi). --cikti=klasor  (pilot argumanlari da gecerli)
var _klasor := ""
var _gecen := 0.0
var _sira := 0

func _ready() -> void:
	_klasor = get_parent().arg.get("cikti", "user://film"); DirAccess.make_dir_recursive_absolute(_klasor)
	super()

func _process(dt: float) -> void:
	super(dt)
	_gecen += dt
	if y == null or o == null: return
	var v := y.goz() - o.kamera.global_position
	var goruyor := y.visible and v.length() < 25.0 and v.normalized().dot(-o.kamera.global_basis.z) > 0.8
	if _gecen < (1.2 if goruyor else 3.5): return
	_gecen = 0.0; _sira += 1
	var im := get_viewport().get_texture().get_image(); im.resize(640, 360)
	im.save_jpg("%s/%04d_b%d%s.jpg" % [_klasor, _sira, Oyun.bolum, "_y" if goruyor else ""], 0.85)
