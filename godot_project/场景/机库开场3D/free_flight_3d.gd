extends Node3D
## Arcade +Z flight, with terrain sampling independent of streamed collision availability.
const CHASE := preload("res://场景/机库开场3D/flight_chase_3d.gd")
@export var minimum_speed := 12.0
@export var maximum_speed := 45.0
@export var acceleration := 8.0
@export var braking := 12.0
@export var turn_rate_degrees := 65.0
@export var attitude_response := 3.0
@export var pitch_limit_degrees := 30.0
@export var bank_limit_degrees := 40.0
@export var input_deadzone := 0.18
@export var collision_margin := 0.12
@export var ground_clearance := 10.0
@export var altitude_soft := 100.0
@export var altitude_limit := 140.0
@export var distance_boundary_enabled := false
@export var boundary_center := Vector3(0, 0, 200)
@export var boundary_soft := 600.0
@export var boundary_limit := 800.0
var hub: Node3D
var body: CharacterBody3D
var terrain: Node3D
var chase: Node3D
var active := false
var speed := 0.0
var yaw := 0.0
var pitch := 0.0
var bank := 0.0
var yaw_velocity := 0.0
var age := 0.0
var blocked := false
var block_count := 0
var rotation_blocks := 0
var boundary_weight := 0.0
var last_obstacle := ""
var envelope := BoxShape3D.new()
var bounds_center := Vector3.ZERO
var bounds_size := Vector3.ZERO
var rotation_radius := 0.0

func configure(scene: Node3D) -> void:
	hub = scene
	set_physics_process(false)
	terrain = hub.get_node_or_null("MarsTerrain")

func activate() -> void:
	if active or not hub.launch.cleared or not hub.launch._entire_formation_outside(): return
	body = hub.launch.body
	speed = hub.launch.speed
	yaw = atan2(body.global_basis.z.x, body.global_basis.z.z)
	var data: Dictionary = hub.launch.route.aircraft_bounds
	var low: Vector3 = hub.vector(data.min)
	var high: Vector3 = hub.vector(data.max)
	bounds_center = (low + high) * 0.5
	bounds_size = high - low
	rotation_radius = maxf(low.length(), high.length())
	chase = CHASE.new()
	chase.name = "FlightChase"
	add_child(chase)
	chase.configure(hub, body)
	active = true
	hub.state = hub.State.FREE_FLIGHT
	set_physics_process(true)
	hub.intro_finished.emit()

func _axis(negative: Key, positive: Key) -> float:
	return float(Input.is_physical_key_pressed(positive)) - float(Input.is_physical_key_pressed(negative))

func _deadzone(value: float) -> float:
	return signf(value) * clampf(inverse_lerp(input_deadzone, 1.0, absf(value)), 0, 1)

func controls() -> Dictionary:
	var steer := _axis(KEY_A, KEY_D)
	var climb := _axis(KEY_DOWN, KEY_UP)
	var roll := _axis(KEY_Q, KEY_E)
	var brake := 1.0 if Input.is_physical_key_pressed(KEY_S) else 0.0
	for device in Input.get_connected_joypads():
		var x := _deadzone(Input.get_joy_axis(device, JOY_AXIS_LEFT_X))
		var y := -_deadzone(Input.get_joy_axis(device, JOY_AXIS_LEFT_Y))
		if absf(x) > absf(steer): steer = x
		if absf(y) > absf(climb): climb = y
		brake = maxf(brake, maxf(0, Input.get_joy_axis(device, JOY_AXIS_TRIGGER_LEFT)))
	return {"steer": steer, "pitch": climb, "roll": roll, "throttle": hub.launch.throttle_input(), "brake": brake}

func ground_at(point: Vector3) -> float:
	return terrain.height_at(point.x, point.z) if is_instance_valid(terrain) else 0.0

func _physics_process(delta: float) -> void:
	step(delta, controls())

func step(delta: float, input: Dictionary) -> void:
	if not active: return
	# Bounded substeps protect against low frame rates without advancing through a long stall.
	var dt := minf(delta, 0.1)
	var count := maxi(1, ceili(dt / (1.0 / 60.0)))
	for i in count: _advance(dt / count, input)
	chase.advance(dt, yaw, bank)
	_update_status()

func _advance(delta: float, input: Dictionary) -> void:
	age += delta
	var pos := body.global_position
	var forward := body.global_basis.z
	var relative := Vector2(pos.x - boundary_center.x, pos.z - boundary_center.z)
	boundary_weight = smoothstep(boundary_soft, boundary_limit - 70, relative.length()) if distance_boundary_enabled else 0.0
	var desired_rate: float = -float(input.get("steer", 0)) * deg_to_rad(turn_rate_degrees)
	if boundary_weight > 0:
		var home_yaw := atan2(-relative.x, -relative.y)
		var home_rate := clampf(angle_difference(yaw, home_yaw) * 2, -deg_to_rad(turn_rate_degrees), deg_to_rad(turn_rate_degrees))
		desired_rate = lerpf(desired_rate, home_rate, boundary_weight)
	yaw_velocity = lerpf(yaw_velocity, desired_rate, 1 - exp(-attitude_response * delta))
	var next_yaw := wrapf(yaw + yaw_velocity * delta, -PI, PI)
	var ahead := pos + forward * maxf(20, speed * 1.5)
	var ground := maxf(ground_at(pos), ground_at(ahead))
	# Anticipate the wing footprint, including terrain not yet loaded as physics chunks.
	for offset in [-6.0, 6.0]:
		ground = maxf(ground, ground_at(ahead + body.global_basis.x * offset))
	var clearance := pos.y - ground
	var floor_height := ground + lerpf(1.0, ground_clearance, smoothstep(0, 3.0, age))
	var desired_pitch: float = float(input.get("pitch", 0)) * deg_to_rad(pitch_limit_degrees)
	var lift := clampf((floor_height - pos.y) * 1.5, 0, 6)
	if clearance < ground_clearance + 6:
		var protected_pitch := maxf(desired_pitch, atan2(lift, maxf(speed, minimum_speed)))
		desired_pitch = lerpf(protected_pitch, desired_pitch, smoothstep(ground_clearance, ground_clearance + 6, clearance))
	var ceiling_weight := smoothstep(altitude_soft, altitude_limit - 10, pos.y)
	desired_pitch = lerpf(desired_pitch, minf(desired_pitch, deg_to_rad(-20)), ceiling_weight)
	var next_pitch := lerpf(pitch, desired_pitch, 1 - exp(-attitude_response * delta))
	var desired_bank: float = clampf(-yaw_velocity / deg_to_rad(turn_rate_degrees) * deg_to_rad(30) + float(input.get("roll", 0)) * deg_to_rad(bank_limit_degrees), -deg_to_rad(bank_limit_degrees), deg_to_rad(bank_limit_degrees))
	desired_bank *= smoothstep(1, ground_clearance, clearance)
	var next_bank := lerpf(bank, desired_bank, 1 - exp(-attitude_response * delta))
	var basis := Basis(Vector3.UP, next_yaw) * Basis(Vector3.RIGHT, -next_pitch) * Basis(Vector3.BACK, next_bank)
	if _rotation_clear(basis):
		body.global_basis = basis
		yaw = next_yaw
		pitch = next_pitch
		bank = next_bank
	else:
		rotation_blocks += 1
	var throttle: float = clampf(float(input.get("throttle", 0)) - float(input.get("brake", 0)), 0, 1)
	var wanted := lerpf(minimum_speed, maximum_speed, throttle)
	wanted = lerpf(wanted, minimum_speed, boundary_weight)
	speed = move_toward(speed, wanted, (acceleration if wanted > speed else braking) * delta)
	var motion := body.global_basis.z * speed * delta
	if lift > 0:
		motion.y = maxf(motion.y, lift * delta)
	var destination := pos + motion
	var radial := Vector2(destination.x - boundary_center.x, destination.z - boundary_center.z)
	if (distance_boundary_enabled and radial.length() > boundary_limit) or destination.y > altitude_limit:
		motion = Vector3.ZERO # Last-resort guard; normal turning/ceiling guidance acts much earlier.
		speed = 0
	var hit := KinematicCollision3D.new()
	blocked = not _translation_clear(motion)
	if not blocked:
		blocked = body.test_move(body.global_transform, motion, hit, 0.005, false, 4)
		if blocked: last_obstacle = str(hit.get_collider().get_path())
	if blocked:
		block_count += 1
		speed = 0
	else:
		body.global_position += motion

func _translation_clear(motion: Vector3) -> bool:
	# A hull already touching a collider may be omitted from cast_motion results.
	# Check both endpoints as well as the sweep, using one conservative whole-aircraft envelope.
	envelope.size = bounds_size + Vector3.ONE * collision_margin * 2
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = envelope
	query.transform = Transform3D(body.global_basis, body.global_position + body.global_basis * bounds_center)
	query.collision_mask = 17
	var space := hub.get_world_3d().direct_space_state
	var hits := space.intersect_shape(query, 1)
	if not hits.is_empty():
		last_obstacle = str(hits[0].collider.get_path())
		return false
	query.motion = motion
	if space.cast_motion(query)[0] < 1.0:
		last_obstacle = "前方环境安全间距"
		return false
	query.transform.origin += motion
	query.motion = Vector3.ZERO
	hits = space.intersect_shape(query, 1)
	if not hits.is_empty():
		last_obstacle = str(hits[0].collider.get_path())
		return false
	return true

func _rotation_clear(next_basis: Basis) -> bool:
	var angle := body.global_basis.get_rotation_quaternion().angle_to(next_basis.get_rotation_quaternion())
	if angle < 0.00001: return true
	# An expanded oriented box encloses the mesh throughout this small angular step.
	# Linear movement still uses the 343 individual convex colliders.
	var padding := rotation_radius * angle + 0.015
	envelope.size = bounds_size + Vector3.ONE * padding * 2
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = envelope
	query.transform = Transform3D(next_basis, body.global_position + next_basis * bounds_center)
	query.collision_mask = 17
	return hub.get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()

func _update_status() -> void:
	var hint := "自由飞行"
	if blocked: hint = "接近障碍 · 已挡停，可调整方向或 R 重来"
	elif boundary_weight > 0.05: hint = "接近试飞边界 · 正在辅助返航"
	elif body.global_position.y > altitude_soft: hint = "接近高度边界 · 正在辅助下降"
	hub.status.text = "%s · %.1f 米/秒 · 离地 %.1f 米\nW 加速 / S 减速 / A D 转向 / ↑ ↓ 俯仰 / Q E 滚转\n手柄：左摇杆转向俯仰 / RT 加速 / LT 减速 · 起落架锁定 / R 重来" % [hint, speed, body.global_position.y - ground_at(body.global_position)]
