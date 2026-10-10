extends Node3D
## Preparation-time camera, driven by the same clock as the service equipment.
@export var approach_end := 0.8
@export var overview_arrival := 3.0
@export var chase_blend_start := 5.0
@export var chase_blend_end := 6.5
@export var approach_offset := Vector3(-0.45, 1.35, 0)
@export var overview_offset := Vector3(-6.4, 6.2, -10.0)
@export var collision_radius := 0.25
var hub: Node3D
var camera: Camera3D
var start_pose: Transform3D
var approach_pose: Transform3D
var overview_pose: Transform3D
var chase_pose: Transform3D
var start_fov := 75.0
var collision_clamps := 0
var handed_over := false
var sphere := SphereShape3D.new()

func configure(scene: Node3D) -> void:
	hub = scene
	camera = hub.camera
	start_pose = hub.ground_player.camera.global_transform
	start_fov = hub.ground_player.camera.fov
	var focus: Vector3 = hub.aircraft_root.global_position + Vector3(0, 2.4, hub.chase_look_ahead)
	approach_pose = Transform3D(Basis.IDENTITY, hub.boarding_area.target_point + approach_offset).looking_at(focus, Vector3.UP)
	overview_pose = Transform3D(Basis.IDENTITY, hub.aircraft_root.global_position + overview_offset).looking_at(focus, Vector3.UP)
	chase_pose = Transform3D(Basis.IDENTITY, hub.aircraft_root.global_position + Vector3(0, 2.4 + hub.chase_height, -hub.chase_distance)).looking_at(focus, Vector3.UP)
	sphere.radius = collision_radius
	camera.global_transform = start_pose
	camera.fov = start_fov
	camera.near = 0.1
	camera.far = 900.0
	camera.make_current()

func desired_pose(time: float) -> Transform3D:
	if time < approach_end:
		return start_pose.interpolate_with(approach_pose, smoothstep(0, approach_end, time))
	if time < overview_arrival:
		return approach_pose.interpolate_with(overview_pose, smoothstep(approach_end, overview_arrival, time))
	return overview_pose.interpolate_with(chase_pose, smoothstep(chase_blend_start, chase_blend_end, time))

func advance(time: float) -> void:
	if handed_over: return
	var pose := desired_pose(time)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = sphere
	query.collision_mask = 19 # Environment, aircraft, and moving service equipment; not the walker.
	query.transform.origin = camera.global_position
	query.motion = pose.origin - camera.global_position
	var space := hub.get_world_3d().direct_space_state
	var safe := space.cast_motion(query)
	if safe[0] < 1.0:
		pose.origin = camera.global_position + query.motion * maxf(0.0, safe[0] - 0.01)
		collision_clamps += 1
	query.transform.origin = pose.origin
	query.motion = Vector3.ZERO
	if not space.intersect_shape(query, 1).is_empty():
		pose.origin = camera.global_position
		collision_clamps += 1
	camera.global_transform = pose
	camera.fov = lerpf(start_fov, hub.chase_fov, smoothstep(0, overview_arrival, time))
	if time >= chase_blend_end and camera.global_position.distance_to(chase_pose.origin) < 0.01:
		handed_over = true
		hub._set_boarded_view()

func finish_safely() -> void:
	if handed_over: return
	# An interrupted sequence must not leave the camera halfway through boarding.
	handed_over = true
	hub._set_boarded_view()
