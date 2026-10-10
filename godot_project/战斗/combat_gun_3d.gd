class_name CombatGun3D
extends Node3D
## Main cannon. The mouse picks an aim point through the camera; rounds leave the real muzzles and
## converge on it only inside a limited fire arc around the aircraft heading. Out-of-arc and
## blocked-muzzle states are reported to the HUD instead of showing a promised hit.
##
## Targets are duck-typed objects with: alive() -> bool, aim_point() -> Vector3,
## hit_spheres() -> Array[Vector4] (xyz centre, w radius, world space), apply_damage(amount, point) -> bool (killed).

signal round_hit(point: Vector3, killed: bool)
signal round_blocked(point: Vector3)

const ROUND_SHADER := preload("res://战斗/combat_round.gdshader")
enum AimState { FREE, LOCKED, OUT_OF_ARC, BLOCKED }

@export var fire_rate := 12.0
@export var round_speed := 220.0
@export var round_range := 160.0
@export var round_radius := 0.12
@export var hit_tolerance := 0.5 ## Extra hit radius: the small aiming forgiveness.
@export var damage := 1
@export var fire_arc_degrees := 28.0
@export var assist_pixels := 60.0 ## Selection radius at 720 p; scaled with viewport height.
@export var assist_release_pixels := 95.0 ## Larger than selection, so the target does not flicker.
@export var capacity := 256

var camera: Camera3D
var player: CombatPlayer3D
var space: CombatSpace3D
var targets: Array = []
var aim_plane_point := Vector3(0, 13, 70)
var cursor := Vector2.ZERO
var selected: Object = null
var aim_point := Vector3.ZERO
var gun_point := Vector3.ZERO ## Where the barrels really point, at aim distance (HUD marker).
var state := AimState.FREE
var cooldown := 0.0
var next_muzzle := 0
var shots_fired := 0
var shots_hit := 0
var shots_blocked := 0
var pos := PackedVector3Array()
var vel := PackedVector3Array()
var travelled := PackedFloat32Array()
var count := 0
var _rounds: MultiMesh

func configure(view: Camera3D, combat_player: CombatPlayer3D, combat_space: CombatSpace3D) -> void:
	camera = view
	player = combat_player
	space = combat_space
	pos.resize(capacity)
	vel.resize(capacity)
	travelled.resize(capacity)
	var streak := CylinderMesh.new()
	streak.top_radius = 1.0
	streak.bottom_radius = 1.0
	streak.height = 1.0
	streak.radial_segments = 6
	streak.rings = 1
	var material := ShaderMaterial.new()
	material.shader = ROUND_SHADER
	material.set_shader_parameter("core_color", Color(0.85, 1.0, 1.0))
	material.set_shader_parameter("rim_color", Color(0.35, 0.85, 1.0))
	material.set_shader_parameter("core_energy", 1.6)
	material.set_shader_parameter("rim_energy", 0.8)
	_rounds = MultiMesh.new()
	_rounds.transform_format = MultiMesh.TRANSFORM_3D
	_rounds.use_colors = true
	_rounds.mesh = streak
	_rounds.instance_count = capacity
	_rounds.visible_instance_count = 0
	_rounds.custom_aabb = AABB(Vector3(-300, -60, -120), Vector3(600, 260, 520))
	var node := MultiMeshInstance3D.new()
	node.name = "PlayerRounds"
	node.multimesh = _rounds
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

func reset() -> void:
	count = 0
	cooldown = 0.0
	next_muzzle = 0
	selected = null
	state = AimState.FREE
	shots_fired = 0
	shots_hit = 0
	shots_blocked = 0
	_redraw()

func muzzle_center() -> Vector3:
	var sum := Vector3.ZERO
	for marker in player.muzzles: sum += marker.global_position
	return sum / maxf(1.0, float(player.muzzles.size()))

## Picks target and aim point from a screen position (mouse or scripted bot).
func update_aim(screen_position: Vector2) -> void:
	cursor = screen_position
	var scale := camera.get_viewport().get_visible_rect().size.y / 720.0
	if selected != null and not _screen_distance_ok(selected, assist_release_pixels * scale): selected = null
	if selected == null:
		var best_distance := assist_pixels * scale
		for target in targets:
			if not target.alive(): continue
			var centre: Vector3 = target.aim_point()
			if camera.is_position_behind(centre): continue
			var d := camera.unproject_position(centre).distance_to(cursor)
			if d < best_distance:
				best_distance = d
				selected = target
	var origin := camera.project_ray_origin(cursor)
	var normal := camera.project_ray_normal(cursor)
	aim_point = origin + normal * 120.0
	var forward := player.forward_direction()
	var denominator := normal.dot(forward)
	if denominator > 0.01:
		aim_point = origin + normal * maxf(1.0, (aim_plane_point - origin).dot(forward) / denominator)
	if selected != null:
		# A locked target stays the aim point even behind cover; the muzzle check below then
		# reports BLOCKED instead of quietly re-aiming at the wall (match r2).
		aim_point = _ray_on_target(selected, origin, normal)
	else:
		var t_wall := space.segment_blocked(origin, aim_point, 0.0)
		if t_wall >= 0.0: aim_point = origin.lerp(aim_point, t_wall) # Free crosshair on a pillar aims at the pillar.
	var muzzle := muzzle_center()
	var direction := _clamped_direction(muzzle, aim_point)
	var distance := muzzle.distance_to(aim_point)
	gun_point = muzzle + direction * distance
	if player.forward_direction().angle_to((aim_point - muzzle).normalized()) > deg_to_rad(fire_arc_degrees):
		state = AimState.OUT_OF_ARC
	else:
		var t_block := space.segment_blocked(muzzle, aim_point, round_radius)
		if t_block >= 0.0 and t_block * distance < distance - 1.0: state = AimState.BLOCKED
		elif selected != null: state = AimState.LOCKED
		else: state = AimState.FREE

func _screen_distance_ok(target: Object, limit: float) -> bool:
	if not target.alive(): return false
	var centre: Vector3 = target.aim_point()
	return not camera.is_position_behind(centre) and camera.unproject_position(centre).distance_to(cursor) < limit

## Where the crosshair ray meets the target volume; the target centre when it only passes nearby.
func _ray_on_target(target: Object, origin: Vector3, normal: Vector3) -> Vector3:
	var best := INF
	for sphere in target.hit_spheres():
		var centre := Vector3(sphere.x, sphere.y, sphere.z)
		var t := CombatSpace3D.swept_contact(origin, origin + normal * 400.0, centre, centre, sphere.w)
		if t >= 0.0: best = minf(best, t * 400.0)
	return origin + normal * best if best < INF else target.aim_point()

func _clamped_direction(from: Vector3, to: Vector3) -> Vector3:
	var wanted := (to - from).normalized()
	var angle := player.forward_direction().angle_to(wanted)
	var arc := deg_to_rad(fire_arc_degrees)
	if angle <= arc: return wanted
	return player.forward_direction().slerp(wanted, arc / angle).normalized()

func step(dt: float, trigger: bool) -> void:
	if trigger and player.muzzles.size() > 0:
		cooldown -= dt
		while cooldown <= 0.0:
			_fire()
			cooldown += 1.0 / fire_rate
	else:
		cooldown = maxf(cooldown - dt, 0.0)
	_advance(dt)
	_redraw()

func _fire() -> void:
	if count >= capacity: return
	var muzzle := player.muzzles[next_muzzle % player.muzzles.size()].global_position
	next_muzzle += 1
	pos[count] = muzzle
	vel[count] = _clamped_direction(muzzle, aim_point) * round_speed
	travelled[count] = 0.0
	count += 1
	shots_fired += 1

func _advance(dt: float) -> void:
	var i := 0
	while i < count:
		var p0 := pos[i]
		var p1 := p0 + vel[i] * dt
		travelled[i] += round_speed * dt
		var best_t := 2.0
		var best_target: Object = null
		for target in targets:
			if not target.alive(): continue
			for sphere in target.hit_spheres():
				var centre := Vector3(sphere.x, sphere.y, sphere.z)
				var t := CombatSpace3D.swept_contact(p0, p1, centre, centre, sphere.w + round_radius + hit_tolerance)
				if t >= 0.0 and t < best_t:
					best_t = t
					best_target = target
		var t_env := space.segment_blocked(p0, p1, round_radius)
		var remove := false
		if best_target != null and (t_env < 0.0 or best_t <= t_env):
			var point := p0.lerp(p1, best_t)
			shots_hit += 1
			round_hit.emit(point, best_target.apply_damage(damage, point))
			remove = true
		elif t_env >= 0.0:
			shots_blocked += 1
			round_blocked.emit(p0.lerp(p1, t_env))
			remove = true
		elif travelled[i] > round_range:
			remove = true
		pos[i] = p1
		if remove:
			count -= 1
			pos[i] = pos[count]
			vel[i] = vel[count]
			travelled[i] = travelled[count]
		else:
			i += 1

func _redraw() -> void:
	if _rounds == null: return
	for i in count:
		var dir := vel[i].normalized()
		var side := dir.cross(Vector3.UP)
		if side.length() < 0.01: side = dir.cross(Vector3.RIGHT)
		side = side.normalized()
		var up := side.cross(dir).normalized()
		var length := 3.2
		var basis := Basis(side * round_radius, dir * length, up * round_radius)
		_rounds.set_instance_transform(i, Transform3D(basis, pos[i] - dir * length * 0.5))
		_rounds.set_instance_color(i, Color(1, 1, 1, 1))
	_rounds.visible_instance_count = count
