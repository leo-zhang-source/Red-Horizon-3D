extends SceneTree
const Model = preload("res://战斗/传统弹幕/classic_model.gd")
const Scene = preload("res://场景/传统弹幕测试/classic_shmup_test.tscn")
var checks: Array[Dictionary] = []
var signals_received: Array[Dictionary] = []
var starts := 0
var returns := 0
func check(label: String, condition: bool) -> void:
	checks.append({"name": label, "pass": condition})
	print(("PASS " if condition else "FAIL ") + label)
func fresh():
	var m = Model.new()
	m.reset({"diagnostic": true})
	m.start()
	return m
func _initialize() -> void:
	call_deferred("run")
func key(code: int) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.keycode = code
	e.pressed = true
	root.push_input(e)
	e = e.duplicate()
	e.pressed = false
	root.push_input(e)
func run() -> void:
	var m = fresh()
	var before: Vector2 = m.player
	m.step(0.1, Vector2(1, 1))
	check("diagonal speed normalized", is_equal_approx(m.player.distance_to(before), 3.0))
	m.player = Vector2(100, 100)
	m.step(0.01, Vector2.ONE)
	check("player kept inside visible boundary", m.player.x <= 35.0 and m.player.y <= 18.0)
	check("automatic main plus two side shots", m.bullets.size() >= 3)
	m = fresh()
	before = m.player
	check("first dodge accepted", m.dodge())
	check("cooldown rejects second dodge", not m.dodge())
	m.step(0.1, Vector2.ZERO)
	check("roll adds no displacement", m.player == before)
	check("roll blocks damage", not m.damage(m.player))
	m.step(0.5, Vector2.ZERO)
	check("damage after roll window", m.damage(m.player + Vector2.UP))
	check("one contact cannot drain all shields", m.hp == 5 and not m.damage(m.player))
	check("directional shield set", m.shield_left > 0 and m.shield_direction == Vector2.UP)
	m.paused = true
	var time_before: float = m.elapsed
	var cooldown_before: float = m.dodge_cd
	m.step(10, Vector2.ONE)
	check("pause freezes time and cooldown", m.elapsed == time_before and m.dodge_cd == cooldown_before)
	check("swept hit across fast motion", Model.swept_box(Vector2(-5, 0), Vector2(5, 0), Vector2.ONE) >= 0)
	check("swept near miss preserved", Model.swept_box(Vector2(-5, 2), Vector2(5, 2), Vector2.ONE) < 0)
	m = fresh()
	m.spawn_bullet(m.player + Vector2(0, 10), Vector2(0, -100), true, 0.3)
	m.step(0.2, Vector2.ZERO)
	check("fast hostile bullet hits core", m.hp == 5)
	m = fresh()
	m.spawn_bullet(m.player + Vector2(3, 10), Vector2(0, -100), true, 0.3)
	m.step(0.2, Vector2.ZERO)
	check("wing-only pass does not hurt core", m.hp == 6)
	m = fresh()
	m.spawn_wave(2)
	m.step(0.01, Vector2.ZERO)
	check("wave two starts one reaper", m.enemies.size() == 1 and m.reapers_spawned == 1)
	m.enemies.clear()
	m.step(0.1, Vector2.ZERO)
	check("partial spawn cannot advance wave", m.transition <= 0 and m.wave == 2)
	for i in range(120): m.step(0.01, Vector2.ZERO)
	check("all three reapers spawned", m.reapers_spawned == 3)
	check("saw warning before damage", m.saw.phase == "warn" and m.hp == 6)
	m.enemies.clear()
	m.step(0.01, Vector2.ZERO)
	check("saw cleared at wave end", m.saw.is_empty() and m.transition > 0)
	m = fresh()
	m.spawn_wave(3)
	m.boss.p = Vector2(0, 10.6)
	m.boss.previous = m.boss.p
	m.hit_boss(Vector2(0, -10), Vector2(0, 15), 0.2)
	check("entry shield prevents body damage", m.boss.hp == 50)
	m.boss.phase = "turrets"
	m.hit_boss(Vector2(0, -10), Vector2(0, 15), 0.2)
	check("body shield while turrets alive", m.boss.hp == 50 and m.boss.core_hp == 200)
	for i in range(4):
		var at: Vector2 = m.turret_position(i)
		for shot in range(50): m.hit_boss(at - Vector2(0, 10), at + Vector2(0, 3), 0.2)
		check("turret %d reachable from below" % i, m.boss.turrets[i] == 0)
	check("four turrets expose core and correct scene score", m.boss.phase == "core" and m.score == 800)
	m.boss.previous = m.boss.p
	m.boss.laser_phase = "sweep"
	for i in range(200): m.hit_boss(m.boss.p - Vector2(0, 12), m.boss.p + Vector2(0, 4), 0.2)
	check("core opens body after 200 hits", m.boss.phase == "body" and m.score == 1800)
	check("destroyed core disables laser", m.boss.laser_phase == "idle")
	var hostile_before: int = m.hostile_spawned
	m._update_boss(5)
	check("destroyed core stops new ring and gun rounds", m.hostile_spawned == hostile_before)
	for i in range(50): m.hit_boss(Vector2(0, -10), Vector2(0, 15), 0.2)
	check("body uses effective 50 hp and ends encounter", m.state == "victory" and m.score == 11800)
	var outcome: Dictionary = m.result.duplicate(true)
	m.finish("defeat")
	check("finish is idempotent", m.result == outcome)
	check("final clears bullets and beams", m.bullets.is_empty() and m.beams.is_empty())
	m.reset()
	check("reset removes old boss enemies and results", m.boss.is_empty() and m.enemies.is_empty() and m.result.is_empty() and m.state == "ready")
	check("reset health score timers", m.hp == 6 and m.score == 0 and m.elapsed == 0)
	m = fresh()
	for i in range(120 * 120):
		m.step(1.0 / 120, Vector2.ZERO)
		m.events.clear()
		if m.state != "fight": break
	check("stationary player eventually defeated", m.state == "defeat")
	# Full flow uses real automatic shots. High HP is diagnostic, NOT a difficulty test.
	m = fresh()
	m.hp = 10000
	var visited := {}
	for i in range(120 * 600):
		var aim := Vector2(0, -12)
		if not m.enemies.is_empty():
			var target: Dictionary = m.enemies[0]
			aim.x = target.p.x
			if target.kind == "reaper": aim.x += target.dir.x * 32 * (target.p.y - m.player.y) / 60
		elif not m.boss.is_empty():
			aim.x = m.boss.p.x
			if m.boss.phase == "turrets":
				for j in range(4):
					if m.boss.turrets[j] > 0:
						aim.x = m.turret_position(j).x
						break
		var difference: Vector2 = aim - m.player
		m.step(1.0 / 120, difference / maxf(0.25, difference.length()))
		visited[str(m.wave)] = true
		m.events.clear()
		if m.state != "fight": break
	check("automatic-shot diagnostic run visits all waves", visited.has("1") and visited.has("2") and visited.has("3"))
	check("automatic-shot diagnostic run can finish", m.state == "victory")
	check("full flow score matches old overrides", m.score == 14300)
	check("normal simulation stays below pool capacity", m.dropped_bullets == 0)
	var simulation := {"state": m.state, "seconds": m.elapsed, "score": m.score, "damage_taken": m.damage_taken, "peak_bullets": m.peak_bullets, "diagnostic": true, "health_override": 10000}
	var scene = Scene.instantiate()
	scene.production_aircraft = false
	scene.sound_enabled = true
	scene.save_records = false
	scene.embedded = true
	scene.encounter_finished.connect(func(value): signals_received.append(value))
	scene.encounter_started.connect(func(_value): starts += 1)
	scene.return_requested.connect(func(_value): returns += 1)
	root.add_child(scene)
	current_scene = scene
	scene.set_physics_process(false)
	scene.set_process(false)
	await process_frame
	check("F6 scene instantiates with interface and sound", scene.hud != null and scene.view != null and scene.audio != null)
	key(KEY_SPACE)
	check("real start key enters fight without roll", scene.model.state == "fight" and scene.model.dodge_cd == 0 and starts == 1)
	key(KEY_SPACE)
	check("real combat space triggers roll", scene.model.dodge_cd > 0)
	key(KEY_ESCAPE)
	check("real escape pauses locally", scene.model.paused and not paused)
	key(KEY_SPACE)
	check("resume consumes space without another roll", not scene.model.paused and scene.model.dodge_cd == 2)
	key(KEY_ESCAPE)
	key(KEY_R)
	check("R works while paused", scene.model.state == "ready" and not scene.model.paused)
	check("restart emits one aborted result", signals_received.size() == 1 and signals_received[0].outcome == "aborted")
	var options := {"mission_id": "fixture", "seed": 41, "diagnostic": true}
	scene.begin_encounter(options)
	options.mission_id = "changed"
	check("host context copied", scene.model.context.mission_id == "fixture")
	scene.model.score = 14000
	scene.model.finish("victory")
	scene._drain_events()
	scene._drain_events()
	check("finished signal emitted exactly once", signals_received.size() == 2)
	check("diagnostic victory excluded from best score", scene.best == 0)
	var retrieved: Dictionary = scene.get_encounter_result()
	retrieved.score = -99
	check("host cannot mutate stored result", scene.get_encounter_result().score != -99)
	scene.request_return()
	scene.request_return()
	check("host return is idempotent and does not change scene", returns == 1 and current_scene == scene)
	scene.restart_encounter()
	scene._process(0.016)
	scene._process(0.016)
	check("ready frames excluded from performance", scene.frame_ms.is_empty())
	key(KEY_SPACE)
	scene.frame_ms.append(16.0)
	scene.set_encounter_paused(true)
	scene._process(1.0)
	check("paused frames excluded", scene.frame_ms.size() == 1)
	scene.restart_encounter()
	check("new round resets performance", scene.frame_ms.is_empty())
	check("headless records marked as non-graphics", not scene.performance_summary(false).real_time_graphics)
	var center: Vector2 = scene.view.camera.unproject_position(Vector3.ZERO)
	var right: Vector2 = scene.view.camera.unproject_position(Vector3(5, 0, 0))
	var up: Vector2 = scene.view.camera.unproject_position(Vector3(0, 0, -5))
	check("camera maps movement right and up correctly", right.x > center.x and up.y < center.y)
	await create_timer(0.5).timeout
	var buses_before := AudioServer.bus_count
	scene.queue_free()
	await process_frame
	check("scene exit releases classic inputs", not InputMap.has_action("classic_left"))
	check("scene exit releases owned audio buses", AudioServer.bus_count == buses_before - 2)
	# Let the audio mixing thread retire stopped playback before engine shutdown.
	await create_timer(0.1).timeout
	var output := {"checks": checks, "simulation": simulation, "all_pass": checks.all(func(c): return c.pass), "graphics_validated": false}
	var file := FileAccess.open("res://../../data/runtime_checks.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(output, "\t"))
	file.close()
	quit(0 if output.all_pass else 1)
