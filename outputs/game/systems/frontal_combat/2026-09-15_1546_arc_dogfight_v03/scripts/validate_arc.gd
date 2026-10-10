extends SceneTree
const SCENE := preload("res://场景/正面弹幕测试/frontal_combat_test.tscn")
var scene: Node3D
var checks := {}
var failures: Array[String] = []
var details := {}
func check(ok: bool, name: String) -> void:
	checks[name] = ok
	if not ok:
		failures.append(name)
		print("CHECK FAILED: ", name)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	scene = SCENE.instantiate()
	scene.drive_externally = true
	root.size = Vector2i(1280, 720)
	root.add_child(scene)
	scene.set_process(false)
	await process_frame
	movement()
	dash_test()
	camera_and_gun()
	weapons()
	matches()
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	file.store_string(JSON.stringify({"checks": checks, "failures": failures, "details": details,
		"human_feel_verified": false, "real_fps_verified": false}, "  "))
	file.close()
	scene.queue_free()
	await process_frame
	print("ARC_RESULT checks=%d failures=%d" % [checks.size(), failures.size()])
	quit(0 if failures.is_empty() else 1)
func movement() -> void:
	var p: CombatPlayer3D = scene.player
	check(not InputMap.has_action("combat_forward") and not InputMap.has_action("combat_back"), "depth actions removed")
	p.reset(scene.spawn)
	var start := p.position
	for i in 120: p.step(1.0/60, Vector3.BACK, true)
	check(p.position.distance_to(start) < 0.0001 and p.dash.uses == 0, "depth intent cannot move or spend dash")
	var largest_radius_error := 0.0
	for i in 2000:
		p.step(1.0/60, Vector3(1, 0.3, 0), i % 180 == 0)
		var radial := Vector2(p.position.x - p.orbit_center.x, p.position.z - p.orbit_center.z).length()
		largest_radius_error = maxf(largest_radius_error, absf(radial - p.orbit_radius))
	check(largest_radius_error < 0.0001 and is_equal_approx(p.orbit_angle, p.angle_limit), "arc radius invariant and left endpoint clamps")
	check(p.position.y <= p.max_altitude() + 0.001, "expanded ceiling clamps")
	for i in 2000: p.step(1.0/60, Vector3(-1, -0.6, 0), i % 180 == 0)
	check(is_equal_approx(p.orbit_angle, -p.angle_limit) and is_equal_approx(p.position.y, p.min_altitude()), "right endpoint and floor clamp")
	check(p.max_altitude() - p.min_altitude() > 25.0, "vertical travel enlarged beyond old 17m")
	check(p.angle_limit * 2 * p.orbit_radius > 200.0, "front arc provides over 200m lateral travel")
	var safe := true
	for angle in [-p.angle_limit, 0.0, p.angle_limit]:
		p.orbit_angle = angle
		p._apply_orbit()
		for y in [p.min_altitude(), p.max_altitude()]:
			p.position.y = y
			for bank in [-p.bank_degrees, p.bank_degrees]:
				p.pivot.rotation_degrees = Vector3(p.pitch_degrees, 0, bank)
				for i in 8:
					var world := p.pivot.global_transform * (p.hull.get_endpoint(i) - Ares07Visual.CENTER)
					safe = safe and world.y >= scene.arena.position.y - 0.001 and world.y <= scene.arena.end.y + 0.001 and world.z <= p.orbit_center.z + 0.001
	check(safe, "banked visual hull remains inside semicircle and altitude boundaries")
	p.reset(scene.spawn)
	check(p.orbit_angle == 0.0 and p.world_velocity == Vector3.ZERO and p.rotation == Vector3.ZERO, "restart clears orbit movement")
	details["playable_altitude"] = [p.min_altitude(), p.max_altitude()]
	details["half_angle_degrees"] = rad_to_deg(p.angle_limit)
func dash_test() -> void:
	var d := CombatDash.new()
	check(not d.try_start(Vector3.ZERO), "stationary dash does not consume charge")
	d.try_start(Vector3.RIGHT)
	var total := Vector3.ZERO
	var speeds := []
	for i in 32:
		var motion := d.advance(0.01)
		total += motion
		speeds.append(motion.length() / 0.01)
	check(absf(total.length() - d.distance) < 0.0001, "smooth boost integrates to stated distance")
	check(speeds[0] < 1.0 and speeds[-1] < 1.0 and speeds[15] < 35.0, "dash extra speed ramps from and back to zero")
	check(not d.active() and not d.invulnerable(), "dash end clears invulnerability")
	for i in 161: d.advance(0.01)
	check(d.charges == 1, "dash recharges")
	d.reset()
	d.try_start(Vector3(1, 1, 0))
	check(absf(d.advance(d.duration).length() - d.distance) < 0.0001, "large-step diagonal dash preserves distance")
	var p: CombatPlayer3D = scene.player
	p.reset(scene.spawn)
	p.orbit_angle = p.angle_limit
	p._apply_orbit()
	for i in 60: p.step(1.0/60, Vector3.RIGHT, i == 0)
	check(is_equal_approx(p.orbit_angle, p.angle_limit) and not p.dash.invulnerable(), "blocked dash neither crosses edge nor extends immunity")
func camera_and_gun() -> void:
	var p: CombatPlayer3D = scene.player
	var camera: CombatCamera3D = scene.camera
	var enemy: CombatEnemy3D = scene.enemy
	var gun: CombatGun3D = scene.gun
	var framing_ok := true
	var shots_ok := true
	var local_left_ok := true
	var frames := []
	for angle in [-p.angle_limit, -0.8, 0.0, 0.8, p.angle_limit]:
		for y in [p.min_altitude(), 17.0, p.max_altitude()]:
			p.reset(scene.spawn)
			p.orbit_angle = angle
			p.position.y = y
			p._apply_orbit()
			enemy.reset()
			enemy.position.y = y + p.core_offset.y + enemy.altitude_offset
			enemy.face_player(p.core_position(), 10.0)
			camera.snap()
			var e := camera.unproject_position(enemy.aim_point())
			var core := camera.unproject_position(p.core_position())
			var usable := Rect2(35, 80, 1210, 590)
			framing_ok = framing_ok and usable.has_point(e) and usable.has_point(core) and not camera.is_position_behind(enemy.position)
			var left := camera.unproject_position(p.core_position() + p.global_basis.x)
			local_left_ok = local_left_ok and left.x < core.x
			gun.reset()
			gun.update_aim(e)
			var locked := gun.state == CombatGun3D.AimState.LOCKED
			gun._fire()
			for i in 45: gun.step(1.0/60, false)
			shots_ok = shots_ok and locked and gun.shots_hit == 1
			frames.append({"angle": angle, "y": y, "enemy_pixel": e, "core_pixel": core, "hits": gun.shots_hit})
	check(framing_ok, "camera frames enemy and core across arc and heights")
	check(local_left_ok, "left input stays screen-left at all arc angles")
	check(shots_ok, "mouse lock and real muzzle bullets hit at all arc angles")
	details["projection_checks"] = frames
func weapons() -> void:
	scene.reset_match()
	var field: BulletField3D = scene.rounds
	var pattern: EnemyFirePattern = scene.pattern
	var enemy: CombatEnemy3D = scene.enemy
	var p: CombatPlayer3D = scene.player
	pattern.mode = 0
	pattern._emit(enemy, p, field)
	var muzzle_ok := field.count == 2
	for i in field.count: muzzle_ok = muzzle_ok and field.pos[i].distance_to(enemy.muzzle_positions()[i]) < 0.0001 and field.hold[i] == 0
	check(muzzle_ok, "aimed rounds originate at visible muzzles without hovering telegraph")
	var velocity := field.vel[0]
	var original := field.pos[0]
	p.step(0.1, Vector3.RIGHT, false)
	field.step(0.1, p.core_position(), p.core_position(), p.core_radius, func(): return false)
	check(field.vel[0] == velocity and field.pos[0].distance_to(original + velocity * 0.1) < 0.0001, "fired bullets keep straight velocity after player moves")
	field.clear()
	pattern.mode = 1
	pattern._emit(enemy, p, field)
	check(field.count == 10 and field.vel[0].angle_to(field.vel[4]) > 0.25, "two five-round fans replace screen-wide walls")
	var all_collide := true
	var all_retire := true
	for angle in [-p.angle_limit, 0.0, p.angle_limit]:
		p.reset(scene.spawn)
		p.orbit_angle = angle
		p._apply_orbit()
		field.clear()
		var core := p.core_position()
		var v := -p.forward_direction() * 100.0
		field.spawn(core - v * 0.02, v, 0.42)
		var hits := field.step(0.04, core, core, p.core_radius, p.take_hit)
		all_collide = all_collide and hits == 1 and p.hp == p.max_hp - 1
		field.clear()
		var outward := -p.forward_direction()
		var far_point := Vector3(p.orbit_center.x, core.y, p.orbit_center.z) + outward * (p.orbit_radius + 4.0)
		field.spawn(far_point, outward * 30.0, 0.42)
		field.step(0.01, core, core, p.core_radius, func(): return false)
		all_retire = all_retire and field.spent[0] > 0.0
		field.step(0.4, core, core, p.core_radius, func(): return false)
		all_retire = all_retire and field.count == 0
	check(all_collide, "continuous collisions work for front and both side attack directions")
	check(all_retire, "rounds fade beyond whole arc at all azimuths")
	field.clear()
	var other := Vector3(p.orbit_center.x, 20, p.orbit_center.z - 30)
	field.spawn(other, Vector3(0, 0, -30), 0.42)
	field.step(0.1, p.core_position(), p.core_position(), p.core_radius, func(): return false)
	check(field.count == 1 and field.spent[0] == 0.0, "other-angle live rounds are not retired by player world Z")
func matches() -> void:
	var results := []
	for moving in [false, true]:
		scene.reset_match()
		scene.start_fight()
		for i in 5400:
			var t := float(i) / 60.0
			var intent := Vector3.ZERO
			if moving:
				intent = Vector3(cos(t * 0.65), sin(t * 0.85) * 0.7, 0).limit_length()
			var cursor: Vector2 = scene.camera.unproject_position(scene.enemy.aim_point())
			scene.simulate(1.0/60, {"move": intent, "fire": moving and i > 0, "cursor": cursor})
			if scene.state != scene.State.FIGHT: break
		results.append(scene._match_summary())
		if not moving: check(scene.state == scene.State.LOST and scene.fight_time < 45.0, "idle player loses to actual enemy gunfire")
		else: check(scene.state == scene.State.WON and scene.player.hits_taken < scene.player.max_hp, "scripted moving aim can win without invincibility")
		check(scene.result_count == 1 and scene.rounds.count == 0, "single result and cleared rounds moving=%s" % moving)
		scene.simulate(0.1, {})
		check(scene.result_count == 1, "result not repeated moving=%s" % moving)
	details["scripted_matches_not_human_acceptance"] = results
