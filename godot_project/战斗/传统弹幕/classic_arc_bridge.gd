extends Node3D
## Adapts the legacy wave/health/audio clock to the first range's real 3D movement.
## No copied combat scene root: pause, timers, results and audio remain encounter-local.
const SCALE := 50.0
var host
var game: Node2D
var session
var view
var source
var player: CombatPlayer3D
var chase: CombatCamera3D
var space: CombatSpace3D
var rounds: Dictionary = {}
var targets: Array[Dictionary] = []
var beams: Array[Dictionary] = []
var intent := Vector3.ZERO
var aim_point := Vector3.ZERO
var trigger_latched := true
var drive_externally := false
var external_trigger := false
var external_cursor := Vector2.ZERO
var overlay: CanvasLayer
var reticle: Control
var hint: Label
var dash_buffer_left := 0.0
var shots_hit := 0
var contacts := 0
var shield_direction := Vector3.BACK
var finale_started := false

func configure(legacy: Node2D, local_session, renderer) -> void:
	game = legacy
	session = local_session
	view = renderer
	view.bridge = self
	source = game.get_node("Player")
	space = CombatSpace3D.new(AABB(Vector3(-90,4,-15), Vector3(180,40,100)), 0)
	player = CombatPlayer3D.new()
	player.orbit_center = Vector3(0,21,70)
	player.orbit_radius = 72.0
	# Same legacy movement speed expressed in metres (50 pixels = 1 metre).
	player.lateral_speed = source.speed / SCALE
	player.vertical_speed = source.speed / SCALE
	# Reach full speed in ~0.17s and stop in ~0.13s, without changing top speed.
	player.acceleration = 180.0
	player.deceleration = 240.0
	player.attitude_response = 12.0
	add_child(player)
	var visual: Node3D = Ares07Visual.build() if host.production_aircraft else Node3D.new()
	player.configure(space, visual)
	player.reset(Vector3(0,17,-2))
	player.invincible = true # Health is owned by the original player; never duplicate it here.
	chase = CombatCamera3D.new()
	chase.back_distance = host.camera_distance
	chase.follow_response = 18.0
	add_child(chase)
	chase.configure(player, player.core_position())
	chase.current = true
	view.camera.current = false
	view.camera = chase
	view.camera.far = 1600
	process_physics_priority = 90000 # After legacy emitters/motion, before the presentation.
	source.global_position = view.world_pixel(player.global_position)
	overlay = CanvasLayer.new()
	overlay.layer = 2
	add_child(overlay)
	reticle = Control.new()
	reticle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(reticle)
	reticle.draw.connect(_draw_reticle)
	hint = Label.new()
	hint.position = Vector2(20,60)
	hint.add_theme_font_size_override("font_size", 17)
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(hint)

func active() -> bool:
	return is_instance_valid(source) and not session.paused and not source._dying and not source._finale and host.last_result.is_empty()

func move_player(dt: float, direction: Vector2) -> void:
	intent = Vector3(-direction.x, -direction.y, 0)
	if dash_buffer_left > 0.0:
		if player.dash.try_start(intent): dash_buffer_left = 0.0
		else: dash_buffer_left = maxf(0.0, dash_buffer_left-dt)
	player.step(dt, intent, false)
	source.global_position = view.world_pixel(player.global_position)
	source.velocity = Vector2.ZERO
	# First range dash owns charge/motion/invulnerability; old health/hurt protection remains intact.
	source._dodge_cd = (1.0-player.dash.charge_fraction())*player.dash.recharge_time

func start_dash() -> void:
	if not active(): return
	# Read the current keys, not last frame's direction (direction+Space can arrive together).
	var chosen := intent
	if not drive_externally:
		var keys := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
		keys += Vector2(int(Input.is_key_pressed(KEY_D))-int(Input.is_key_pressed(KEY_A)), int(Input.is_key_pressed(KEY_S))-int(Input.is_key_pressed(KEY_W)))
		keys = keys.limit_length(1.0)
		chosen = Vector3(-keys.x,-keys.y,0)
	if player.dash.try_start(chosen): dash_buffer_left = 0.0
	elif chosen.length_squared() < 0.04: dash_buffer_left = 0.08

func wants_fire() -> bool:
	var down := external_trigger if drive_externally else Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
	if not down: trigger_latched = false
	return active() and down and not trigger_latched

func _physics_process(dt: float) -> void:
	if not is_instance_valid(source): return
	if not active():
		trigger_latched = true
		dash_buffer_left = 0.0
		return
	dt *= session.time_scale
	# Update the camera before aiming/emitting, so shots use the current moving view.
	chase.step(dt)
	_update_targets()
	_update_aim(external_cursor if drive_externally else get_viewport().get_mouse_position())
	_adopt_rounds()
	_step_rounds(dt)
	_update_beams()
	_check_contacts()

func _update_aim(cursor: Vector2) -> void:
	var origin := chase.project_ray_origin(cursor)
	var ray := chase.project_ray_normal(cursor)
	var forward := player.forward_direction()
	var denom := ray.dot(forward)
	aim_point = origin + ray * 120.0
	if denom > 0.01: aim_point = origin + ray * maxf(1, (player.orbit_center-origin).dot(forward)/denom)
	# Exact cursor ray: select the intersected surface, never a nearby target centre.
	var ray_end := origin + ray * chase.far
	var best := INF
	for target in targets:
		var hit := _target_hit(origin,ray_end,target,0.0)
		if hit >= 0.0 and hit < best:
			best = hit
			aim_point = origin.lerp(ray_end,hit)

func _shot_direction(origin: Vector3) -> Vector3:
	return origin.direction_to(aim_point)

func _adopt_rounds() -> void:
	for bullet in session.get_nodes_in_group("bullet") + session.get_nodes_in_group("enemy_bullet"):
		if bullet.is_queued_for_deletion() or rounds.has(bullet.get_instance_id()): continue
		var hostile: bool = bullet.is_in_group("enemy_bullet")
		var origin: Vector3 = view.pixel_world(bullet.global_position)
		var velocity := Vector3.ZERO
		if hostile:
			var direction := Vector2.DOWN
			if "direction" in bullet: direction = bullet.direction
			var flat := Vector3(-direction.x, 0, -direction.y)
			var slope: float = (player.core_position().y-origin.y)/maxf(1, Vector2(player.position.x-origin.x, player.position.z-origin.z).length())
			velocity = Vector3(flat.x, slope, flat.z).normalized() * bullet.speed/SCALE
		else:
			# Original main/side muzzle offsets, rotated with the actual aircraft heading.
			var relative: Vector2 = bullet.global_position-source.global_position
			origin = player.core_position() + player.global_basis * Vector3(-relative.x, 0, -relative.y)/SCALE
			velocity = _shot_direction(origin)*bullet.speed/SCALE
		var radius := 0.2
		var length := 0.5
		var col: CollisionShape2D = bullet.get_node_or_null("CollisionShape2D")
		if col != null and col.shape != null:
			radius = col.shape.get_rect().size.x*0.5*absf(col.global_scale.x)/SCALE
			length = col.shape.get_rect().size.y*0.5*absf(col.global_scale.y)/SCALE
		rounds[bullet.get_instance_id()] = {"node":bullet, "p":origin, "v":velocity, "r":radius, "length":length, "hostile":hostile, "age":0.0}

func _step_rounds(dt: float) -> void:
	for id in rounds.keys():
		var round: Dictionary = rounds[id]
		if not is_instance_valid(round.node) or round.node.is_queued_for_deletion():
			rounds.erase(id)
			continue
		var a: Vector3 = round.p
		var b: Vector3 = a + round.v*dt
		round.age += dt
		var consumed := false
		if round.hostile:
			var contact := CombatSpace3D.swept_contact(a,b,player.core_before,player.core_position(),round.r+0.7)
			if contact >= 0:
				_hit_player(a)
				consumed = true
			elif source._shield_timer > 0:
				var shield_t := CombatSpace3D.swept_contact(a,b,player.core_before,player.core_position(),source.shield_radius/SCALE+round.r)
				if shield_t >= 0:
					var hit_dir := player.core_position().direction_to(a.lerp(b,shield_t))
					consumed = hit_dir.dot(shield_direction) >= cos(deg_to_rad(source.shield_arc_deg*0.5))
		else:
			var nearest := INF
			var chosen: Dictionary = {}
			# Boss shield leaves a line of fire to live components, independent of viewing angle.
			var candidates: Array[Dictionary] = []
			for target in targets:
				if not is_instance_valid(target.owner) or target.owner.is_queued_for_deletion(): continue
				var t := _target_hit(a,b,target,round.r)
				if t >= 0: candidates.append({"t":t,"target":target})
			for candidate in candidates:
				var target: Dictionary = candidate.target
				if target.kind == "body" and not target.attackable:
					var component := false
					for other in candidates:
						if other.target.owner == target.owner and other.target.kind != "body" and other.target.attackable: component = true
					if component: continue
				if candidate.t < nearest:
					nearest = candidate.t
					chosen = target
			if not chosen.is_empty():
				round.node.global_position = view.world_pixel(a.lerp(b,nearest))
				_damage_target(chosen,round.node)
				shots_hit += 1
				consumed = true
		round.p = b
		round.node.global_position = view.world_pixel(b)
		if consumed or round.age > 16.0 or b.y < 0:
			round.node.queue_free()
			rounds.erase(id)

func _hit_player(origin: Vector3) -> void:
	if not active() or player.dash.invulnerable(): return
	contacts += 1
	if source._invincible <= 0: shield_direction = player.core_position().direction_to(origin)
	source.hit_by_enemy(source.global_position.direction_to(view.world_pixel(origin)))

func _damage_target(target: Dictionary, bullet: Node) -> void:
	var enemy = target.owner
	if target.kind == "turret": enemy._on_turret_area(bullet, target.entry)
	elif target.kind == "core": enemy._on_core_area(bullet)
	elif target.kind == "body" and not target.attackable:
		enemy._register_shield_hit(bullet.global_position)
	else: enemy._on_area_entered(bullet)

func _update_targets() -> void:
	targets.clear()
	for enemy in session.get_nodes_in_group("enemy"):
		if enemy.is_queued_for_deletion(): continue
		if enemy.is_in_group("boss"):
			if enemy._dead: continue
			_add_target(enemy, enemy.get_node("CollisionPolygon2D"), 2.0, "body", enemy._body_vulnerable and enemy._entered)
			for entry in enemy._turrets:
				if entry.dead: continue
				var shapes: Array[Node] = entry.sprite.find_children("*","CollisionPolygon2D",true,false)
				if not shapes.is_empty():
					_add_target(enemy,shapes[0],1.4,"turret",enemy._entered)
					targets.back().entry = entry
			if enemy._core_alive and is_instance_valid(enemy._core):
				var center: Vector3 = view.pixel_world(enemy._core.global_position)
				targets.append({"owner":enemy,"kind":"core","center":center,"radius":1.6,"attackable":enemy._entered})
		elif enemy.has_method("_on_area_entered"):
			for shape in enemy.get_children():
				if shape is CollisionPolygon2D or shape is CollisionShape2D:
					_add_target(enemy,shape,2.0,"enemy",true)

func _add_target(enemy: Node, shape: Node2D, height: float, kind: String, attackable: bool) -> void:
	var polygon := PackedVector2Array()
	if shape is CollisionPolygon2D:
		for point in shape.polygon: polygon.append(shape.to_global(point))
	elif shape is CollisionShape2D and shape.shape != null:
		var rect: Rect2 = shape.shape.get_rect()
		for point in [rect.position, Vector2(rect.end.x,rect.position.y),rect.end,Vector2(rect.position.x,rect.end.y)]: polygon.append(shape.to_global(point))
	if polygon.size() < 3: return
	var center := Vector2.ZERO
	for point in polygon: center += point
	center /= polygon.size()
	targets.append({"owner":enemy,"kind":kind,"polygon":polygon,"height":height,"center":view.pixel_world(center)+Vector3.UP*height*0.5,"attackable":attackable})

func _target_hit(a: Vector3,b: Vector3,target: Dictionary,radius: float) -> float:
	if target.has("radius"): return CombatSpace3D.swept_contact(a,b,target.center,target.center,target.radius+radius)
	var bottom := 21.0-radius
	var top: float = 21.0+target.height+radius
	var low := 0.0
	var high := 1.0
	if absf(b.y-a.y) < 0.000001:
		if a.y < bottom or a.y > top: return -1
	else:
		var v0 := (bottom-a.y)/(b.y-a.y)
		var v1 := (top-a.y)/(b.y-a.y)
		low = maxf(0,minf(v0,v1))
		high = minf(1,maxf(v0,v1))
		if low > high: return -1
	var start: Vector2 = view.world_pixel(a.lerp(b,low))
	var end: Vector2 = view.world_pixel(a.lerp(b,high))
	var poly: PackedVector2Array = target.polygon
	if Geometry2D.is_point_in_polygon(start,poly): return low
	var best := INF
	for i in poly.size():
		var point = Geometry2D.segment_intersects_segment(start,end,poly[i],poly[(i+1)%poly.size()])
		if point != null:
			var t: float = start.distance_to(point)/maxf(0.000001,start.distance_to(end))
			best = minf(best,lerpf(low,high,t))
	return best if best < INF else -1.0

func _update_beams() -> void:
	beams.clear()
	for enemy in session.get_nodes_in_group("enemy"):
		if enemy.is_queued_for_deletion(): continue
		if enemy.is_in_group("side_reaper"):
			var phase: String = enemy._phase
			var previous: String = enemy.get_meta("arc_phase", "idle")
			if phase == "aiming" or (phase == "locked" and previous != "locked"):
				enemy.set_meta("arc_lock",player.core_position())
			enemy.set_meta("arc_phase",phase)
			if enemy._aim_line.visible or enemy._laser.visible:
				var a: Vector3 = view.pixel_world(enemy._muzzle.global_position)+Vector3.UP*0.5
				var lock: Vector3 = enemy.get_meta("arc_lock",player.core_position())
				beams.append({"a":a,"b":a+a.direction_to(lock)*maxf(60,a.distance_to(lock)+5),"radius":enemy.hit_width/SCALE if enemy._laser.visible else 0.05,"active":enemy._laser.visible})
		elif enemy.is_in_group("boss") and (enemy._laser_warn.visible or enemy._laser_beam.visible):
			var a: Vector3 = view.pixel_world(enemy._core_muzzle.global_position)
			if enemy._laser_phase == "warn": enemy.set_meta("arc_laser_y",player.core_position().y)
			var direction := Vector2.from_angle(enemy._laser_angle)
			var slope: float = (float(enemy.get_meta("arc_laser_y",17.0))-a.y)/72.0
			var velocity := Vector3(-direction.x,slope,-direction.y).normalized()
			beams.append({"a":a,"b":a+velocity*160,"radius":enemy.laser_hit_width/SCALE if enemy._laser_beam.visible else 0.06,"active":enemy._laser_beam.visible})
	for beam in beams:
		if beam.active and CombatSpace3D.swept_contact(beam.a,beam.b,player.core_position(),player.core_position(),beam.radius+0.7)>=0: _hit_player(beam.a)

func saw_position(arm) -> Vector3:
	return saw_pixel(arm._saw.global_position)

func saw_pixel(old: Vector2) -> Vector3:
	var height: float = lerpf(player.min_altitude(),player.max_altitude(),clampf((view.viewport_size.y-old.y)/(view.viewport_size.y*0.5),0,1))
	var angle: float = (view.viewport_size.x*0.5-old.x)/SCALE/player.orbit_radius
	return player.orbit_center+Vector3(sin(angle)*player.orbit_radius,height-player.orbit_center.y,-cos(angle)*player.orbit_radius)

func _check_contacts() -> void:
	for target in targets:
		if _target_hit(player.core_before,player.core_position(),target,0.7)>=0: _hit_player(target.center)
	for enemy in session.get_nodes_in_group("enemy"):
		if enemy.get_script().resource_path.ends_with("mech_arm.gd") and enemy._saw.visible:
			var at := saw_position(enemy)
			var before: Vector3 = enemy.get_meta("arc_saw_before",at)
			if CombatSpace3D.swept_contact(before,at,player.core_before,player.core_position(),enemy.saw_hit_radius*enemy.arm_scale/SCALE+0.7)>=0: _hit_player(at)
			enemy.set_meta("arc_saw_before",at)

func present(_dt: float) -> void:
	if not is_instance_valid(player): return
	if not active(): trigger_latched = true
	view.player_node.visible = false
	view.core_marker.visible = false
	player.visible = not source._dying
	if source._finale:
		# Preserve the authored finale acceleration/audio and convert its actual displacement.
		if not finale_started:
			finale_started = true
			source._finale_target = view.world_pixel(Vector3(0,17,-2))
		var point: Vector3 = view.pixel_world(source.global_position)
		player.position.x = point.x
		player.position.z = point.z
		player.rotation.y = 0
	view.shield.global_position = player.core_position()
	view.shield.rotation.y = atan2(-shield_direction.x,-shield_direction.z)
	view.shield.scale = Vector3.ONE
	var index := 0
	for round in rounds.values():
		if index >= view.bullet_mesh.instance_count:
			view.bullet_mesh.instance_count = index+256
			view.bullet_tips.instance_count = index+256
		var axis: Vector3 = round.v.normalized()
		var right := axis.cross(Vector3.UP).normalized()
		if right.length_squared()<0.01: right=Vector3.RIGHT
		var basis := Basis(right*round.r,right.cross(axis)*round.r,axis*round.length)
		view.bullet_mesh.set_instance_transform(index,Transform3D(basis,round.p))
		view.bullet_mesh.set_instance_color(index,Color("ff6c87") if round.hostile else Color("78f5f4"))
		view.bullet_tips.set_instance_transform(index,Transform3D(basis.scaled(Vector3.ONE*0.35),round.p+axis*round.r))
		view.bullet_tips.set_instance_color(index,Color("ffefcf") if round.hostile else Color("c5ffff"))
		index+=1
	view.bullet_mesh.visible_instance_count=index
	view.bullet_tips.visible_instance_count=index
	for i in beams.size(): view.show_beam(i,beams[i].a,beams[i].b,beams[i].radius,beams[i].active)
	for i in range(beams.size(),view.beam_nodes.size()): view.beam_nodes[i].visible=false
	for enemy in session.get_nodes_in_group("enemy"):
		if enemy.get_script().resource_path.ends_with("mech_arm.gd"):
			var at := saw_position(enemy)
			view.saw_node.position=at
			view.saw_arm.position=at+Vector3(signf(at.x)*15,0,0)
			view.saw_warning.position=saw_pixel(Vector2(enemy._thrust_x+enemy._saw.position.x*enemy.scale.x,enemy._saw.global_position.y))
	reticle.visible=active()
	reticle.queue_redraw()
	hint.visible=active()
	hint.text="冲刺就绪" if player.dash.charges>0 else "冲刺充能 %d%%" % int(player.dash.charge_fraction()*100)

func _draw_reticle() -> void:
	if not is_instance_valid(chase): return
	var cursor := external_cursor if drive_externally else get_viewport().get_mouse_position()
	var color := Color("8ff3ed")
	reticle.draw_arc(cursor,9,0,TAU,24,color,1.5,true)
	for direction in [Vector2.LEFT,Vector2.RIGHT,Vector2.UP,Vector2.DOWN]: reticle.draw_line(cursor+direction*12,cursor+direction*18,color,1.5,true)
