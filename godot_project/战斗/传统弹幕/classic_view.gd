extends Node3D
## Rendering only. Model coordinates: right/up. World: +X/-Z.
const Ares = preload("res://战斗/ares07_visual.gd")
var camera: Camera3D
var camera_pitch := 50.0
var camera_distance := 66.0
var camera_fov := 50.0
var camera_focus := Vector3(0, 3.8, -1.5)
var bullet_tips: MultiMesh
var player_node: Node3D
var shield: MeshInstance3D
var core_marker: MeshInstance3D
var actors: Dictionary = {}
var boss_node: Node3D
var turret_nodes: Array[Node3D] = []
var core_node: MeshInstance3D
var saw_node: Node3D
var saw_warning: MeshInstance3D
var saw_arm: MeshInstance3D
var bullet_mesh: MultiMesh
var beam_nodes: Array[MeshInstance3D] = []
var trails: Array[MeshInstance3D] = []
var effects: Array[Dictionary] = []
var ground_marks: Array[MeshInstance3D] = []
var mats: Dictionary = {}
var field := Vector2(76.8, 43.2)

static func world(p: Vector2, height := 3.8) -> Vector3:
	return Vector3(p.x, height, -p.y)

static func bullet_transform(bullet: Dictionary) -> Transform3D:
	var r: float = bullet.r
	var size := Vector3(r, r, r if bullet.hostile else r * 2.5)
	var yaw := atan2(-bullet.v.x, bullet.v.y)
	return Transform3D(Basis(Vector3.UP, yaw).scaled(size), world(bullet.p, 3.8))

func material(color: Color, glow := false) -> StandardMaterial3D:
	var key := str(color) + str(glow)
	if mats.has(key): return mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.42
	m.metallic = 0.32
	m.metallic_specular = 0.65
	if glow:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.emission_enabled = true
		m.emission = color
	mats[key] = m
	return m

func box(parent: Node3D, at: Vector3, size: Vector3, color: Color, glow := false) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	node.mesh = mesh
	node.material_override = material(color, glow)
	node.position = at
	parent.add_child(node)
	return node

func sphere(parent: Node3D, radius: float, color: Color) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radius = radius
	mesh.height = radius * 2
	mesh.radial_segments = 12
	mesh.rings = 6
	n.mesh = mesh
	n.material_override = material(color, true)
	parent.add_child(n)
	return n

func configure(config, production_aircraft := true) -> void:
	field = config.field_size
	camera_pitch = config.camera_pitch_degrees
	camera_distance = config.camera_distance
	camera_fov = config.camera_fov
	var env_node := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("101820")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("a6c5d4")
	env.ambient_light_energy = 0.32
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env_node.environment = env
	add_child(env_node)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, -45, 0)
	sun.light_color = Color("ffe1b3")
	sun.light_energy = 2.0
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 120
	add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-28, 135, 0)
	fill.light_color = Color("86c6ef")
	fill.light_energy = 0.6
	add_child(fill)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.fov = camera_fov
	camera.near = 0.2
	camera.far = 260
	add_child(camera)
	camera.position = camera_focus + Vector3(0, 50, 45)
	camera.look_at(camera_focus, Vector3.UP)
	camera.current = true
	box(self, Vector3(0, -3, 0), Vector3(180, 1, 160), Color("241e20"))
	for i in range(22):
		var mark := box(self, Vector3(sin(i * 8.1) * 45, -2.35, i * 5.0 - 55), Vector3(0.6 + fmod(i * 7.3, 3), 0.1, 3.0), Color("383033"))
		ground_marks.append(mark)
	for side in [-1, 1]:
		box(self, Vector3(side * (field.x * 0.5 + 0.7), -1.5, 0), Vector3(0.16, 0.05, field.y), Color("527478"), true)
	for z in [-1, 1]:
		box(self, Vector3(0, -1.5, z * (field.y * 0.5 + 0.7)), Vector3(field.x, 0.05, 0.16), Color("527478"), true)
	player_node = Node3D.new()
	add_child(player_node)
	if production_aircraft:
		var aircraft := Ares.build(true)
		if aircraft != null:
			var pivot := Node3D.new()
			player_node.add_child(pivot)
			pivot.rotation.y = PI
			pivot.scale = Vector3.ONE * 0.60
			pivot.add_child(aircraft)
			aircraft.position = -Ares.CENTER
		else: _ship(player_node, Color("b6d3da"))
	else: _ship(player_node, Color("b6d3da"))
	# A small luminous cockpit marker makes the real damage region readable.
	core_marker = sphere(self, 0.25, Color("d9fbff"))
	core_marker.material_override = core_marker.material_override.duplicate()
	core_marker.material_override.no_depth_test = true
	shield = MeshInstance3D.new()
	var arc := ImmediateMesh.new()
	arc.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(24):
		var a := lerpf(-PI / 3, PI / 3, float(i) / 24)
		var b := lerpf(-PI / 3, PI / 3, float(i + 1) / 24)
		var inner_a := Vector3(sin(a), 0, -cos(a)) * 3.7
		var outer_a := Vector3(sin(a), 0, -cos(a)) * 4.0
		var inner_b := Vector3(sin(b), 0, -cos(b)) * 3.7
		var outer_b := Vector3(sin(b), 0, -cos(b)) * 4.0
		for vertex in [inner_a, inner_b, outer_a, inner_b, outer_b, outer_a]: arc.surface_add_vertex(vertex)
	arc.surface_end()
	shield.mesh = arc
	shield.material_override = material(Color("63e6f4"), true)
	add_child(shield)
	var mesh := SphereMesh.new()
	mesh.radius = 1.0
	mesh.height = 2.0
	mesh.radial_segments = 16
	mesh.rings = 8
	bullet_mesh = MultiMesh.new()
	bullet_mesh.transform_format = MultiMesh.TRANSFORM_3D
	bullet_mesh.use_colors = true
	bullet_mesh.mesh = mesh
	bullet_mesh.instance_count = config.bullet_capacity
	bullet_mesh.visible_instance_count = 0
	bullet_mesh.custom_aabb = AABB(Vector3(-100, -10, -100), Vector3(200, 30, 200))
	var batch := MultiMeshInstance3D.new()
	batch.multimesh = bullet_mesh
	var bullet_material := material(Color.WHITE, false).duplicate() as StandardMaterial3D
	bullet_material.roughness = 0.22
	bullet_material.metallic = 0.4
	bullet_material.vertex_color_use_as_albedo = true
	bullet_material.emission_enabled = false
	batch.material_override = bullet_material
	batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(batch)
	bullet_tips = MultiMesh.new()
	bullet_tips.transform_format = MultiMesh.TRANSFORM_3D
	bullet_tips.use_colors = true
	bullet_tips.mesh = mesh
	bullet_tips.instance_count = config.bullet_capacity
	bullet_tips.visible_instance_count = 0
	bullet_tips.custom_aabb = bullet_mesh.custom_aabb
	var tips := MultiMeshInstance3D.new()
	tips.multimesh = bullet_tips
	var tip_material := material(Color.WHITE, true).duplicate() as StandardMaterial3D
	tip_material.vertex_color_use_as_albedo = true
	tip_material.emission_enabled = false
	tips.material_override = tip_material
	tips.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(tips)
	for i in range(8):
		var beam := box(self, Vector3.ZERO, Vector3.ONE, Color("ff476b"), true)
		beam.visible = false
		beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		beam_nodes.append(beam)
	boss_node = Node3D.new()
	add_child(boss_node)
	box(boss_node, Vector3.ZERO, Vector3(15, 2.0, 8), Color("55485f"))
	box(boss_node, Vector3(0, 1.6, -1.0), Vector3(7.0, 1.8, 4.8), Color("756885"))
	box(boss_node, Vector3(0, 2.65, -1.8), Vector3(4.6, 0.4, 1.4), Color("65a1b6"))
	for side in [-1, 1]:
		var armor := box(boss_node, Vector3(side * 4.6, 1.3, 0), Vector3(2.2, 1.0, 6.5), Color("958090"))
		armor.rotation.z = side * 0.28
		var wing := box(boss_node, Vector3(side * 9, 0, -0.5), Vector3(8, 1.3, 5), Color("615465"))
		wing.rotation.y = side * 0.18
		box(boss_node, Vector3(side * 6.2, 1.1, -1.8), Vector3(0.3, 0.12, 5), Color("c88558"), true)
	for i in range(4):
		var turret := Node3D.new()
		boss_node.add_child(turret)
		cylinder(turret, Vector3(0, 0.3, 0), 1.65, 1.15, Color("ba7f7c"))
		box(turret, Vector3(0, 0.9, 0), Vector3(2.2, 0.5, 1.8), Color("dda497"))
		for side in [-1, 1]:
			box(turret, Vector3(side * 0.35, 0.8, 1.2), Vector3(0.35, 0.45, 2), Color("f1aa5c"))
		turret_nodes.append(turret)
	core_node = sphere(boss_node, 1.9, Color("c268e4"))
	core_node.position.y = 1.8
	saw_node = Node3D.new()
	add_child(saw_node)
	var disk := MeshInstance3D.new()
	var saw_cylinder := CylinderMesh.new()
	saw_cylinder.top_radius = config.saw_radius
	saw_cylinder.bottom_radius = config.saw_radius
	saw_cylinder.height = 0.65
	saw_cylinder.radial_segments = 24
	disk.mesh = saw_cylinder
	disk.material_override = material(Color("ab775e"))
	saw_node.add_child(disk)
	for i in range(12):
		var a := TAU * i / 12
		var tooth := box(saw_node, Vector3(cos(a), 0, sin(a)) * (config.saw_radius - 0.1), Vector3(1.0, 0.8, 0.8), Color("ffb660"))
		tooth.rotation.y = -a
	saw_warning = box(self, Vector3.ZERO, Vector3.ONE, Color("945748"), true)
	saw_arm = box(self, Vector3.ZERO, Vector3.ONE, Color("675858"))
	resize_camera()

func cylinder(parent: Node3D, at: Vector3, radius: float, length: float, color: Color) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius * 0.85
	mesh.bottom_radius = radius
	mesh.height = length
	mesh.radial_segments = 16
	n.mesh = mesh
	n.material_override = material(color)
	n.position = at
	parent.add_child(n)
	return n

func _ship(parent: Node3D, color: Color) -> void:
	box(parent, Vector3.ZERO, Vector3(1.8, 1.25, 3.5), color)
	var nose := box(parent, Vector3(0, -0.05, -1.7), Vector3(1.4, 0.65, 1.0), color.lightened(0.12))
	nose.rotation.x = -0.28
	box(parent, Vector3(0, 0.88, -0.35), Vector3(1.0, 0.65, 1.7), Color("407f99"))
	for side in [-1, 1]:
		var wing := box(parent, Vector3(side * 1.65, -0.1, 0.45), Vector3(2.5, 0.42, 1.8), color.darkened(0.15))
		wing.rotation.z = side * 0.13
		wing.rotation.y = side * 0.16
		var engine := cylinder(parent, Vector3(side * 1.05, -0.1, 1.0), 0.58, 2.5, Color("494f60"))
		engine.rotation.x = PI / 2
		var nozzle := cylinder(parent, Vector3(side * 1.05, -0.1, 2.2), 0.35, 0.2, Color("dd8656"))
		nozzle.rotation.x = PI / 2
		var fin := box(parent, Vector3(side * 0.7, 1.05, 1.15), Vector3(0.2, 1.5, 1.1), color.lightened(0.2))
		fin.rotation.z = side * -0.18

func resize_camera() -> void:
	if camera == null: return
	camera.fov = camera_fov
	var size := get_viewport().get_visible_rect().size
	var aspect := size.x / maxf(size.y, 1)
	var pitch := deg_to_rad(camera_pitch)
	var eye_direction := Vector3(0, sin(pitch), cos(pitch))
	var distance := camera_distance
	# Fit the near corners and hull tops under perspective, not only the center plane.
	for attempt in range(150):
		camera.position = camera_focus + eye_direction * distance
		camera.look_at(camera_focus, Vector3.UP)
		var fits := true
		for x in [-field.x * 0.5 - 1, field.x * 0.5 + 1]:
			for z in [-field.y * 0.5 - 1, field.y * 0.5 + 1]:
				for height in [0.0, 8.0]:
					var local: Vector3 = camera.transform.affine_inverse() * Vector3(x, height, z)
					var half_y := -local.z * tan(deg_to_rad(camera_fov * 0.5))
					if local.z >= 0 or absf(local.x) > half_y * aspect * 0.93 or absf(local.y) > half_y * 0.88: fits = false
		if fits: break
		distance += 1.0

func flash(at: Vector2) -> void:
	var n := sphere(self, 1.0, Color("ffbb77"))
	n.position = world(at, 3)
	effects.append({"node": n, "age": 0.0})

func clear_effects() -> void:
	for e in effects: e.node.queue_free()
	effects.clear()

func sync(model, dt: float) -> void:
	var active: bool = model.state == "fight" and not model.paused
	var advance := dt if active else 0.0
	player_node.position = world(model.player)
	player_node.visible = model.state != "defeat"
	var roll := 0.0
	if model.roll_left > 0: roll = TAU * (1.0 - model.roll_left / model.config.dodge_invincible)
	player_node.rotation.z = -model.movement.x * 0.2 + roll
	shield.visible = model.shield_left > 0 and fmod(model.shield_left * 9, 1) < 0.7
	shield.position = world(model.player, 4.1)
	shield.rotation.y = atan2(-model.shield_direction.x, model.shield_direction.y)
	core_marker.position = world(model.player, 3.8)
	core_marker.visible = player_node.visible
	var live := {}
	for e in model.enemies:
		live[e.id] = true
		if not actors.has(e.id):
			var n := Node3D.new()
			add_child(n)
			_ship(n, Color("b26652") if e.kind == "skimmer" else Color("847c9c"))
			actors[e.id] = n
		var actor: Node3D = actors[e.id]
		actor.position = world(e.p)
		actor.rotation.y = PI
		actor.scale = Vector3.ONE * (1.08 if e.flash > 0 else 1.0)
		if e.kind == "skimmer" and e.state in ["aim", "dive"]: actor.rotation.y = atan2(-e.dir.x, e.dir.y)
	for id in actors.keys():
		if not live.has(id):
			actors[id].queue_free()
			actors.erase(id)
	for i in range(model.bullets.size()):
		var b: Dictionary = model.bullets[i]
		bullet_mesh.set_instance_transform(i, bullet_transform(b))
		var tip_scale: float = b.r * 0.4
		var tip_at: Vector2 = b.p + b.v.normalized() * b.r * (0.65 if b.hostile else 1.8)
		bullet_tips.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * tip_scale), world(tip_at, 3.8 + b.r * 0.15)))
		bullet_tips.set_instance_color(i, Color("ffefcf") if b.hostile else Color("c5ffff"))
		bullet_mesh.set_instance_color(i, Color("ff6c87") if b.hostile else Color("78f5f4"))
	bullet_mesh.visible_instance_count = model.bullets.size()
	bullet_tips.visible_instance_count = model.bullets.size()
	for i in range(beam_nodes.size()):
		var node := beam_nodes[i]
		node.visible = i < model.beams.size()
		if not node.visible: continue
		var b: Dictionary = model.beams[i]
		var v: Vector2 = b.b - b.a
		node.position = world((b.a + b.b) * 0.5, 4.0)
		node.scale = Vector3(b.width * 2 if b.active else 0.15, 0.12, v.length())
		node.rotation.y = atan2(-v.x, v.y)
		node.material_override = material(Color("ff6982") if b.active else Color("edac68"), true)
	boss_node.visible = not model.boss.is_empty() and model.state != "victory"
	if boss_node.visible:
		boss_node.position = world(model.boss.p)
		boss_node.rotation.y = model.boss.angle if model.boss.phase == "core" else 0.0
		for i in range(4):
			turret_nodes[i].visible = model.boss.turrets[i] > 0
			turret_nodes[i].position = world(model.turret_position(i) - model.boss.p, 0.0)
		core_node.visible = model.boss.phase != "body"
		core_node.material_override = material(Color("64f0de") if model.boss.phase == "core" else Color("ac63c9"), true)
	saw_node.visible = not model.saw.is_empty() and model.saw.phase in ["thrust", "hold", "retract"]
	saw_warning.visible = not model.saw.is_empty() and model.saw.phase == "warn"
	saw_arm.visible = saw_node.visible
	if not model.saw.is_empty():
		saw_node.position = world(model.saw.p)
		saw_node.rotation.y += advance * 20
		saw_warning.position = world((model.saw.rest + model.saw.target) * 0.5, -1.0)
		saw_warning.scale = Vector3(absf(model.saw.target.x - model.saw.rest.x), 0.1, model.config.saw_radius * 2)
		saw_warning.visible = saw_warning.visible and fmod(model.saw.t * 6, 1) < 0.6
		saw_arm.position = world((model.saw.p + model.saw.rest) * 0.5, 1.0)
		saw_arm.scale = Vector3(maxf(0.01, absf(model.saw.p.x - model.saw.rest.x)), 0.6, 1.4)
	for mark in ground_marks:
		mark.position.z += advance * 5
		if mark.position.z > 55: mark.position.z -= 110
	# End effects keep animating, but pause freezes all presentation.
	for i in range(effects.size() - 1, -1, -1):
		var e: Dictionary = effects[i]
		e.age += dt if not model.paused else 0.0
		e.node.scale = Vector3.ONE * (0.3 + e.age * 6)
		if e.age > 0.4:
			e.node.queue_free()
			effects.remove_at(i)
