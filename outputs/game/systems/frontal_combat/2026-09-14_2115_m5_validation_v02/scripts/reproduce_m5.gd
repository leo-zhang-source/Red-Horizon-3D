extends SceneTree
const SCENE := preload("res://场景/正面弹幕测试/frontal_combat_test.tscn")
var failures: Array[String] = []
var results := {}

func check(ok: bool, label: String, detail: Variant = null) -> void:
	results[label] = {"ok": ok, "detail": detail}
	if not ok:
		failures.append(label)
		print("CHECK FAILED: ", label)

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var scene := SCENE.instantiate()
	scene.drive_externally = true
	root.add_child(scene)
	scene.frame_ms.clear()
	scene._process(0.25)
	check(scene.frame_ms.size() == 0, "READY frames excluded from fight stats", scene.frame_ms.size())
	scene.start_fight()
	scene.frame_ms.clear()
	scene._toggle_pause()
	scene._process(0.5)
	check(scene.frame_ms.size() == 0, "paused frames excluded from fight stats", scene.frame_ms.size())
	var key := InputEventKey.new()
	key.physical_keycode = KEY_R
	key.pressed = true
	scene._unhandled_input(key)
	check(scene.state == 0 and not scene.paused and not paused, "R through input handler restarts while paused")
	scene.frame_ms.append(123.0)
	scene.peak_rounds = 99
	scene.last_summary = {"result": "old match"}
	scene.reset_match()
	check(scene.frame_ms.is_empty() and scene.peak_rounds == 0 and scene.last_summary.is_empty(), "restart clears per-match performance state")
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	file.store_string(JSON.stringify({"checks": results, "failures": failures}, "  "))
	file.close()
	scene.queue_free()
	await process_frame
	print("REPRO_RESULT failures=", failures.size())
	quit(1 if not failures.is_empty() else 0)
