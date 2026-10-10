class_name CombatEnemy3D
extends Node3D
## Test-range gunship built from simple shapes, facing the player (-Z). It holds still or sweeps
## sideways, and eases its altitude toward the player so it stays above the aircraft on screen.
## Hit volume is a handful of spheres (simplified target volume); the parent must sit at the origin.

signal destroyed_now(point: Vector3)
enum Motion { AUTO, STATIC, SWEEP }

@export var max_hp := 600 ## ~50 s for a perfect aim, longer while dodging (60–90 s debug target).
@export var sweep_amplitude := 10.0
@export var sweep_period := 9.0
@export var auto_static_time := 14.0 ## AUTO: hold still this long (or until 75 % HP), then sweep.
@export var altitude_offset := 3.0
@export var altitude_min := 8.0
@export var altitude_max := 40.0
@export var altitude_response := 0.8

## Local (xyz, radius). Front faces -Z.
const HIT_SPHERES: Array[Vector4] = [
	Vector4(0, 0, 0, 3.0), Vector4(0, 0.2, -4.4, 2.1),
	Vector4(-6.5, 0, 0.5, 2.3), Vector4(6.5, 0, 0.5, 2.3),
	Vector4(-11.0, 0, 0.8, 1.7), Vector4(11.0, 0, 0.8, 1.7)]
const BOUNDS := AABB(Vector3(-12.2, -2.2, -6.6), Vector3(24.4, 4.8, 12.6))
const EMITTER := Vector3(0, 0.2, -6.4)
const MUZZLES := [Vector3(-6.5, 0.0, -2.4), Vector3(6.5, 0.0, -2.4)]

var motion_mode := Motion.AUTO
var home := Vector3(0, 13, 70)
var hp := 400
var time := 0.0
var sweep_time := 0.0
var sweep_weight := 0.0
var velocity := Vector3.ZERO
var flash := 0.0
var visual: Node3D
var _hull_material: StandardMaterial3D
var _emitter_material: StandardMaterial3D

func _ready() -> void:
	_build_visual()

func _material(color: Color, metal := 0.55, rough := 0.5) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.metallic = metal
	material.roughness = rough
	return material

func _part(mesh: Mesh, material: Material, at: Vector3, rotation_deg := Vector3.ZERO, scale_by := Vector3.ONE) -> void:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position = at
	node.rotation_degrees = rotation_deg
	node.scale = scale_by
	visual.add_child(node)

func _build_visual() -> void:
	visual = Node3D.new()
	visual.name = "Visual"
	add_child(visual)
	_hull_material = _material(Color(0.17, 0.19, 0.24))
	_hull_material.emission_enabled = true
	_hull_material.emission = Color(1, 1, 1)
	_hull_material.emission_energy_multiplier = 0.0
	var dark := _material(Color(0.09, 0.1, 0.12), 0.4, 0.7)
	var accent := StandardMaterial3D.new()
	accent.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	accent.albedo_color = Color(1.0, 0.62, 0.18)
	_emitter_material = StandardMaterial3D.new()
	_emitter_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_emitter_material.albedo_color = Color(1.0, 0.3, 0.85)
	var hull := BoxMesh.new()
	hull.size = Vector3(5.0, 3.0, 10.0)
	_part(hull, _hull_material, Vector3.ZERO)
	var nose := SphereMesh.new()
	nose.radius = 1.9
	nose.height = 3.8
	_part(nose, _hull_material, Vector3(0, 0.2, -4.6), Vector3.ZERO, Vector3(1.0, 0.8, 1.3))
	var wing := BoxMesh.new()
	wing.size = Vector3(22.0, 0.6, 5.0)
	_part(wing, _hull_material, Vector3(0, 0, 0.6))
	var pod := CylinderMesh.new()
	pod.top_radius = 0.9
	pod.bottom_radius = 0.9
	pod.height = 5.6
	for x in [-11.0, 11.0]:
		_part(pod, dark, Vector3(x, 0, 0.8), Vector3(90, 0, 0))
	var engine := CylinderMesh.new()
	engine.top_radius = 1.0
	engine.bottom_radius = 1.2
	engine.height = 3.0
	for x in [-2.3, 2.3]:
		_part(engine, dark, Vector3(x, 0.2, 5.6), Vector3(90, 0, 0))
	var stripe := BoxMesh.new()
	stripe.size = Vector3(7.0, 0.1, 0.5)
	for x in [-6.5, 6.5]:
		_part(stripe, accent, Vector3(x, 0.36, -1.2))
	var emitter := SphereMesh.new()
	emitter.radius = 0.45
	emitter.height = 0.9
	for muzzle in MUZZLES:
		_part(emitter, _emitter_material, muzzle)

func reset() -> void:
	hp = max_hp
	time = 0.0
	sweep_time = 0.0
	sweep_weight = 0.0
	velocity = Vector3.ZERO
	flash = 0.0
	position = home
	rotation = Vector3.ZERO
	if visual != null: visual.visible = true
	_apply_flash()

func alive() -> bool:
	return hp > 0

func step(dt: float, player_core: Vector3) -> void:
	if not alive() or dt <= 0.0: return
	time += dt
	var sweeping := motion_mode == Motion.SWEEP or (motion_mode == Motion.AUTO and (time > auto_static_time or hp < max_hp * 0.75))
	sweep_weight = move_toward(sweep_weight, 1.0 if sweeping else 0.0, dt * 0.5)
	if sweep_weight > 0.0: sweep_time += dt
	var x := home.x + sin(sweep_time * TAU / sweep_period) * sweep_amplitude * sweep_weight
	var target_y := clampf(player_core.y + altitude_offset, altitude_min, altitude_max)
	var y := lerpf(position.y, target_y, 1.0 - exp(-altitude_response * dt))
	var next := Vector3(x, y, home.z)
	velocity = (next - position) / dt
	position = next
	face_player(player_core, dt)
	flash = maxf(0.0, flash - dt * 6.0)
	_apply_flash()

func face_player(core: Vector3, dt: float) -> void:
	var toward := core - position
	rotation.y = lerp_angle(rotation.y, atan2(-toward.x, -toward.z), 1.0 - exp(-8.0 * dt))
	rotation.z = 0.0 # Weapon and hit transforms stay aligned with the visible airframe.

func muzzle_positions() -> PackedVector3Array:
	var positions := PackedVector3Array()
	for muzzle in MUZZLES: positions.append(global_transform * muzzle)
	return positions

func set_weapon_glow(strength: float) -> void:
	if _emitter_material != null:
		_emitter_material.albedo_color = Color(1.0, 0.22, 0.65) * (0.8 + 1.8 * strength)

func _apply_flash() -> void:
	if _hull_material != null: _hull_material.emission_energy_multiplier = flash * 1.5

func aim_point() -> Vector3:
	return position

func emitter_position() -> Vector3:
	return global_transform * EMITTER

func hit_spheres() -> Array[Vector4]:
	var out: Array[Vector4] = []
	if not alive(): return out
	for sphere in HIT_SPHERES:
		var centre := global_transform * Vector3(sphere.x, sphere.y, sphere.z)
		out.append(Vector4(centre.x, centre.y, centre.z, sphere.w))
	return out

## Returns true when this hit destroyed the gunship.
func apply_damage(amount: int, point: Vector3) -> bool:
	if not alive(): return false
	hp = maxi(0, hp - amount)
	flash = 1.0
	if hp > 0: return false
	visual.visible = false
	destroyed_now.emit(point)
	return true

## Screen rectangle for the target bracket.
func bracket_rect(camera: Camera3D) -> Rect2:
	var rect := Rect2()
	var first := true
	for i in 8:
		var corner := global_transform * BOUNDS.get_endpoint(i)
		if camera.is_position_behind(corner): continue
		var p := camera.unproject_position(corner)
		if first: rect = Rect2(p, Vector2.ZERO)
		else: rect = rect.expand(p)
		first = false
	return rect
