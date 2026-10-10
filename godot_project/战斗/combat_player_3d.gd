class_name CombatPlayer3D
extends Node3D
## Four-direction flight on a vertical semicircular surface. X input means arc distance,
## Y means altitude; the root faces the arena centre and visual banking stays on the pivot.
## Enemy rounds hit the transformed core. The parent must sit at the world origin.

signal damaged(hp: int)
signal destroyed

@export_group("Movement")
@export var lateral_speed := 18.0
@export var vertical_speed := 12.0
@export var acceleration := 60.0
@export var deceleration := 90.0 ## Higher than acceleration: releasing input settles quickly.
@export_group("Dash")
@export var dash_distance := 5.5
@export var dash_duration := 0.32
@export var dash_invuln_start := 0.03
@export var dash_invuln_end := 0.26
@export var dash_recharge := 1.6
@export_group("Hits")
@export var max_hp := 5
@export var hurt_protection := 0.6 ## Only stops overlapping rounds from draining several HP at once.
@export var core_offset := Vector3(0.0, 2.0, 0.5)
@export var core_radius := 0.55
@export_group("Look")
@export var bank_degrees := 22.0
@export var pitch_degrees := 7.0
@export var attitude_response := 8.0

var hull: AABB = Ares07Visual.HULL
var orbit_center := Vector3(0, 13, 70)
var orbit_radius := 72.0
var orbit_angle := 0.0
var angle_limit := PI * 0.5
var world_velocity := Vector3.ZERO
var space: CombatSpace3D
var velocity := Vector3.ZERO
var hp := 5
var protection := 0.0
var invincible := false ## Diagnostic switch only; must be off for acceptance.
var dash := CombatDash.new()
var core_before := Vector3.ZERO ## Core position at the start of the current step (swept hits).
var blocked_steps := 0
var hits_taken := 0
var pivot: Node3D
var aircraft: Node3D
var muzzles: Array[Marker3D] = []
var core_marker: Node3D
var _core_material: StandardMaterial3D

func configure(combat_space: CombatSpace3D, visual: Node3D) -> void:
	space = combat_space
	# A conservative sphere around the visual pivot includes banking wings at the edges.
	angle_limit = PI * 0.5 - asin(hull_radius() / orbit_radius)
	dash.distance = dash_distance
	dash.duration = dash_duration
	dash.invuln_start = dash_invuln_start
	dash.invuln_end = dash_invuln_end
	dash.recharge_time = dash_recharge
	pivot = Node3D.new()
	pivot.name = "AttitudePivot"
	pivot.position = Ares07Visual.CENTER
	add_child(pivot)
	if visual != null:
		aircraft = visual
		aircraft.position = -Ares07Visual.CENTER
		pivot.add_child(aircraft)
	# Warm exhaust glow: from behind, the dark nozzles otherwise read as tyres.
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.albedo_color = Color(1.0, 0.62, 0.32)
	for nozzle in Ares07Visual.NOZZLES:
		var disc := CylinderMesh.new()
		disc.top_radius = 0.4
		disc.bottom_radius = 0.4
		disc.height = 0.04
		disc.radial_segments = 16
		var node := MeshInstance3D.new()
		node.name = "ExhaustGlow"
		node.mesh = disc
		node.material_override = glow
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.rotation_degrees.x = 90.0
		node.position = nozzle - Ares07Visual.CENTER
		pivot.add_child(node)
	for i in Ares07Visual.MUZZLES.size():
		var marker := Marker3D.new()
		marker.name = "Muzzle%d" % i
		marker.position = Ares07Visual.MUZZLES[i] - Ares07Visual.CENTER
		pivot.add_child(marker)
		muzzles.append(marker)
	_build_core_marker()

func _build_core_marker() -> void:
	core_marker = Node3D.new()
	core_marker.name = "HitCoreMarker"
	core_marker.position = core_offset
	add_child(core_marker)
	_core_material = StandardMaterial3D.new()
	_core_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_core_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_core_material.no_depth_test = true # Visible through the fuselage: it is the only part rounds can hit.
	_core_material.render_priority = 10
	_core_material.albedo_color = Color(0.25, 1.0, 0.9)
	var dot := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = 0.2
	sphere.height = 0.4
	dot.mesh = sphere
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = core_radius - 0.07
	torus.outer_radius = core_radius
	ring.mesh = torus
	ring.rotation_degrees.x = 90.0 # Faces backward along the aircraft heading.
	for mesh in [dot, ring]:
		mesh.material_override = _core_material
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		core_marker.add_child(mesh)

func core_position() -> Vector3:
	return global_transform * core_offset

func reset(origin: Vector3) -> void:
	orbit_angle = clampf(atan2(origin.x - orbit_center.x, orbit_center.z - origin.z), -angle_limit, angle_limit)
	position.y = clampf(origin.y, min_altitude(), max_altitude())
	_apply_orbit()
	world_velocity = Vector3.ZERO
	velocity = Vector3.ZERO
	hp = max_hp
	protection = 0.0
	dash.reset()
	hits_taken = 0
	blocked_steps = 0
	core_before = core_position()
	if pivot != null: pivot.rotation = Vector3.ZERO
	_update_core_color()

func step(dt: float, intent: Vector3, dash_pressed: bool) -> void:
	core_before = core_position()
	intent.z = 0.0
	intent = intent.limit_length(1.0)
	if dash_pressed: dash.try_start(intent)
	var target := Vector3(intent.x * lateral_speed, intent.y * vertical_speed, 0.0)
	for i in 3:
		var speeding_up := absf(target[i]) >= absf(velocity[i]) and (absf(velocity[i]) < 0.01 or signf(target[i]) == signf(velocity[i]))
		velocity[i] = move_toward(velocity[i], target[i], (acceleration if speeding_up else deceleration) * dt)
	var before := position
	_move(velocity * dt + dash.advance(dt))
	world_velocity = (position - before) / maxf(dt, 0.000001)
	protection = maxf(0.0, protection - dt)
	_update_look(dt)

## Arc endpoints and altitude stop the full visual hull, including bank/pitch allowance.
func hull_radius() -> float:
	var radius := 0.0
	for i in 8: radius = maxf(radius, (hull.get_endpoint(i) - Ares07Visual.CENTER).length())
	return radius

func altitude_padding() -> float:
	return hull_radius() * sin(deg_to_rad(bank_degrees + pitch_degrees))

func min_altitude() -> float:
	return space.arena.position.y - hull.position.y + altitude_padding()

func max_altitude() -> float:
	return space.arena.end.y - hull.end.y - altitude_padding()

func forward_direction() -> Vector3:
	return global_basis.z.normalized()

func _apply_orbit() -> void:
	position.x = orbit_center.x + sin(orbit_angle) * orbit_radius
	position.z = orbit_center.z - cos(orbit_angle) * orbit_radius
	rotation = Vector3(0, -orbit_angle, 0)

func _move(motion: Vector3) -> void:
	var wanted := orbit_angle + motion.x / orbit_radius
	orbit_angle = clampf(wanted, -angle_limit, angle_limit)
	if absf(wanted - orbit_angle) > 0.000001:
		velocity.x = 0.0
		blocked_steps += 1
	var y := position.y + motion.y
	position.y = clampf(y, min_altitude(), max_altitude())
	if absf(y - position.y) > 0.000001:
		velocity.y = 0.0
		blocked_steps += 1
	_apply_orbit()

func edge_margins() -> PackedFloat32Array:
	return PackedFloat32Array([(orbit_angle + angle_limit) * orbit_radius,
		(angle_limit - orbit_angle) * orbit_radius, position.y - min_altitude(),
		max_altitude() - position.y, INF, INF])

func can_be_hit() -> bool:
	return hp > 0 and protection <= 0.0 and not dash.invulnerable() and not invincible

## Returns true only when damage was applied (the round is then consumed by the caller).
func take_hit() -> bool:
	if not can_be_hit(): return false
	hp -= 1
	hits_taken += 1
	protection = hurt_protection
	damaged.emit(hp)
	if hp <= 0: destroyed.emit()
	return true

func _update_look(dt: float) -> void:
	if pivot == null: return
	var bank := -velocity.x / lateral_speed * bank_degrees # Moving screen-right (-X) rolls right.
	var pitch := -velocity.y / vertical_speed * pitch_degrees
	var blend := 1.0 - exp(-attitude_response * dt)
	pivot.rotation.z = lerpf(pivot.rotation.z, deg_to_rad(bank), blend)
	pivot.rotation.x = lerpf(pivot.rotation.x, deg_to_rad(pitch), blend)
	_update_core_color()

func _update_core_color() -> void:
	if _core_material == null: return
	if dash.invulnerable():
		_core_material.albedo_color = Color(0.85, 0.95, 1.0, 0.55)
	elif protection > 0.0:
		var blink := fmod(protection * 12.0, 2.0) < 1.0
		_core_material.albedo_color = Color(1.0, 0.35, 0.3, 1.0 if blink else 0.3)
	else:
		_core_material.albedo_color = Color(0.25, 1.0, 0.9, 1.0)
