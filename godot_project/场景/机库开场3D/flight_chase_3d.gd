extends Node3D
## Reuses the boarding SpringArm. Both radial and frame-to-frame sweeps protect the camera.
@export var turn_response := 4.0
@export var pitch_response := 4.0
@export var height_response := 3.0
@export_range(0.2, 0.4) var roll_fraction := 0.3
@export var collision_radius := 0.25
@export var follow_distance := 11.0
@export var follow_height := 4.2
@export var focus_height := 1.8
@export var flight_fov := 66.0
var hub: Node3D
var body: CharacterBody3D
var heading := 0.0
var follow_pitch := 0.0
var camera_roll := 0.0
var height := 0.0
var distance := 10.0
var focus_y := 2.4
var clamps := 0
var sphere := SphereShape3D.new()

func configure(scene: Node3D, aircraft: CharacterBody3D) -> void:
	hub = scene
	body = aircraft
	heading = atan2(body.global_basis.z.x, body.global_basis.z.z)
	height = hub.camera.global_position.y - body.global_position.y
	distance = hub.chase_distance
	sphere.radius = collision_radius
	hub.chase_arm.add_excluded_object(body.get_rid())
	hub.chase_arm.collision_mask = 17

func _sweep(from: Vector3, to: Vector3) -> Vector3:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = sphere
	query.collision_mask = 17
	query.transform.origin = from
	query.motion = to - from
	var space := hub.get_world_3d().direct_space_state
	var safe: float = space.cast_motion(query)[0]
	var result := from + query.motion * safe
	if safe < 1.0:
		result = from + query.motion.normalized() * maxf(0, query.motion.length() * safe - 0.05)
		clamps += 1
	query.transform.origin = result
	query.motion = Vector3.ZERO
	if not space.intersect_shape(query, 1).is_empty():
		clamps += 1
		return from
	return result

func advance(delta: float, yaw: float, bank: float) -> void:
	heading = lerp_angle(heading, yaw, 1.0 - exp(-turn_response * delta))
	follow_pitch = lerpf(follow_pitch, asin(clampf(body.global_basis.z.y, -1, 1)), 1.0 - exp(-pitch_response * delta))
	camera_roll = lerpf(camera_roll, bank * roll_fraction, 1.0 - exp(-turn_response * delta))
	var blend := 1.0 - exp(-height_response * delta)
	height = lerpf(height, 2.4 + follow_height, blend)
	distance = lerpf(distance, follow_distance, blend)
	focus_y = lerpf(focus_y, focus_height, blend)
	hub.camera.fov = lerpf(hub.camera.fov, flight_fov, blend)
	var orbit := Basis(Vector3.UP, heading) * Basis(Vector3.RIGHT, -follow_pitch)
	var focus: Vector3 = body.global_position + orbit.y * focus_y + body.global_basis.z * hub.chase_look_ahead
	var wanted: Vector3 = body.global_position + orbit * Vector3(0, height, -distance)
	var safe := _sweep(focus, wanted)
	safe = _sweep(hub.camera.global_position, safe)
	var offset := safe - focus
	if offset.length() < 0.05: return
	var up := Vector3.UP.rotated((focus - safe).normalized(), camera_roll)
	hub.chase_arm.global_position = focus
	hub.chase_arm.look_at(focus - offset, up)
	hub.chase_arm.spring_length = offset.length()
	# Resolve immediately as well as through SpringArm's physics update, avoiding one-frame lag.
	hub.camera.position = Vector3(0, 0, offset.length())
	hub.camera.rotation = Vector3.ZERO
