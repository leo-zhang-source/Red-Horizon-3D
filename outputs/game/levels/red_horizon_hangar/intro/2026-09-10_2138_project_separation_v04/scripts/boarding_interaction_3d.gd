extends Area3D
signal boarding_requested
@export_range(1.2, 1.8) var interaction_distance := 1.8
@export_range(15.0, 75.0) var facing_angle_degrees := 60.0
@export var platform_height := 1.65
@export_range(0.05, 0.25) var platform_height_tolerance := 0.15
var player: HangarGroundPlayer3D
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
	var direction := -camera.global_basis.z
	if screen_position != Vector2.INF:
		origin = camera.project_ray_origin(screen_position)
		direction = camera.project_ray_normal(screen_position)
		if direction.dot(-camera.global_basis.z) < cos(deg_to_rad(facing_angle_degrees)):
			return {}
	var query := PhysicsRayQueryParameters3D.create(origin, origin + direction * interaction_distance, 3, [player.get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty() or not hit.collider.is_in_group("intro_aircraft_collision"):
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
