extends SceneTree
## Smoke test: the combat scene loads headless on its own (no hangar controller), a fight starts,
## walls launch, the cannon hits the gunship. Not a feel or performance check.
const SCENE := "res://场景/正面弹幕测试/frontal_combat_test.tscn"
var failures := []
var out := {}

func check(ok: bool, label: String) -> void:
	if not ok:
		failures.append(label)
		print("CHECK FAILED: ", label)

func _initialize() -> void:
	# r2 hung until the 300 s wrapper timeout after a scene parse failure; fail fast instead.
	create_timer(120.0).timeout.connect(func():
		print("CHECK FAILED: WATCHDOG 120 s")
		quit(3))
	var t0 := Time.get_ticks_msec()
	var scene: Node3D = (load(SCENE) as PackedScene).instantiate()
	root.add_child(scene)
	await process_frame
	await process_frame
	out.load_ms = Time.get_ticks_msec() - t0
	scene.drive_externally = true
	check(scene.state == 0, "starts in READY")
	check(scene.player.aircraft != null and scene.player.aircraft.name == "Aircraft_Root_Gameplay", "ARES-07 subtree attached")
	check(root.find_child("HangarIntro3D", true, false) == null, "no hangar controller loaded")
	check(InputMap.has_action("combat_fire") and InputMap.has_action("move_forward"), "combat actions registered, cruise actions intact")
	var meshes: int = scene.player.aircraft.find_children("*", "MeshInstance3D", true, false).size()
	out.aircraft_meshes = meshes
	check(meshes == 343, "all 343 aircraft meshes kept")
	# 60 frames in READY: no enemy fire.
	for i in 60: scene.simulate(1.0 / 60.0, {"move": Vector3.ZERO, "fire": true, "cursor": Vector2(640, 300)})
	check(scene.rounds.count == 0 and scene.gun.shots_fired == 0, "no firing in READY")
	scene.start_fight()
	var walls_seen := 0
	for i in 60 * 12:
		var target: Vector2 = scene.camera.unproject_position(scene.enemy.aim_point())
		scene.simulate(1.0 / 60.0, {"move": Vector3.ZERO, "fire": i > 5, "cursor": target})
		walls_seen = scene.wall_index
		if scene.state != 1: break
	var snap: Dictionary = scene.snapshot()
	out.snapshot = var_to_str(snap)
	out.walls = walls_seen
	out.shots = scene.gun.shots_fired
	out.shots_hit = scene.gun.shots_hit
	out.enemy_hp = scene.enemy.hp
	out.player_hp = scene.player.hp
	out.rounds_spawned = scene.rounds.spawned_total
	out.rounds_per_wall = scene.pattern.build(0).size()
	check(walls_seen >= 2, "walls launched")
	check(scene.gun.shots_hit > 0, "cannon hits the gunship")
	out.failures = failures
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	file.store_string(JSON.stringify(out, " "))
	file.close()
	print("SMOKE_RESULT failures=%d walls=%d hit=%d/%d enemy_hp=%d player_hp=%d load_ms=%d" % [failures.size(), walls_seen, out.shots_hit, out.shots, out.enemy_hp, out.player_hp, out.load_ms])
	scene.queue_free()
	await process_frame
	quit(1 if failures.size() > 0 else 0)
