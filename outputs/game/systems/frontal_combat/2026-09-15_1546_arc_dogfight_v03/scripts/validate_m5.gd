extends SceneTree
const SCENE := preload("res://场景/正面弹幕测试/frontal_combat_test.tscn")
var scene: Node3D
var failures: Array[String] = []
var results := {}
var out_dir: String

func check(ok: bool, label: String, detail: Variant = null) -> void:
	results[label] = {"ok": ok, "detail": detail}
	if not ok:
		failures.append(label)
		print("CHECK FAILED: ", label)

func key(code: Key, echo := false) -> InputEventKey:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.pressed = true
	event.echo = echo
	return event

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	out_dir = OS.get_cmdline_user_args()[0]
	scene = SCENE.instantiate()
	scene.drive_externally = true
	root.add_child(scene)
	scene.set_process(false)
	await process_frame
	_input_path()
	_clock()
	_record_integrity()
	_peak_and_event()
	await process_frame
	var file := FileAccess.open(out_dir.path_join("m5_checks.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify({"checks": results.size(), "results": results, "failures": failures,
		"synthetic_clock_only": true, "real_fps_tested": false}, "  "))
	file.close()
	scene.queue_free()
	await process_frame
	print("M5_RESULT checks=%d failures=%d" % [results.size(), failures.size()])
	quit(0 if failures.is_empty() else 1)

func _input_path() -> void:
	scene.reset_match()
	scene.start_fight()
	scene._toggle_pause()
	var n: int = scene.restarts
	root.push_input(key(KEY_R))
	check(scene.restarts == n + 1 and scene.state == 0 and not scene.paused and not paused,
		"actual viewport R input works while paused")
	root.push_input(key(KEY_R, true))
	check(scene.restarts == n + 1, "held R echo does not repeatedly restart")
	scene.start_fight()
	scene._toggle_pause()
	scene._unhandled_input(key(KEY_SPACE))
	check(scene.player.dash.uses == 0 and scene.paused, "pause still blocks combat actions")
	scene._unhandled_input(key(KEY_ESCAPE))
	check(not scene.paused and scene.trigger_latched, "resume retains release-before-fire rule")

func _clock() -> void:
	scene.reset_match()
	scene._sample_frame_clock(1000000)
	scene._sample_frame_clock(2000000)
	check(scene.frame_ms.is_empty(), "READY clock intervals excluded")
	scene.start_fight()
	scene._sample_frame_clock(3000000)
	scene._sample_frame_clock(3010000)
	check(scene.frame_ms.size() == 1 and is_equal_approx(scene.frame_ms[0], 10.0), "first fight interval measured in milliseconds")
	scene._toggle_pause()
	scene._sample_frame_clock(4000000)
	scene._sample_frame_clock(5000000)
	check(scene.frame_ms.size() == 1, "pause intervals excluded")
	scene._toggle_pause()
	scene._sample_frame_clock(6000000)
	scene._sample_frame_clock(6020000)
	check(scene.frame_ms.size() == 2 and is_equal_approx(scene.frame_ms[1], 20.0), "resume discards pause gap")
	scene._finish(scene.State.WON)
	scene._sample_frame_clock(6050000)
	scene._sample_frame_clock(6090000)
	check(scene.frame_ms.size() == 3 and is_equal_approx(scene.frame_ms[2], 30.0), "last fight frame retained after result")
	check(scene.result_frame_ms.size() == 1 and is_equal_approx(scene.result_frame_ms[0], 40.0), "result effect samples kept separately")
	var stats: Dictionary = scene.frame_stats(0)
	check(is_equal_approx(stats.avg, 20.0) and stats.over_16_7ms == 2 and stats.over_33ms == 0, "fight statistics exclude result and pause")
	scene._result_capture = false
	scene._sample_frame_clock(6130000)
	check(scene.result_frame_ms.size() == 1, "result panel idle time excluded after capture window")
	scene.reset_match()
	check(scene.frame_ms.is_empty() and scene.result_frame_ms.is_empty() and scene.frame_samples_total == 0,
		"new attempt has fresh samples and counters")
	var series := PackedFloat32Array()
	for i in range(1, 101): series.append(float(i))
	stats = scene._summarize_frames(series)
	check(stats.p50 == 50.0 and stats.p95 == 95.0 and stats.p99 == 99.0, "nearest-rank percentiles verified")
	scene.frame_ms.resize(scene.FRAME_LIMIT)
	scene.frame_ms.fill(1.0)
	scene.frame_samples_total = scene.FRAME_LIMIT
	scene._accept_frame_sample(125.0, 1)
	check(scene.frame_ms[-1] == 125.0 and scene.frame_samples_total == scene.FRAME_LIMIT + 1 and scene.frame_samples_dropped == 600,
		"long attempts retain new frames with explicit truncation count")

func _record_integrity() -> void:
	scene.reset_match()
	scene.drive_externally = false # Processing stays disabled; this exercises manual diagnostics.
	scene.start_fight()
	scene._unhandled_input(key(KEY_1))
	scene._unhandled_input(key(KEY_1))
	check(not scene.player.invincible and scene.diagnostic_used, "turning invincibility off cannot erase diagnostic history")
	scene.reset_match()
	scene.start_fight()
	check(not scene.diagnostic_used, "fresh standard attempt not contaminated by prior diagnostics")
	scene._unhandled_input(key(KEY_2))
	scene._unhandled_input(key(KEY_2))
	scene._unhandled_input(key(KEY_2))
	check(scene.enemy.motion_mode == 0 and scene.diagnostic_used, "restoring AUTO cannot erase diagnostic history")
	scene.drive_externally = true
	scene.reset_match()
	scene.start_fight()
	scene.fight_time = 12.0
	scene.enemy.hp = 345
	scene.last_summary = {"result": "STALE"}
	var record: Dictionary = scene.perf_record("manual")
	check(record.match.result == "战斗" and record.match.enemy_hp == 345 and record.match.time == 12.0,
		"manual record reflects live attempt rather than previous result")
	check(record.match.scripted and record.match.diagnostic_used and record.display_backend == "headless",
		"script-driven synthetic record cannot masquerade as human GPU run")
	check(record.schema_version == 2 and record.has("physical_window") and record.has("result_frames") and record.has("settings"),
		"record carries rendering context, result samples and parameters")
	var first: String = scene.write_perf_record(record, out_dir.path_join("synthetic_perf"))
	var frozen := FileAccess.get_file_as_string(first)
	var second: String = scene.write_perf_record(record, out_dir.path_join("synthetic_perf"))
	check(first != second and FileAccess.file_exists(first) and FileAccess.file_exists(second), "rapid saves use distinct files")
	check(FileAccess.get_file_as_string(first) == frozen, "later save never overwrites earlier record")
	scene.reset_match()
	check(scene.last_summary.is_empty() and scene.peak_rounds == 0 and scene.sample_events.is_empty(),
		"reset removes prior result, peak and event history")

func _peak_and_event() -> void:
	scene.reset_match()
	scene.start_fight()
	scene.rounds.spawn(Vector3(0, 20, 30), Vector3(0, 0, -13), 0.8)
	scene.player.hp = 0
	scene.simulate(1.0/60.0, {})
	check(scene.state == 3 and scene.rounds.count == 0 and scene.peak_rounds == 1, "final tick peak survives result cleanup")
	scene.reset_match()
	scene.start_fight()
	scene.simulate(1.0/60.0, {"move": Vector3.RIGHT, "dash": true})
	var dash_events := 0
	for item in scene.sample_events:
		if item.kind == "dash": dash_events += 1
	check(dash_events == 1 and scene.player.dash.uses == 1, "accepted dash recorded exactly once")
	for i in 2100: scene._note_event("synthetic")
	check(scene.sample_events.size() == 2048 and scene.sample_event_overflow > 0, "event recording is bounded and overflow disclosed")
