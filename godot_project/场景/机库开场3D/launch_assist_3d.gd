extends Node3D
## Player-throttled centre guide. Hands over only after aircraft and camera clear the door.
signal hangar_cleared
@export var maximum_speed := 10.0
@export var acceleration := 4.0
@export var braking := 6.0
@export var lift_speed := 0.35
@export var trigger_deadzone := 0.15
var hub: Node3D
var body: CharacterBody3D
var route: Dictionary
var active := false
var cleared := false
var speed := 0.0
var progress := 0.0
var blocked := false
var block_count := 0
var last_obstacle := ""
var exit_trigger: Area3D
var exit_seen := false
var start := Vector3.ZERO

func configure(scene: Node3D) -> void:
	hub = scene
	route = JSON.parse_string(FileAccess.get_file_as_string(hub.BASE + "data/launch/route.json"))
	body = load(hub.BASE + "data/launch/aircraft_body.scn").instantiate()
	body.collision_layer = 0
	body.collision_mask = 17
	add_child(body)
	set_physics_process(false)

func activate() -> void:
	if active or cleared: return
	start = hub.aircraft_root.global_position
	body.global_position = start
	var old := hub.aircraft_root.get_node("GroundCollision") as StaticBody3D
	old.collision_layer = 0
	hub.aircraft_root.reparent(body, true)
	body.collision_layer = 32
	_build_exit_trigger()
	active = true
	hub.state = hub.State.LAUNCH_ASSIST
	set_physics_process(true)

func _build_exit_trigger() -> void:
	exit_trigger = Area3D.new()
	exit_trigger.name = "ExitTrigger3D"
	exit_trigger.collision_layer = 64
	exit_trigger.collision_mask = 32
	exit_trigger.position = Vector3(0, 3.5, route.door_outer_z + 0.15)
	add_child(exit_trigger)
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(13, 7, 0.3)
	shape.shape = box
	exit_trigger.add_child(shape)
	exit_trigger.body_entered.connect(func(other: Node3D):
		if other == body: exit_seen = true)

func throttle_input() -> float:
	var value := 1.0 if Input.is_physical_key_pressed(KEY_W) else 0.0
	for device in Input.get_connected_joypads():
		var rt := Input.get_joy_axis(device, JOY_AXIS_TRIGGER_RIGHT)
		if rt > trigger_deadzone:
			value = maxf(value, inverse_lerp(trigger_deadzone, 1.0, rt))
	return clampf(value, 0.0, 1.0)

func guided_height(z: float) -> float:
	return lerpf(route.initial_lift, route.cruise_lift, smoothstep(route.climb_start_z, route.climb_end_z, z))

func _physics_process(delta: float) -> void:
	step(delta, throttle_input())

func step(delta: float, throttle: float) -> void:
	if not active: return
	var position := body.global_position
	var destination := position
	var end_z: float = route.door_outer_z + route.exit_distance
	if position.y < start.y + float(route.initial_lift) - 0.0001:
		speed = 0
		destination.y = move_toward(position.y, start.y + float(route.initial_lift), lift_speed * clampf(throttle, 0, 1) * delta)
	else:
		var wanted := maximum_speed * clampf(throttle, 0, 1)
		speed = move_toward(speed, wanted, (acceleration if wanted > speed else braking) * delta)
		var next_progress := minf(end_z, progress + speed * delta)
		destination = start + Vector3(0, guided_height(next_progress), next_progress)
	var motion := destination - position
	if motion.length_squared() > 0.00000001:
		var hit := KinematicCollision3D.new()
		blocked = body.test_move(body.global_transform, motion, hit, 0.001, false, 4)
		if blocked:
			block_count += 1
			last_obstacle = str(hit.get_collider().get_path())
			speed = 0
		else:
			# The sweep must pass before applying the exact guide transform; no lateral recovery drift.
			body.global_position = destination
			progress = destination.z - start.z
	_update_camera()
	_update_status()
	if progress >= end_z - 0.001 and _entire_formation_outside():
		active = false
		cleared = true
		set_physics_process(false)
		hub.state = hub.State.EXIT_READY
		hub.status.text = "已安全飞出机库 · 正在开放自由操控"
		hangar_cleared.emit()

func _entire_formation_outside() -> bool:
	var tail_z: float = body.global_position.z + route.aircraft_bounds.min[2]
	var camera_z: float = hub.camera.global_position.z - 0.25
	return exit_seen and tail_z > float(route.door_outer_z) + 0.3 and camera_z > float(route.door_outer_z) + 0.3

func _update_camera() -> void:
	var focus := body.global_position + Vector3(0, 2.4, hub.chase_look_ahead)
	var camera_position := body.global_position + Vector3(0, 2.4 + hub.chase_height, -hub.chase_distance)
	camera_position.y = minf(camera_position.y, route.camera_world_ceiling)
	var offset := camera_position - focus
	hub.chase_arm.collision_mask = 17
	hub.chase_arm.global_position = focus
	hub.chase_arm.look_at(focus - offset, Vector3.UP)
	hub.chase_arm.spring_length = offset.length()

func _update_status() -> void:
	if blocked:
		hub.status.text = "前方受阻 · 推进已停止\nR 重新开始"
	else:
		hub.status.text = "按住 W / RT 推进 · 松开减速\n机库内方向由路线引导 · %.1f 米/秒\n起落架放下并锁定 / R 重新开始" % speed
