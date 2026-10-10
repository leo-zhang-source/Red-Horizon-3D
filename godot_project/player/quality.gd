extends CanvasLayer

## Runtime quality switch, defaulting to full quality.
##
## Measured on this machine at a maximised 3420x1932 window: every preset, including
## full resolution with SSAO, MSAA and six shadow casters, sits at the same ~145 fps
## ceiling, so there is headroom to spare. The only real cost is a ~3.5 s shader
## compilation stall right after load (19 frames over 50 ms), which no preset avoids.
## The presets exist for weaker hardware and for larger displays.
##
## F1 cycles presets, F2 toggles the readout.

const PRESETS := [
	{"name": "低", "scale": 0.45, "ssao": false, "msaa": false, "glow": false,
	 "fog": false, "shadows": 1},
	{"name": "中", "scale": 0.60, "ssao": false, "msaa": false, "glow": true,
	 "fog": true, "shadows": 3},
	{"name": "高", "scale": 0.80, "ssao": false, "msaa": true, "glow": true,
	 "fog": true, "shadows": 6},
	{"name": "原始", "scale": 1.00, "ssao": true, "msaa": true, "glow": true,
	 "fog": true, "shadows": 6},
]
## Which lights keep their shadow when the preset allows fewer than all of them.
const SHADOW_PRIORITY := ["Mars_LowSun", "Mars_Entrance_Key", "Aircraft_Service_Key",
	"West_RoofBreach_Daylight", "Lamp_Area_-9_-7", "Lamp_Area_9_-7"]

@export var start_preset := 3

var _index := 0
var _label: Label
var _env: Environment
var _lights: Array[Light3D] = []
var _accum := 0.0
var _ticks := 0


func _ready() -> void:
	layer = 10
	_label = Label.new()
	_label.position = Vector2(16, 12)
	_label.add_theme_font_size_override("font_size", 18)
	_label.add_theme_color_override("font_color", Color(1, 1, 1, 0.85))
	_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	_label.add_theme_constant_override("outline_size", 6)
	add_child(_label)

	var world := get_parent()
	var we := world.get_node_or_null("WorldEnvironment") as WorldEnvironment
	if we:
		_env = we.environment
	for n in world.get_children():
		if n is Light3D:
			_lights.append(n)
	_index = clampi(start_preset, 0, PRESETS.size() - 1)
	_apply()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_F1:
			_index = (_index + 1) % PRESETS.size()
			_apply()
		elif event.physical_keycode == KEY_F2:
			_label.visible = not _label.visible


func _apply() -> void:
	var p: Dictionary = PRESETS[_index]
	var vp := get_viewport()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = p.scale
	vp.msaa_3d = Viewport.MSAA_2X if p.msaa else Viewport.MSAA_DISABLED
	if _env:
		_env.ssao_enabled = p.ssao
		_env.glow_enabled = p.glow
		_env.fog_enabled = p.fog
	var budget: int = p.shadows
	for l in _lights:
		var rank := SHADOW_PRIORITY.find(l.name)
		l.shadow_enabled = rank >= 0 and rank < budget
	_accum = 0.0
	_ticks = 0


func _process(delta: float) -> void:
	_accum += delta
	_ticks += 1
	if _ticks < 20:
		return
	var fps := _ticks / _accum
	_accum = 0.0
	_ticks = 0
	var p: Dictionary = PRESETS[_index]
	var win := DisplayServer.window_get_size()
	_label.text = "画质 %s  |  窗口 %dx%d  内部 %dx%d  |  %.0f fps  |  F1 切换  F2 隐藏" % [
		p.name, win.x, win.y, int(win.x * p.scale), int(win.y * p.scale), fps]
