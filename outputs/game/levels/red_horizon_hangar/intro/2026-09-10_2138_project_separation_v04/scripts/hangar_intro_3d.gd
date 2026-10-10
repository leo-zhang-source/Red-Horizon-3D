extends Node3D
## Stage 2 stops at BOARDING; cinematic and flight remain gated for later stages.
signal intro_finished
signal boarding_started
const BASE := "res://场景/机库开场3D/"
enum State { ON_FOOT, BOARDING, PREFLIGHT_CINEMATIC, LAUNCH_ASSIST, FREE_FLIGHT }
@export_range(0.0, 2.0) var ambient_energy := 0.55
@export_range(0.0, 4.0) var inspection_light_energy := 1.0
@export_range(1.2, 1.8) var interaction_distance := 1.8
@export_range(0.3, 0.6) var ramp_landing_length := 0.4
@export var boarding_area_size := Vector3(1.1, 2.2, 1.8)
var state: State = State.ON_FOOT
var boarding_count := 0
var aircraft_root: Node3D
var references: Dictionary
var layout: Dictionary
var boarding_area: Area3D
var prompt: Label
var status: Label
var crosshair: Label
@onready var ground_player: HangarGroundPlayer3D = $GroundPlayer
@onready var camera: Camera3D = $InspectionCamera

func vector(values: Array) -> Vector3:
	return Vector3(values[0], values[1], values[2])

func _ready() -> void:
	references = JSON.parse_string(FileAccess.get_file_as_string(BASE + "data/v11_reference.json"))
	layout = JSON.parse_string(FileAccess.get_file_as_string(BASE + "data/stage2_layout_v11.json"))
	aircraft_root = $Model.find_child("Aircraft_Root_Gameplay", true, false) as Node3D
	_build_lighting()
	_build_collisions()
	_build_boarding_area()
	_build_labels()
	ground_player.position = vector(layout.spawn)
	ground_player.camera.make_current()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _build_collisions() -> void:
	for group_name in layout.collision_triangles:
		var group := $Model.find_child(group_name, true, false) as Node3D
		var body := StaticBody3D.new()
		body.name = "GroundCollision"
		body.collision_layer = 2 if group_name == "Aircraft_Root_Gameplay" else 1
		body.collision_mask = 0
		if group_name == "Aircraft_Root_Gameplay": body.add_to_group("intro_aircraft_collision")
		group.add_child(body)
		var shape := CollisionShape3D.new()
		shape.shape = load(BASE + "data/collisions_v11/" + group_name + ".res")
		body.add_child(shape)
	var ramp: Dictionary = layout.ramp
	var points := PackedVector3Array()
	for x in [ramp.x_min, ramp.x_max]:
		points.append(Vector3(x, -0.1, ramp.z_bottom))
		points.append(Vector3(x, -0.1, ramp.z_top))
		points.append(Vector3(x, 0, ramp.z_bottom))
		points.append(Vector3(x, ramp.height, ramp.z_top + ramp_landing_length))
		points.append(Vector3(x, ramp.height, ramp.z_top))
	var ramp_shape := ConvexPolygonShape3D.new()
	ramp_shape.points = points
	var ramp_body := StaticBody3D.new()
	ramp_body.name = "StairSmoothRamp"
	ramp_body.collision_layer = 1
	ramp_body.collision_mask = 0
	add_child(ramp_body)
	var collision := CollisionShape3D.new()
	collision.shape = ramp_shape
	ramp_body.add_child(collision)

func _build_boarding_area() -> void:
	boarding_area = Area3D.new()
	boarding_area.name = "BoardingArea3D"
	boarding_area.set_script(load(BASE + "boarding_interaction_3d.gd"))
	boarding_area.interaction_distance = interaction_distance
	boarding_area.player = ground_player
	boarding_area.platform_height = layout.boarding_standing_point[1]
	boarding_area.position = vector(layout.boarding_standing_point) + Vector3(0, 0.85, 0)
	add_child(boarding_area)
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = boarding_area_size
	collision.shape = box
	boarding_area.add_child(collision)
	boarding_area.boarding_requested.connect(_on_boarding_requested)

func _build_lighting() -> void:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.12, 0.075, 0.055)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.75, 0.8, 0.9)
	environment.ambient_light_energy = ambient_energy
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	$WorldEnvironment.environment = environment
	for item in references.inspection_lights:
		var lamp := OmniLight3D.new()
		lamp.name = item.name
		lamp.position = vector(item.position)
		lamp.light_color = Color(item.color[0], item.color[1], item.color[2])
		lamp.light_energy = inspection_light_energy
		lamp.omni_range = 24.0
		lamp.shadow_enabled = false
		$InspectionLights.add_child(lamp)

func _label(size: int) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.add_theme_constant_override("outline_size", 5)
	$InspectionUI.add_child(label)
	return label

func _build_labels() -> void:
	status = _label(18)
	status.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	status.offset_left = 20
	status.offset_top = 18
	status.offset_right = -20
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	status.text = "Red Horizon · v11 机库\n沿左侧楼梯上平台，靠近并面向飞机后按 E / 左键登机\nWASD 移动 / 鼠标看方向 / Shift 加速 / Esc 释放鼠标 / R 重新开始"
	var service_button := Button.new()
	service_button.name = "ServiceDemoButton"
	service_button.text = "机械臂演示"
	$InspectionUI.add_child(service_button)
	service_button.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	service_button.offset_left = -210
	service_button.offset_right = -20
	service_button.offset_top = 110
	service_button.offset_bottom = 152
	service_button.pressed.connect(open_service_demo)
	prompt = _label(24)
	prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	prompt.anchor_left = 0
	prompt.anchor_right = 1
	prompt.offset_left = 16
	prompt.offset_right = -16
	prompt.offset_top = -90
	prompt.offset_bottom = -40
	prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt.text = "E / 左键：进入 ARES-07"
	prompt.hide()
	crosshair = _label(22)
	crosshair.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	crosshair.text = "+"
	crosshair.offset_left = -8
	crosshair.offset_top = -14

func _physics_process(_delta: float) -> void:
	if state == State.ON_FOOT:
		prompt.visible = boarding_area.refresh()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_ESCAPE:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		elif event.physical_keycode == KEY_R:
			get_tree().reload_current_scene.call_deferred()
		elif event.physical_keycode == KEY_E and state == State.ON_FOOT:
			boarding_area.try_board()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and state == State.ON_FOOT:
		var point: Vector2 = event.position if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED else Vector2.INF
		if not boarding_area.try_board(point):
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _on_boarding_requested() -> void:
	if state != State.ON_FOOT:
		return
	state = State.BOARDING
	boarding_count += 1
	camera.global_transform = ground_player.camera.global_transform
	camera.fov = ground_player.camera.fov
	camera.make_current()
	ground_player.freeze_for_boarding()
	prompt.hide()
	crosshair.hide()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	status.text = "登机交互成功 · 第二阶段检查完成\n步行输入和地面角色碰撞已关闭，禁止重复登机。\n起飞准备演出将在第三阶段接入；按 R 可重新测试上楼。"
	boarding_started.emit()

func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func open_service_demo() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().change_scene_to_file.call_deferred("res://robot_arm/hangar_with_robot.tscn")
