extends Area3D
signal boarding_requested
@export_range(1.2, 1.8) var interaction_distance := 1.8
@export_range(15.0, 75.0) var facing_angle_degrees := 60.0
@export var platform_height := 1.65
@export_range(0.05, 0.25) var platform_height_tolerance := 0.15
var player: HangarGroundPlayer3D
var target_point := Vector3.ZERO
var used := false
var current_hit: Dictionary = {}

func _ready() -> void:
	collision_layer = 8
	collision_mask = 4
	monitoring = true

func _hit(screen_position: Vector2 = Vector2.INF) -> Dictionary:
	if used or player == null or not player.input_enabled or not overlaps_body(player):
		return {}
	if not player.is_on_floor() or absf(player.global_position.y - platform_height) > platform_height_tolerance:
		return {}
	var camera := player.camera
	var origin := camera.global_position
	if origin.distance_to(target_point) > interaction_distance:
		return {}
	# Facing is horizontal: a pilot need not aim precisely down at a wing triangle.
	var forward := -camera.global_basis.z
	var toward := target_point - origin
	forward.y = 0
	toward.y = 0
	if forward.length_squared() < 0.01 or forward.normalized().dot(toward.normalized()) < cos(deg_to_rad(facing_angle_degrees)):
		return {}
	var space := get_world_3d().direct_space_state
	var end := target_point + (target_point - origin).normalized() * 0.04
	var ray := PhysicsRayQueryParameters3D.create(origin,end,3,[player.get_rid()])
	var hit := space.intersect_ray(ray)
	if hit.is_empty() or not hit.collider.is_in_group("intro_aircraft_collision"):
		return {}
	# With a free cursor, the player must actually click the aircraft, not the UI/floor.
	if screen_position != Vector2.INF:
		var click_origin := camera.project_ray_origin(screen_position)
		var direction := camera.project_ray_normal(screen_position)
		var click_ray := PhysicsRayQueryParameters3D.create(click_origin,click_origin+direction*30.0,3,[player.get_rid()])
		var clicked := space.intersect_ray(click_ray)
		if clicked.is_empty() or not clicked.collider.is_in_group("intro_aircraft_collision"):
			return {}
	return hit

func refresh() -> bool:
	current_hit = _hit()
	return not current_hit.is_empty()

func try_board(screen_position: Vector2 = Vector2.INF) -> bool:
	if _hit(screen_position).is_empty():
		return false
	used = true
	boarding_requested.emit()
	return true
