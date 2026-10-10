extends Node3D
## Stage 1 inspection only; the ground player and boarding arrive in Stage 2.
signal intro_finished
@export_range(1.0, 20.0) var inspection_move_speed := 6.0
@export_range(0.0005, 0.01) var mouse_sensitivity := 0.002
@export_range(40.0, 90.0) var inspection_fov := 62.0
@export_range(0.0, 2.0) var ambient_energy := 0.55
@export_range(0.0, 4.0) var inspection_light_energy := 1.0
@onready var camera: Camera3D = $InspectionCamera
var aircraft_root: Node3D
var references: Dictionary
var _looking := false

func _ready() -> void:
	references = JSON.parse_string(FileAccess.get_file_as_string("res://场景/机库开场3D/data/v06_reference.json"))
	aircraft_root = $V06Model.find_child("Aircraft_Root_Gameplay", true, false) as Node3D
	assert(aircraft_root != null)
	camera.fov = inspection_fov
	camera.near = 0.05
	camera.far = 400.0
	_build_lighting()
	_build_labels()
	set_view(0)

func vector(values: Array) -> Vector3:
	return Vector3(values[0], values[1], values[2])

func set_view(index: int) -> void:
	var preset: Dictionary = references.inspection_views[index]
	camera.position = vector(preset.position)
	camera.look_at(vector(preset.target), Vector3.UP)

func _build_lighting() -> void:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.12, 0.075, 0.055)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.75, 0.8, 0.9)
	environment.ambient_light_energy = ambient_energy
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	$WorldEnvironment.environment = environment
	# Source lamp positions are measured in v06; these are restrained preview lights.
	for item in references.inspection_lights:
		var lamp := OmniLight3D.new()
		lamp.name = item.name
		lamp.position = vector(item.position)
		lamp.light_color = Color(item.color[0], item.color[1], item.color[2])
		lamp.light_energy = inspection_light_energy
		lamp.omni_range = 24.0
		lamp.shadow_enabled = false
		$InspectionLights.add_child(lamp)

func _build_labels() -> void:
	var label := Label.new()
	label.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	label.offset_left = 20
	label.offset_top = 18
	label.offset_right = -20
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_font_size_override("font_size", 18)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.add_theme_constant_override("outline_size", 5)
	label.text = "RED HORIZON · v06 · 第一阶段：独立场景检查\n1 总览 / 2 左侧楼梯 / 3 大门    按住右键 + WASD 移动，Q/E 升降，Shift 加速\n当前尚未加入地面玩家、登机与起飞流程；原 2D 主游戏保持独立。"
	$InspectionUI.add_child(label)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT:
		_looking = event.pressed
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if _looking else Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseMotion and _looking:
		camera.rotation.y -= event.relative.x * mouse_sensitivity
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * mouse_sensitivity, -1.45, 1.45)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode >= KEY_1 and event.physical_keycode <= KEY_3:
			set_view(event.physical_keycode - KEY_1)
		elif event.physical_keycode == KEY_ESCAPE:
			_looking = false
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func _process(delta: float) -> void:
	if not _looking:
		return
	var direction := Vector3.ZERO
	if Input.is_physical_key_pressed(KEY_W): direction.z -= 1
	if Input.is_physical_key_pressed(KEY_S): direction.z += 1
	if Input.is_physical_key_pressed(KEY_A): direction.x -= 1
	if Input.is_physical_key_pressed(KEY_D): direction.x += 1
	if Input.is_physical_key_pressed(KEY_Q): direction.y -= 1
	if Input.is_physical_key_pressed(KEY_E): direction.y += 1
	var boost := 2.5 if Input.is_physical_key_pressed(KEY_SHIFT) else 1.0
	camera.position += camera.basis * direction.normalized() * inspection_move_speed * boost * delta

func _exit_tree() -> void:
	if _looking: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
