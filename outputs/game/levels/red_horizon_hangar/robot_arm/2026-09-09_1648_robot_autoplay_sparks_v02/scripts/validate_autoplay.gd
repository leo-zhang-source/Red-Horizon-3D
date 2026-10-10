extends SceneTree
var failures: Array[String] = []
func check(ok: bool, message: String) -> void:
	if not ok:
		failures.append(message)
		push_error(message)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var world: Node = load(ProjectSettings.get_setting("application/run/main_scene")).instantiate()
	root.add_child(world)
	current_scene = world
	var arm := world.get_node("RobotArm") as AresRobotArm
	arm.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	arm.set_process(false)
	await process_frame
	check(arm.auto_repeat and arm.player.current_animation == arm.FULL, "main scene starts full automatically")
	var bursts: Array = []
	var elapsed := [0.0]
	arm.contact_sparks_emitted.connect(func(): bursts.append(elapsed[0]))
	for i in range(288):
		elapsed[0] = (i + 1) / 24.0
		arm.player.advance(1.0 / 24.0)
	check(arm.spark_count == 2, "exactly two full-clip contact bursts")
	check(bursts.size() == 2 and absf(bursts[0] - 5.0) < 0.05 and absf(bursts[1] - 7.0) < 0.05, "contacts at 5 and 7 seconds")
	check(not arm.player.is_playing(), "complete 12-second clip before waiting")
	arm._process(9.9)
	check(not arm.player.is_playing(), "no restart before ten-second gap")
	arm._process(0.11)
	check(arm.player.is_playing() and arm.player.current_animation == arm.FULL, "restart after ten-second gap")
	for i in range(288): arm.player.advance(1.0 / 24.0)
	check(arm.spark_count == 4, "second full cycle repeats both sparks")
	arm.set_auto_repeat(false)
	arm.reset_folded()
	arm._process(20)
	check(not arm.player.is_playing(), "auto repeat can be disabled")
	arm.work_loop()
	for i in range(192): arm.player.advance(1.0 / 24.0)
	check(arm.spark_count == 8, "two work loops repeat contact events")
	arm.reset_folded()
	arm.set_auto_repeat(true)
	arm.play_full()
	arm.pause()
	arm._process(20)
	check(not arm.player.is_playing() and arm._paused, "pause is respected by automatic timer")
	arm.resume()
	check(arm.player.is_playing(), "resume works")
	check(arm.sparks.get_parent() == arm.contact_socket and not arm.sparks.local_coords, "socket attachment and world-space particles")
	check(arm.contact_socket.bone_name == "SOCKET_FX_EngineContact", "correct contact bone")
	arm.set_auto_repeat(false)
	arm.reset_folded()
	var report := {"failures": failures, "first_cycle_sparks_seconds": bursts.slice(0, 2), "full_duration": 12, "repeat_gap": 10, "total_spark_events": arm.spark_count}
	FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
	print("AUTOPLAY_TEST=", JSON.stringify(report))
	world.free()
	quit(0 if failures.is_empty() else 1)
