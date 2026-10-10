extends SceneTree
## Scene-level checks on the real test scene, driven headless through simulate():
## A7 match state (10 fast restarts, single result, same-tick rule, pause, no fire on resume) and
## A3 independent aim (fire right-front while moving left, track a sweeping target, assist
## hysteresis, out-of-arc, blocked muzzle). Logic only: no feel, framing or frame-rate claims.
const SCENE := "res://场景/正面弹幕测试/frontal_combat_test.tscn"
const DT := 1.0 / 60.0
const IGNORE := ["fx"]
var failures := []
var results := {}
var scene: Node3D

func check(ok: bool, label: String, detail: Variant = "") -> void:
	results[label] = {"ok": ok, "detail": str(detail)}
	if not ok:
		failures.append(label)
		print("CHECK FAILED: ", label, " ", detail)

func _initialize() -> void:
	create_timer(240.0).timeout.connect(func():
		print("CHECK FAILED: WATCHDOG 240 s")
		quit(3))
	scene = (load(SCENE) as PackedScene).instantiate()
	root.add_child(scene)
	await process_frame
	await process_frame
	scene.drive_externally = true
	await _restarts()
	_results()
	_pause()
	_aim()
	var out := {"failures": failures, "checks": results.size(), "results": results}
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	file.store_string(JSON.stringify(out, " "))
	file.close()
	print("MATCH_RESULT checks=%d failures=%d" % [results.size(), failures.size()])
	scene.queue_free()
	await process_frame
	quit(1 if failures.size() > 0 else 0)

func _input_for(i: int, cursor: Vector2) -> Dictionary:
	var moves := [Vector3(1, 0, 0), Vector3(-1, 1, 0).normalized(), Vector3(0, -1, 1).normalized(), Vector3(0, 0, -1), Vector3(1, 1, 1).normalized()]
	return {"move": moves[(i / 40) % moves.size()], "fire": i % 90 < 70, "dash": i % 75 == 10, "cursor": cursor}

func _diff(a: Dictionary, b: Dictionary) -> Array:
	var out := []
	for key in a:
		if key in IGNORE: continue
		var same: bool = a[key] == b[key]
		if a[key] is float or a[key] is Vector3: same = str(a[key]) == str(b[key])
		if not same: out.append("%s: %s != %s" % [key, str(a[key]), str(b[key])])
	return out

func _restarts() -> void:
	scene.reset_match()
	await process_frame
	var clean: Dictionary = scene.snapshot()
	var dirty := []
	var fx_left := 0
	for run in 10:
		scene.start_fight()
		var frames := 40 + run * 45
		for i in frames:
			var cursor: Vector2 = scene.camera.unproject_position(scene.enemy.aim_point())
			scene.simulate(DT, _input_for(i + run * 7, cursor))
			if run % 3 == 1 and i == frames / 2: scene._toggle_pause() # Restart while paused too.
		scene.reset_match()
		await process_frame
		fx_left = maxi(fx_left, scene.fx.get_child_count())
		var d := _diff(clean, scene.snapshot())
		if not d.is_empty(): dirty.append({"run": run, "diff": d})
	check(dirty.is_empty(), "A7 10 fast restarts leave no rounds, HP, cooldown, pause or input residue", dirty)
	check(fx_left == 0, "A7 restart clears hit/explosion flashes", fx_left)
	check(scene.restarts >= 11 and scene.state == 0, "A7 each restart returns to READY")

func _results() -> void:
	scene.reset_match()
	scene.start_fight()
	scene.enemy.apply_damage(scene.enemy.hp, scene.enemy.position)
	for i in 30: scene.simulate(DT, {"move": Vector3.ZERO, "fire": true, "cursor": Vector2(640, 300)})
	check(scene.state == 2 and scene.result_count == 1, "A7 a win is declared exactly once", "state %d results %d" % [scene.state, scene.result_count])
	check(scene.rounds.count == 0 and scene.gun.count == 0, "A7 no rounds survive the result")
	var hp_before: int = scene.player.hp
	scene.rounds.spawn(scene.player.core_position(), Vector3.ZERO, 0.8)
	for i in 30: scene.simulate(DT, {"move": Vector3.ZERO, "fire": false, "cursor": Vector2(640, 300)})
	check(scene.player.hp == hp_before, "A7 no damage after the result")
	scene.reset_match()
	scene.start_fight()
	scene.player.hp = 0
	scene.enemy.apply_damage(scene.enemy.hp, scene.enemy.position)
	scene._resolve()
	scene._resolve()
	check(scene.state == 3 and scene.result_count == 1, "A7 both destroyed in the same tick counts as a loss (player must survive to win)", "state %d" % scene.state)

func _pause() -> void:
	scene.reset_match()
	scene.start_fight()
	for i in 200: scene.simulate(DT, {"move": Vector3.ZERO, "fire": false, "cursor": Vector2(640, 300)})
	var before: Dictionary = scene.snapshot()
	scene._toggle_pause()
	for i in 120: scene.simulate(DT, {"move": Vector3(1, 0, 0), "fire": true, "dash": true, "cursor": Vector2(640, 300)})
	var during: Dictionary = scene.snapshot()
	check(during.fight_time == before.fight_time and during.enemy_rounds == before.enemy_rounds and during.player_pos == before.player_pos, "A7 paused: timer, rounds and aircraft do not advance")
	scene._toggle_pause()
	var shots: int = scene.gun.shots_fired
	for i in 30: scene.simulate(DT, {"move": Vector3.ZERO, "fire": true, "cursor": Vector2(640, 300)})
	check(scene.gun.shots_fired == shots, "A7 resuming with the button held does not fire")
	scene.simulate(DT, {"move": Vector3.ZERO, "fire": false, "cursor": Vector2(640, 300)})
	for i in 30: scene.simulate(DT, {"move": Vector3.ZERO, "fire": true, "cursor": Vector2(640, 300)})
	check(scene.gun.shots_fired > shots, "A7 firing works again after release and press")

func _fire_window(frames: int, move: Vector3, cursor_fn: Callable) -> Dictionary:
	# The trigger is latched after start/resume until released (by design); r1 never released it.
	scene.simulate(DT, {"move": move, "fire": false, "cursor": cursor_fn.call()})
	var hits_before: int = scene.gun.shots_hit
	var shots_before: int = scene.gun.shots_fired
	var worst_arc := 0.0
	var states := {}
	for i in frames:
		var cursor: Vector2 = cursor_fn.call()
		scene.simulate(DT, {"move": move, "fire": true, "cursor": cursor})
		states[scene.gun.state] = states.get(scene.gun.state, 0) + 1
		for r in scene.gun.count: worst_arc = maxf(worst_arc, rad_to_deg(Vector3.BACK.angle_to(scene.gun.vel[r].normalized())))
	return {"hits": scene.gun.shots_hit - hits_before, "shots": scene.gun.shots_fired - shots_before, "arc": worst_arc, "states": states}

func _aim() -> void:
	var enemy_cursor := func() -> Vector2: return scene.camera.unproject_position(scene.enemy.aim_point())
	# A3: gunship held at screen-right (-X) while the aircraft slides screen-left (+X).
	scene.enemy.home = Vector3(-10, 13, 70)
	scene.enemy.motion_mode = 1
	scene.reset_match()
	scene.start_fight()
	scene.wall_timer = 999.0
	var x0: float = scene.player.position.x
	var r := _fire_window(120, Vector3(1, 0, 0), enemy_cursor)
	check(scene.player.position.x > x0 + 5.0 and r.hits > r.shots * 0.6, "A3 moving left while hitting a right-front target", r)
	check(r.arc <= scene.gun.fire_arc_degrees + 0.01, "A3 no round leaves outside the fire arc", "%.2f deg" % r.arc)
	# A3: sweeping target tracked while climbing and descending.
	scene.enemy.home = Vector3(0, 13, 70)
	scene.enemy.motion_mode = 2
	scene.reset_match()
	scene.start_fight()
	scene.wall_timer = 999.0
	r = _fire_window(150, Vector3(0, 1, 0), enemy_cursor)
	var r2 := _fire_window(150, Vector3(0, -1, 0), enemy_cursor)
	check(r.hits + r2.hits > (r.shots + r2.shots) * 0.5, "A3 tracking a sweeping target while climbing/descending", [r, r2])
	# Assist: selects near the target, holds inside the release radius, lets go beyond it.
	scene.enemy.motion_mode = 1
	scene.reset_match()
	scene.start_fight()
	scene.wall_timer = 999.0
	var scale: float = scene.get_viewport().get_visible_rect().size.y / 720.0
	var centre: Vector2 = enemy_cursor.call()
	var picks := []
	for offset in [0.0, 50.0, 80.0, 50.0, 120.0, 70.0]:
		scene.simulate(DT, {"move": Vector3.ZERO, "fire": false, "cursor": centre + Vector2(offset * scale, 0)})
		picks.append(scene.gun.selected != null)
	check(picks == [true, true, true, true, false, false], "A3 assist selects near, keeps inside release radius, releases beyond it", picks)
	# Out of arc: aim far to the side of the screen.
	var size: Vector2 = scene.get_viewport().get_visible_rect().size
	r = _fire_window(40, Vector3.ZERO, func() -> Vector2: return Vector2(size.x * 0.02, size.y * 0.9))
	check(r.states.has(2) and r.arc <= scene.gun.fire_arc_degrees + 0.01, "A3 out-of-arc aim is reported and rounds stay inside the arc", r)
	# Blocked muzzle: aircraft far left and low, gunship left behind the left pillar.
	scene.enemy.home = Vector3(10, 13, 70)
	scene.enemy.motion_mode = 1
	scene.reset_match()
	var limits: AABB = scene.space.origin_limits(scene.player.hull)
	scene.player.reset(Vector3(limits.end.x, 8.0, 0.0))
	scene.camera.snap()
	scene.enemy.altitude_response = 0.0 # Keep the muzzle-to-target line fixed behind the pillar.
	scene.start_fight()
	scene.wall_timer = 999.0
	r = _fire_window(90, Vector3.ZERO, enemy_cursor)
	check(r.states.has(3) and r.hits == 0 and scene.gun.shots_blocked > 0, "A4 muzzle behind a pillar: reported blocked, no hit through the pillar", [r, scene.gun.shots_blocked])
