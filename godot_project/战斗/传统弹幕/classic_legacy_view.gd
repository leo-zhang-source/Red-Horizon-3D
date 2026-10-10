extends "res://战斗/传统弹幕/classic_view.gd"
## Inverse projection preserves the original pixel positions/speeds/hitboxes at any window size.
## Only the presentation is 3D; camera distance never changes the authoritative gameplay area.
var shake_offset := Vector2.ZERO
var viewport_size := Vector2(1280, 720)
var reaper_guns: Dictionary = {}
var effect_nodes: Dictionary = {}
var ground_scroll := 0.0
var ground_surface: MeshInstance3D
var ground_material: ShaderMaterial
var ui_draw: Node2D
var hull_meshes: Dictionary = {}
var muzzle_meshes: Array[MeshInstance3D] = []
var shield_hits: Array[MeshInstance3D] = []

func resize_camera() -> void:
	if camera == null: return
	camera.fov = camera_fov
	camera.position = camera_focus + Vector3(0, sin(deg_to_rad(camera_pitch)), cos(deg_to_rad(camera_pitch))) * camera_distance
	camera.look_at(camera_focus, Vector3.UP)
	viewport_size = get_viewport().get_visible_rect().size

func pixel_world(pixel: Vector2, height := 3.8) -> Vector3:
	var p := pixel - shake_offset
	var origin := camera.project_ray_origin(p)
	var ray := camera.project_ray_normal(p)
	var distance := (height - origin.y) / minf(ray.y, -0.02)
	return origin + ray * distance

func pixel_basis(at: Vector2, radians := 0.0, units := 50.0) -> Basis:
	var c := pixel_world(at)
	var x := pixel_world(at + Vector2.RIGHT.rotated(radians) * units) - c
	var z := pixel_world(at + Vector2.DOWN.rotated(radians) * units) - c
	return Basis(x, Vector3.UP * sqrt(x.length() * z.length()), z)

func pose(node: Node3D, at: Vector2, rotation_2d := 0.0, factor := 1.0) -> void:
	node.transform = Transform3D(pixel_basis(at, rotation_2d).scaled(Vector3.ONE * factor), pixel_world(at))

func reset_visuals() -> void:
	for n in actors.values(): n.queue_free()
	actors.clear()
	for n in reaper_guns.values(): n.queue_free()
	reaper_guns.clear()
	for n in effect_nodes.values(): n.queue_free()
	effect_nodes.clear()
	for n in hull_meshes.values(): n.queue_free()
	hull_meshes.clear()
	for n in muzzle_meshes: n.queue_free()
	muzzle_meshes.clear()
	clear_effects()
	bullet_mesh.visible_instance_count = 0
	bullet_tips.visible_instance_count = 0
	ground_scroll = 0.0

func _ensure_background(game: Node2D) -> void:
	if ground_surface != null: return
	# Preserve the original two-strip scrolling backdrop behind the 3D actors.
	ground_surface = MeshInstance3D.new()
	var mesh := QuadMesh.new()
	mesh.size = Vector2(2, 2)
	ground_surface.mesh = mesh
	ground_surface.extra_cull_margin = 1000
	ground_surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var shader := Shader.new()
	shader.code = "shader_type spatial; render_mode unshaded, cull_disabled, depth_draw_never; uniform sampler2D top_tex: source_color; uniform sampler2D bottom_tex: source_color; uniform float segment_pixels; uniform float scroll_pixels; uniform vec2 viewport_pixels; void vertex(){ 
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
 POSITION=vec4(VERTEX.xy, 1.0, 1.0);
#else
 POSITION=vec4(VERTEX.xy, 0.0, 1.0);
#endif
 } void fragment(){ float y=mod(SCREEN_UV.y*viewport_pixels.y-scroll_pixels,segment_pixels*2.0); vec2 uv=vec2(SCREEN_UV.x,mod(y,segment_pixels)/segment_pixels); ALBEDO=(y<segment_pixels?texture(top_tex,uv):texture(bottom_tex,uv)).rgb; }"
	ground_material = ShaderMaterial.new()
	ground_material.shader = shader
	ground_material.set_shader_parameter("top_tex", game.get_node("Background/Top").texture)
	ground_material.set_shader_parameter("bottom_tex", game.get_node("Background/Bottom").texture)
	ground_surface.material_override = ground_material
	add_child(ground_surface)
	# Hide v03's generic floor and boundary rectangle; all gameplay bounds now match the original viewport.
	for child in get_children():
		if child is MeshInstance3D and child != ground_surface and child.position.y < 0: child.visible = false
	for mark in ground_marks: mark.visible = false

func _beam(index: int, origin: Vector2, end: Vector2, width: float, active: bool) -> void:
	if index >= beam_nodes.size():
		beam_nodes.append(box(self, Vector3.ZERO, Vector3.ONE, Color("ff6982"), true))
	var a := pixel_world(origin)
	var b := pixel_world(end)
	var center := (origin + end) * 0.5
	var normal := (end-origin).normalized().orthogonal()
	var wide := pixel_world(center+normal*width)-pixel_world(center-normal*width)
	var node := beam_nodes[index]
	node.visible = true
	node.transform = Transform3D(Basis(wide, Vector3.UP*0.2, b-a), (a+b)*0.5)
	node.material_override = material(Color("ff6982") if active else Color("edac68"), true)

func sync_legacy(game: Node2D, session, dt: float) -> void:
	viewport_size = Vector2(game.get_viewport_rect().size)
	var old_camera = game.get_node("ShakeCamera")
	shake_offset = old_camera.offset
	_sync_background(game)
	var player = game.get_node("Player")
	pose(player_node, player.global_position)
	player_node.rotate_object_local(Vector3.FORWARD, player._sprite.rotation)
	if player._dodging:
		var fraction: float = (player._roll.frame + player._roll.frame_progress) / player._roll.sprite_frames.get_frame_count("roll")
		player_node.rotate_object_local(Vector3.FORWARD, fraction * TAU)
	player_node.visible = not player._dying
	pose(core_marker, player.global_position)
	core_marker.visible = player_node.visible
	shield.visible = player._shield_timer > 0
	shield.material_override = material(Color("63e6f4") * player._shield_alpha, true)
	pose(shield, player.global_position, player._shield_angle+PI*0.5)
	var live := {}
	for n in hull_meshes.values(): n.visible = false
	for n in muzzle_meshes: n.visible = false
	for n in shield_hits: n.visible = false
	var beam_count := 0
	var current_boss: Node = null
	var arm: Node = null
	for e in session.get_nodes_in_group("enemy"):
		if e.is_in_group("boss"):
			current_boss = e
			continue
		if e.get_script().resource_path.ends_with("mech_arm.gd"):
			arm = e
			continue
		var id: int = e.get_instance_id()
		live[id] = true
		var reaper: bool = e.is_in_group("side_reaper")
		if not actors.has(id):
			var actor := Node3D.new()
			add_child(actor)
			_ship(actor, Color("847c9c") if reaper else Color("b26652"))
			actors[id] = actor
			if reaper:
				var gun := Node3D.new()
				add_child(gun)
				cylinder(gun, Vector3.ZERO, 1.0, 0.8, Color("cdad9b"))
				box(gun, Vector3(0, 0.5, -2.3), Vector3(0.6, 0.5, 4.6), Color("cabaac"))
				reaper_guns[id] = gun
		pose(actors[id], e.global_position, e.rotation + (0.0 if reaper else PI), 1.3 if reaper else 1.0)
		_blink_actor(actors[id], e.modulate.r)
		if reaper:
			pose(reaper_guns[id], e._barrel.global_position, e._barrel.global_rotation)
			if e._aim_line.visible:
				var line: Line2D = e._aim_line
				_beam(beam_count, line.to_global(line.points[0]), line.to_global(line.points[1]), line.width*0.5, false)
				beam_count += 1
			if e._laser.visible:
				var at: Vector2 = e._muzzle.global_position
				_beam(beam_count, at, at+(e._locked_target-at).normalized()*3000.0, e.hit_width, true)
				beam_count += 1
	for id in actors.keys():
		if not live.has(id):
			actors[id].queue_free()
			actors.erase(id)
			if reaper_guns.has(id):
				reaper_guns[id].queue_free()
				reaper_guns.erase(id)
	boss_node.visible = is_instance_valid(current_boss)
	if boss_node.visible:
		var b = current_boss
		pose(boss_node, b.global_position, b.global_rotation)
		for child in boss_node.get_children():
			if child is MeshInstance3D and child != core_node: child.visible = false
		_hull("body", b.get_node("CollisionPolygon2D"), 2.0, Color("615465")*b._body.modulate.r)
		var gun_index := 0
		for i in range(b._shield_str.size()):
			if i >= shield_hits.size(): shield_hits.append(sphere(self, 0.7, Color("67e6fa")))
			shield_hits[i].visible = b._shield_str[i] > 0
			if b._shield_str[i] > 0:
				var hit: Vector2 = b._shield.to_global((b._shield_hits[i]-Vector2.ONE*0.5)*b._shield.texture.get_size())
				pose(shield_hits[i], hit, 0, b._shield_str[i])
		for i in range(4):
			var t: Dictionary = b._turrets[i]
			var node := turret_nodes[i]
			node.visible = not t.dead
			if t.dead: continue
			# Global transforms prevent the banked carrier from rotating turret aim twice.
			node.global_transform = Transform3D(pixel_basis(t.pivot.global_position, t.pivot.global_rotation), pixel_world(t.pivot.global_position))
			for child in node.get_children():
				if child is MeshInstance3D: child.visible = false
			if not t.dead:
				var shapes = t.sprite.find_children("*", "CollisionPolygon2D", true, false)
				if not shapes.is_empty(): _hull("turret%d" % i, shapes[0], 1.4, Color("ba7f7c")*t.sprite.modulate.r)
				for muzzle in t.muzzles:
					_gun(gun_index, t.sprite.global_position, muzzle.global_position)
					gun_index += 1
		core_node.visible = b._core_alive
		if is_instance_valid(b._core):
			core_node.global_transform = Transform3D(pixel_basis(b._core.global_position), pixel_world(b._core.global_position))
		if b._laser_warn.visible:
			var line: Line2D = b._laser_warn
			_beam(beam_count, line.to_global(line.points[0]), line.to_global(line.points[1]), line.width*0.5, false)
			beam_count += 1
		if b._laser_beam.visible:
			var at: Vector2 = b._core_muzzle.global_position
			_beam(beam_count, at, at+Vector2.from_angle(b._laser_angle)*3000, b.laser_hit_width, true)
			beam_count += 1
	for i in range(beam_count, beam_nodes.size()): beam_nodes[i].visible = false
	saw_node.visible = is_instance_valid(arm) and arm._saw.visible
	saw_arm.visible = saw_node.visible
	saw_warning.visible = is_instance_valid(arm) and arm._warn.visible
	if is_instance_valid(arm):
		pose(saw_node, arm._saw.global_position, arm._saw.rotation)
		pose(saw_arm, arm.global_position)
		saw_arm.scale *= Vector3(20, 1, 2)
		pose(saw_warning, arm._warn.global_position)
		saw_warning.scale *= Vector3(25, 0.1, 10)
	var bullets: Array = session.get_nodes_in_group("bullet") + session.get_nodes_in_group("enemy_bullet")
	if bullet_mesh.instance_count < bullets.size():
		bullet_mesh.instance_count = bullets.size()+256
		bullet_tips.instance_count = bullet_mesh.instance_count
	for i in range(bullets.size()):
		var b = bullets[i]
		var at: Vector2 = b.global_position
		var radius := 12.0
		var length := 32.0
		var col = b.get_node_or_null("CollisionShape2D")
		if col != null and col.shape != null:
			var rect: Rect2 = col.shape.get_rect()
			radius = rect.size.x*0.5*absf(col.global_scale.x)
			length = rect.size.y*0.5*absf(col.global_scale.y)
			at = col.to_global(rect.get_center())
		var hostile: bool = b.is_in_group("enemy_bullet")
		var basis := pixel_basis(at, b.global_rotation, 1.0)
		basis = Basis(basis.x*radius, basis.y*maxf(radius, 6), basis.z*length)
		bullet_mesh.set_instance_transform(i, Transform3D(basis, pixel_world(at)))
		bullet_mesh.set_instance_color(i, Color("ff6c87") if hostile else Color("78f5f4"))
		bullet_tips.set_instance_transform(i, Transform3D(basis.scaled(Vector3(0.35,0.35,0.35)), pixel_world(at)+basis.y*0.8))
		bullet_tips.set_instance_color(i, Color("ffefcf") if hostile else Color("c5ffff"))
	bullet_mesh.visible_instance_count = bullets.size()
	bullet_tips.visible_instance_count = bullets.size()
	_sync_effects(game)
	# Animated source frames keep their authored timings; local slowdown does not touch the host.
	for sprite in game.find_children("*", "AnimatedSprite2D", true, false): sprite.speed_scale = session.time_scale

func _sync_effects(game: Node2D) -> void:
	var alive := {}
	for sprite in game.find_children("*", "AnimatedSprite2D", true, false):
		if sprite.name == &"Roll" or not sprite.visible or not sprite.is_playing(): continue
		var id: int = sprite.get_instance_id()
		alive[id] = true
		if not effect_nodes.has(id):
			var node := Node3D.new()
			add_child(node)
			sphere(node, 2, Color("ffbb77"))
			for i in range(8):
				var debris := box(node, Vector3(cos(i),sin(i*3)*0.5,sin(i))*3, Vector3(0.5,0.5,0.9), Color("cf8a4d"))
				debris.rotation = Vector3(i,i*2,i*3)
			effect_nodes[id] = node
		var progress: float = (sprite.frame+sprite.frame_progress)/maxf(1, sprite.sprite_frames.get_frame_count(sprite.animation))
		pose(effect_nodes[id], sprite.global_position, 0, 0.2+progress*3)
	for id in effect_nodes.keys():
		if not alive.has(id):
			effect_nodes[id].queue_free()
			effect_nodes.erase(id)

# Extruded authored outlines make the carrier and turret silhouettes agree with their real hit regions.
func _hull(key: String, shape: CollisionPolygon2D, thickness: float, color: Color) -> void:
	if not hull_meshes.has(key):
		var node := MeshInstance3D.new()
		add_child(node)
		hull_meshes[key] = node
	var node: MeshInstance3D = hull_meshes[key]
	node.visible = true
	var polygon := shape.polygon
	var indices := Geometry2D.triangulate_polygon(polygon)
	if indices.is_empty(): return
	var mesh := ImmediateMesh.new()
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	var vertices: Array[Vector3] = []
	for point in polygon: vertices.append(pixel_world(shape.to_global(point)))
	var height := Vector3.UP * thickness * pixel_basis(shape.global_position).y.length()
	for i in range(0, indices.size(), 3):
		mesh.surface_set_normal(Vector3.UP)
		for k in range(3): mesh.surface_add_vertex(vertices[indices[i+k]]+height)
	for i in range(vertices.size()):
		var a := vertices[i]
		var b := vertices[(i+1)%vertices.size()]
		mesh.surface_set_normal((b-a).cross(Vector3.UP).normalized())
		for vertex in [a,b,b+height,a,b+height,a+height]: mesh.surface_add_vertex(vertex)
	mesh.surface_end()
	node.mesh = mesh
	node.material_override = material(color)
	node.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED

func _gun(index: int, start: Vector2, end: Vector2) -> void:
	if index >= muzzle_meshes.size(): muzzle_meshes.append(box(self, Vector3.ZERO, Vector3.ONE, Color("d5ad93")))
	var a := pixel_world(start)+Vector3.UP
	var b := pixel_world(end)+Vector3.UP
	var width := pixel_basis(start,0.0,18.0).x.length()
	var node := muzzle_meshes[index]
	node.visible = true
	node.position = (a+b)*0.5
	node.scale = Vector3(width,width,maxf(0.01,a.distance_to(b)))
	if a.distance_to(b)>0.01:node.look_at(b,Vector3.UP)

func _blink_actor(actor: Node3D, brightness: float) -> void:
	for node in actor.find_children("*", "MeshInstance3D", true, false):
		if node.material_override is StandardMaterial3D:
			if not node.has_meta("base_color"):node.set_meta("base_color", node.material_override.albedo_color)
			node.material_override = material(node.get_meta("base_color")*brightness)

func _sync_background(game: Node2D) -> void:
	_ensure_background(game)
	ground_material.set_shader_parameter("viewport_pixels", viewport_size)
	ground_material.set_shader_parameter("segment_pixels", game.get_node("Background").repeat_size.y*0.5)
	ground_material.set_shader_parameter("scroll_pixels", game.get_node("Background").scroll_offset.y)
