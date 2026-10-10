extends SceneTree
const Scene = preload("res://场景/传统弹幕测试/classic_shmup_test.tscn")
var checks: Array[Dictionary] = []
func check(label: String, value: bool) -> void:
	checks.append({"name": label, "pass": value})
	print(("PASS " if value else "FAIL ") + label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var s = Scene.instantiate()
	s.sound_enabled = false
	s.save_records = false
	s.embedded = true
	s.begin_encounter({"mission_id": "integration-fixture", "seed": 7, "diagnostic": true})
	root.add_child(s)
	current_scene = s
	s.set_process(false)
	s.set_physics_process(false)
	await process_frame
	check("pre-tree begin supported", s.model.state == "fight" and s.model.context.mission_id == "integration-fixture")
	check("production ARES subtree instanced", s.view.player_node.find_child("Aircraft_Root_Gameplay", true, false) != null)
	var model = s.model
	model.spawn_wave(3)
	model.boss.p = Vector2(0, 10.6)
	model.boss.previous = model.boss.p
	model.boss.phase = "core"
	model.boss.laser_phase = "warn"
	model.boss.laser_t = 0
	model._update_boss(0.1)
	check("boss warning cannot deal laser damage", model.beams.size() == 1 and not model.beams[0].active)
	model.beams.clear()
	model.boss.laser_phase = "sweep"
	model.boss.laser_t = 2.0
	model._update_boss(0.1)
	check("boss sweep enables same-path damage", model.beams.size() == 1 and model.beams[0].active)
	s._refresh(0.016)
	var beam: Dictionary = model.beams[0]
	var visual = s.view.beam_nodes[0]
	check("beam width matches collision width", is_equal_approx(visual.scale.x, beam.width * 2))
	check("beam center matches collision line", visual.position.is_equal_approx(s.view.world((beam.a + beam.b) * 0.5, 4)))
	check("boss banks with laser", is_equal_approx(s.view.boss_node.rotation.y, model.boss.angle))
	model.roll_left = 0.3
	s._refresh(0.016)
	check("hit marker independent of roll", s.view.core_marker.position.is_equal_approx(s.view.world(model.player, 4.5)))
	for size in [Vector2i(1280, 720), Vector2i(1920, 1080), Vector2i(1440, 900), Vector2i(800, 600)]:
		root.size = size
		s.view.resize_camera()
		var left: Vector2 = s.view.camera.unproject_position(Vector3(-38.4, 0, 0))
		var right: Vector2 = s.view.camera.unproject_position(Vector3(38.4, 0, 0))
		var top: Vector2 = s.view.camera.unproject_position(Vector3(0, 0, -21.6))
		var bottom: Vector2 = s.view.camera.unproject_position(Vector3(0, 0, 21.6))
		check("field fits viewport %s" % size, left.x >= 0 and right.x <= size.x and top.y >= 0 and bottom.y <= size.y)
	model.reset({"diagnostic": true})
	model.start()
	model.spawn_wave(2)
	model._update_enemies(0.01)
	var e: Dictionary = model.enemies[0]
	e.p = Vector2(0, 12)
	e.attack = "aim"
	e.attack_t = 0
	model.beams.clear()
	model._update_reaper_attack(e, 0.01)
	check("reaper aim is non-damaging", model.beams.size() == 1 and not model.beams[0].active)
	e.attack = "fire"
	e.attack_t = 0
	model.beams.clear()
	model._update_reaper_attack(e, 0.01)
	check("reaper fire is damaging", model.beams.size() == 1 and model.beams[0].active)
	s.queue_free()
	await process_frame
	# Existing scenes load in the same engine after the new mode has been removed.
	var previous = load("res://场景/正面弹幕测试/frontal_combat_test.tscn").instantiate()
	root.add_child(previous)
	current_scene = previous
	await process_frame
	check("existing F6 instantiates after classic exit", is_instance_valid(previous))
	check("existing combat input remains independent", InputMap.has_action("combat_left") and not InputMap.has_action("classic_left"))
	previous.queue_free()
	await process_frame
	var hangar = load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate()
	root.add_child(hangar)
	current_scene = hangar
	await process_frame
	check("F5 hangar instantiates after both tests", is_instance_valid(hangar))
	hangar.queue_free()
	await process_frame
	var output := {"checks": checks, "all_pass": checks.all(func(c): return c.pass), "visual_review": false, "real_fps_tested": false}
	var f := FileAccess.open("res://../../data/integration_checks.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(output, "\t"))
	f.close()
	quit(0 if output.all_pass else 1)
