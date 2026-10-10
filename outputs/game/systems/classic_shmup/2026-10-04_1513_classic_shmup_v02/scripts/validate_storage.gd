extends SceneTree
const Scene = preload("res://场景/传统弹幕测试/classic_shmup_test.tscn")
var checks: Array[Dictionary] = []
func check(label: String, value: bool) -> void:
	checks.append({"name": label, "pass": value})
	print(("PASS " if value else "FAIL ") + label)
func _initialize() -> void: call_deferred("run")
func instance_scene():
	var s = Scene.instantiate()
	s.production_aircraft = false
	s.sound_enabled = false
	s.embedded = true
	root.add_child(s)
	s.set_process(false)
	s.set_physics_process(false)
	return s
func run() -> void:
	var s = instance_scene()
	await process_frame
	s.settings.clear()
	s.best = 0
	s.begin_encounter({"mission_id": "storage-test", "seed": 42})
	s.frame_ms.assign([10.0, 20.0, 30.0])
	s.model.score = 20000
	s.model.wave = 3
	s.model.finish("victory")
	s._drain_events()
	var path: String = s.perf_path
	check("eligible victory saves highest score", s.best == 22900)
	var stored := ConfigFile.new()
	check("settings saved successfully", stored.load(s.SAVE_DIR + "/settings.cfg") == OK)
	check("record serialized", int(stored.get_value("records", "best", 0)) == 22900)
	s._volume("music", 0.12)
	s._volume("sfx", 0.34)
	var file := FileAccess.open(path, FileAccess.READ)
	var data: Dictionary = JSON.parse_string(file.get_as_text())
	file.close()
	check("performance written with matching result", data.final and data.result.outcome == "victory" and data.result.mission_id == "storage-test")
	check("performance percentile correct", data.p95_ms == 30 and data.p99_ms == 30 and data.mean_ms == 20)
	check("headless performance not reported as real FPS", not data.real_time_graphics)
	s.restart_encounter()
	check("new round uses unique recording path", s.perf_path != path)
	s.begin_encounter({"diagnostic": true})
	s.model.score = 99999
	s.model.finish("victory")
	s._drain_events()
	check("practice run does not overwrite actual best", s.best == 22900)
	s.queue_free()
	await process_frame
	s = instance_scene()
	await process_frame
	check("best persists across scene instances", s.best == 22900)
	check("independent music and effects settings persist", is_equal_approx(s.hud.music.value, 0.12) and is_equal_approx(s.hud.sfx.value, 0.34))
	s.queue_free()
	await process_frame
	var result := {"checks": checks, "all_pass": checks.all(func(c): return c.pass), "storage_scope": "isolated validation project user directory"}
	file = FileAccess.open("res://../../data/storage_checks.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(result, "\t"))
	file.close()
	quit(0 if result.all_pass else 1)
