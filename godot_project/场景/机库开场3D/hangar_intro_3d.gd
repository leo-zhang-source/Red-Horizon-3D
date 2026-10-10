extends Node3D
## Preserve the production hangar and automatically prepare after boarding.
signal intro_finished
signal boarding_started
signal preflight_ready
const BASE := "res://场景/机库开场3D/"
const BOARDING_CAMERA := preload("res://场景/机库开场3D/boarding_camera_3d.gd")
const LAUNCH_CONTROLLER := preload("res://场景/机库开场3D/launch_assist_3d.gd")
const FLIGHT_CONTROLLER := preload("res://场景/机库开场3D/free_flight_3d.gd")
enum State { ON_FOOT, BOARDING, PREFLIGHT_CINEMATIC, LAUNCH_ASSIST, FREE_FLIGHT, PREFLIGHT_READY, EXIT_READY }
@export var chase_distance := 10.0
@export var chase_height := 3.8
@export var chase_look_ahead := 3.0
@export var chase_fov := 62.0
@export_range(1.2, 1.8) var interaction_distance := 1.8
@export_range(0.3, 0.6) var ramp_landing_length := 0.4
@export var boarding_area_size := Vector3(1.3, 2.2, 2.6)
var state: State = State.ON_FOOT
var boarding_count := 0
var aircraft_root: Node3D
var references: Dictionary
var layout: Dictionary
var boarding_area: Area3D
var prompt: Label
var status: Label
var crosshair: Label
var boarding_marker: Label3D
var chase_arm: SpringArm3D
var preflight: HangarPreflight3D
var boarding_camera: Node3D
var launch: Node3D
var flight: Node3D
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
	_restore_robot()
	_build_boarding_area()
	_build_labels()
	preflight = HangarPreflight3D.new()
	preflight.name = "Preflight"
	add_child(preflight)
	preflight.configure(self)
	preflight.preparation_finished.connect(_on_preflight_finished)
	preflight.preparation_progress.connect(_on_preflight_progress)
	launch = LAUNCH_CONTROLLER.new()
	launch.name = "LaunchAssist"
	add_child(launch)
	launch.configure(self)
	flight = FLIGHT_CONTROLLER.new()
	flight.name = "FreeFlight"
	add_child(flight)
	flight.configure(self)
	launch.hangar_cleared.connect(flight.activate)
	ground_player.position = vector(layout.spawn)
	ground_player.camera.make_current()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _build_collisions() -> void:
	for group_name in layout.collision_triangles:
		if group_name == "Robot_Service_Root": continue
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
	# Verified against the v11 collider: move 0.20 m inward from the fragile wing-tip vertex.
	boarding_area.target_point = vector(layout.boarding_target) + Vector3(0.2, 0, 0)
	boarding_area.platform_height = layout.boarding_standing_point[1]
	boarding_area.position = vector(layout.boarding_standing_point) + Vector3(0, 0.85, 0)
	add_child(boarding_area)
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = boarding_area_size
	collision.shape = box
	boarding_area.add_child(collision)
	boarding_area.boarding_requested.connect(_on_boarding_requested)
	boarding_marker = Label3D.new()
	boarding_marker.name = "BoardingMarker"
	boarding_marker.text = "登机位置\n靠近后面向飞机 · E"
	boarding_marker.font_size = 40
	boarding_marker.pixel_size = 0.004
	boarding_marker.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	boarding_marker.no_depth_test = false
	boarding_marker.position = vector(layout.boarding_standing_point) + Vector3(0, 1.4, 0)
	add_child(boarding_marker)

func _build_lighting() -> void:
	# Load the authoritative Godot setup. No hand-copied light or exposure defaults.
	var original := load("res://main.tscn").instantiate() as Node3D
	var quality: Node
	for child in original.get_children():
		if child is WorldEnvironment or child is Light3D:
			child.owner = null
			original.remove_child(child)
			if child is WorldEnvironment:
				child.environment = child.environment.duplicate(true)
			add_child(child)
		elif child.name == "Quality":
			quality = child
	if quality != null:
		quality.owner = null
		original.remove_child(quality)
		add_child(quality)
	original.free()

func _restore_robot() -> void:
	$Model.find_child("Robot_Service_Root", true, false).hide()
	var robot := load("res://robot_arm/robot_arm.tscn").instantiate() as AresRobotArm
	robot.name = "RobotArm"
	robot.enable_shortcuts = true
	robot.auto_repeat = true
	robot.repeat_delay = 10.0
	add_child(robot)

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
	status.offset_top = 48
	status.offset_right = -20
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	status.text = "Red Horizon · v11 机库\n沿左侧楼梯上平台，走到登机标记旁，面向飞机按 E / 左键\nWASD 移动 / 空格跳跃 / Shift 加速 / Esc 释放鼠标 / R 重新开始"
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
			preflight.finish_safely()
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
	boarding_camera = BOARDING_CAMERA.new()
	boarding_camera.name = "BoardingCameraMotion"
	add_child(boarding_camera)
	boarding_camera.configure(self)
	ground_player.freeze_for_boarding()
	prompt.hide()
	crosshair.hide()
	boarding_marker.hide()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	status.text = "正在登机 · 自动进行起飞准备\nR 重新开始"
	boarding_started.emit()
	start_preflight.call_deferred()

func start_preflight() -> bool:
	if state != State.BOARDING or not preflight.begin(): return false
	return true

func _on_preflight_progress(time: float) -> void:
	if is_instance_valid(boarding_camera):
		boarding_camera.advance(time)
	if state == State.BOARDING and time >= boarding_camera.approach_end:
		state = State.PREFLIGHT_CINEMATIC
		status.text = "起飞准备中 · 电缆回收 / 机械臂停放 / 发动机启动\n起落架保持放下；R 重新开始"

func _on_preflight_finished() -> void:
	if is_instance_valid(boarding_camera):
		boarding_camera.finish_safely()
	state = State.PREFLIGHT_READY
	status.text = "起飞准备完成 · 起落架已保持放下\n按住 W / RT 推进\nR 重新开始 / F1、F2 画质显示"
	preflight_ready.emit()
	launch.activate.call_deferred()

func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func _set_boarded_view() -> void:
	if is_instance_valid(chase_arm): return
	# Imported aircraft faces +Z. Look ahead of its center, with the camera behind (-Z).
	chase_arm = SpringArm3D.new()
	chase_arm.name = "BoardedCameraArm"
	chase_arm.collision_mask = 1
	chase_arm.margin = 0.2
	var shape := SphereShape3D.new()
	shape.radius = 0.25
	chase_arm.shape = shape
	var focus := aircraft_root.global_position + Vector3(0, 2.4, chase_look_ahead)
	var offset := Vector3(0, chase_height, -(chase_distance + chase_look_ahead))
	chase_arm.spring_length = offset.length()
	add_child(chase_arm)
	chase_arm.global_position = focus
	chase_arm.look_at(focus - offset, Vector3.UP)
	camera.reparent(chase_arm, false)
	camera.position = Vector3(0, 0, chase_arm.spring_length)
	camera.rotation = Vector3.ZERO
	camera.fov = chase_fov
	camera.near = 0.1
	camera.far = 900.0
	camera.make_current()
