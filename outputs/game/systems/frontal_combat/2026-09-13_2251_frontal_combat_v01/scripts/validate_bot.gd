extends SceneTree
## Full matches on the real scene with a scripted player (headless, fixed 1/60 s steps):
## three bot matches must be won without dashing (A5: ordinary movement solves the basic pattern,
## M4: the loop runs from start to result), and an idle player must lose (no fixed safe spot).
const SCENE := "res://场景/正面弹幕测试/frontal_combat_test.tscn"
const DT := 1.0 / 60.0
var BOT: Script # Lives next to this script, outside the project copy.
var failures := []
var results := {}

func check(ok: bool, label: String, detail: Variant = "") -> void:
	results[label] = {"ok": ok, "detail": str(detail)}
	if not ok:
		failures.append(label)
		print("CHECK FAILED: ", label, " ", detail)

func _initialize() -> void:
	create_timer(280.0).timeout.connect(func():
		print("CHECK FAILED: WATCHDOG 280 s")
		quit(3))
	BOT = load((get_script() as Script).resource_path.get_base_dir().path_join("combat_bot.gd"))
	var scene: Node3D = (load(SCENE) as PackedScene).instantiate()
	root.add_child(scene)
	await process_frame
	await process_frame
	scene.drive_externally = true
	var matches := []
	for run in 4:
		var bot = BOT.new()
		bot.idle = run == 3
		scene.reset_match()
		scene.start_fight()
		var frames := 0
		while scene.state == 1 and frames < 60 * 180:
			scene.simulate(DT, bot.input(scene, DT))
			frames += 1
		matches.append({"idle": bot.idle, "state": scene.STATE_NAMES[scene.state], "time": snappedf(scene.fight_time, 0.01),
			"hits_taken": scene.player.hits_taken, "dashes": scene.player.dash.uses, "walls": scene.wall_index,
			"shots": scene.gun.shots_fired, "shots_hit": scene.gun.shots_hit, "enemy_hp": scene.enemy.hp, "result_count": scene.result_count})
		print("MATCH ", matches[-1])
	for m in matches.slice(0, 3):
		check(m.state == "胜利" and m.dashes == 0, "A5/M4 bot wins without dashing", m)
	check(matches[3].state == "失败", "A5 an idle player loses: no fixed safe spot", matches[3])
	var times := matches.slice(0, 3).map(func(m): return m.time)
	results["bot match times (s)"] = {"ok": true, "detail": str(times)}
	var out := {"failures": failures, "matches": matches, "results": results}
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	file.store_string(JSON.stringify(out, " "))
	file.close()
	print("BOT_RESULT failures=%d" % failures.size())
	scene.queue_free()
	await process_frame
	quit(1 if failures.size() > 0 else 0)
