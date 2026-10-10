class_name BulletField3D
extends Node3D
## Enemy rounds in one pooled manager: packed arrays + MultiMesh drawing, no per-round nodes,
## lights, shadows or rigid bodies. Drawing and damage are separate. Each step moves every round,
## stops it on the environment, and runs a continuous (swept) test against the player core, so
## screen-space overlap never counts as a hit and fast relative motion cannot tunnel.

const ROUND_SHADER := preload("res://战斗/combat_round.gdshader")
const TRAIL_SHADER := preload("res://战斗/combat_trail.gdshader")

@export var capacity := 1024
var arena_center := Vector3.ZERO
var arena_radius := 72.0 ## Once beyond the entire flight surface, bullets can safely fade.
@export var max_life := 14.0
@export var grow_time := 0.06 ## Rounds scale up as they appear, part of the warning read.
@export var trail_length := 2.0
## Retirement uses arena radius, so a bullet at a different azimuth stays dangerous.
@export var spent_fade := 0.3
@export var core_color := Color(1.0, 0.96, 1.0)
@export var rim_color := Color(1.0, 0.16, 0.82)

var space: CombatSpace3D
var pos := PackedVector3Array()
var vel := PackedVector3Array()
var radius := PackedFloat32Array()
var hold := PackedFloat32Array() ## Seconds a round waits in place before moving (telegraph).
var age := PackedFloat32Array()
var spent := PackedFloat32Array() ## 0 = live; > 0 = seconds since it passed the core.
var count := 0
var spawned_total := 0
var hits_total := 0
var blocked_total := 0
var spent_total := 0
var _rounds: MultiMesh
var _trails: MultiMesh

func configure(combat_space: CombatSpace3D) -> void:
	space = combat_space
	# Packed arrays are values: resize each member directly, not through a temporary list.
	pos.resize(capacity)
	vel.resize(capacity)
	radius.resize(capacity)
	hold.resize(capacity)
	age.resize(capacity)
	spent.resize(capacity)
	var sphere := SphereMesh.new()
	sphere.radius = 1.0
	sphere.height = 2.0
	sphere.radial_segments = 14
	sphere.rings = 7
	var round_material := ShaderMaterial.new()
	round_material.shader = ROUND_SHADER
	round_material.set_shader_parameter("core_color", core_color)
	round_material.set_shader_parameter("rim_color", rim_color)
	_rounds = _multimesh("Rounds", sphere, round_material)
	var streak := CylinderMesh.new()
	streak.top_radius = 0.5
	streak.bottom_radius = 0.5
	streak.height = 1.0
	streak.radial_segments = 8
	streak.rings = 1
	streak.cap_top = false
	streak.cap_bottom = false
	var trail_material := ShaderMaterial.new()
	trail_material.shader = TRAIL_SHADER
	trail_material.set_shader_parameter("color", rim_color)
	_trails = _multimesh("Trails", streak, trail_material)

func _multimesh(node_name: String, mesh: Mesh, material: Material) -> MultiMesh:
	var multimesh := MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = true
	multimesh.mesh = mesh
	multimesh.instance_count = capacity
	multimesh.visible_instance_count = 0
	multimesh.custom_aabb = AABB(Vector3(-300, -60, -120), Vector3(600, 260, 520))
	var node := MultiMeshInstance3D.new()
	node.name = node_name
	node.multimesh = multimesh
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	return multimesh

func spawn(at: Vector3, velocity: Vector3, round_radius: float, delay := 0.0) -> bool:
	if count >= capacity: return false
	pos[count] = at
	vel[count] = velocity
	radius[count] = round_radius
	hold[count] = delay
	age[count] = 0.0
	spent[count] = 0.0
	count += 1
	spawned_total += 1
	return true

func clear() -> void:
	count = 0
	_redraw()

## Draws one hidden instance so the round and trail shaders compile while the READY panel is up,
## not on the first burst (capture r1 had a 132 ms hitch). The next clear/step hides it again.
func warm_up() -> void:
	if _rounds == null: return
	var hidden := Transform3D(Basis.from_scale(Vector3.ONE * 0.01), Vector3(0, -50, 60))
	_rounds.set_instance_transform(0, hidden)
	_trails.set_instance_transform(0, hidden)
	_rounds.visible_instance_count = 1
	_trails.visible_instance_count = 1

func reset_stats() -> void:
	spawned_total = 0
	hits_total = 0
	blocked_total = 0
	spent_total = 0

## Advances all rounds. `on_core_contact` is called once per contact and returns true when damage
## was applied; only then is the round consumed, so one round can never damage twice.
func step(dt: float, core_from: Vector3, core_to: Vector3, core_radius: float, on_core_contact: Callable) -> int:
	var hits := 0
	var i := 0
	while i < count:
		var p0 := pos[i]
		var p1 := p0
		var moving := hold[i] <= 0.0
		if moving: p1 = p0 + vel[i] * dt
		else: hold[i] -= dt
		age[i] += dt
		var r := radius[i]
		var remove := age[i] > max_life
		if spent[i] > 0.0:
			spent[i] += dt
			remove = remove or spent[i] >= spent_fade
		elif not remove:
			var t_env := space.segment_blocked(p0, p1, r) if moving else -1.0
			var t_hit := CombatSpace3D.swept_contact(p0, p1, core_from, core_to, r + core_radius)
			if t_hit >= 0.0 and (t_env < 0.0 or t_hit <= t_env) and on_core_contact.call():
				remove = true
				hits += 1
			elif t_env >= 0.0:
				remove = true
				blocked_total += 1
			elif moving and Vector2(p1.x - arena_center.x, p1.z - arena_center.z).length() > arena_radius + r + core_radius + 1.0:
				spent[i] = 0.0001
				spent_total += 1
		pos[i] = p1
		if remove: _remove(i)
		else: i += 1
	hits_total += hits
	_redraw()
	return hits

func _remove(i: int) -> void:
	count -= 1
	pos[i] = pos[count]
	vel[i] = vel[count]
	radius[i] = radius[count]
	hold[i] = hold[count]
	age[i] = age[count]
	spent[i] = spent[count]

func _redraw() -> void:
	if _rounds == null: return
	for i in count:
		var grow := clampf(age[i] / grow_time, 0.0, 1.0)
		var fade := 1.0 if spent[i] <= 0.0 else clampf(1.0 - spent[i] / spent_fade, 0.0, 1.0)
		var s := radius[i] * (0.15 + 0.85 * grow) * fade
		_rounds.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * s), pos[i]))
		# Optional held rounds pulse; the gunship pattern emits immediately from its muzzles.
		var pulse := 1.0 + (0.25 * sin(age[i] * 18.0) if hold[i] > 0.0 else 0.0)
		_rounds.set_instance_color(i, Color(pulse, pulse, pulse, 1.0))
		var v := vel[i]
		var speed := v.length()
		if hold[i] > 0.0 or speed < 0.01:
			_trails.set_instance_color(i, Color(1, 1, 1, 0))
			_trails.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * 0.001), pos[i]))
			continue
		var dir := v / speed
		var side := dir.cross(Vector3.UP)
		if side.length() < 0.01: side = dir.cross(Vector3.RIGHT)
		side = side.normalized()
		var up := side.cross(dir).normalized()
		# Spent rounds shrink their trail with the round (capture r2 showed long leftover streaks).
		var width := radius[i] * 0.9 * grow * fade
		var length := trail_length * fade
		var basis := Basis(side * width, dir * maxf(length, 0.001), up * width)
		_trails.set_instance_transform(i, Transform3D(basis, pos[i] - dir * (length * 0.5 + radius[i] * 0.5)))
		_trails.set_instance_color(i, Color(1, 1, 1, 0.9 * fade))
	_rounds.visible_instance_count = count
	_trails.visible_instance_count = count
