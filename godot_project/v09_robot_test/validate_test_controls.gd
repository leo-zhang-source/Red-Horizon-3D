extends SceneTree
var failures: Array = []
func _initialize() -> void:
	call_deferred("run")
func require(ok: bool, message: String) -> void:
	if not ok:
		failures.append(message)
		push_error(message)
func run() -> void:
	var scene = load("res://v09_robot_test/robot_animation_test.tscn").instantiate()
	root.add_child(scene)
	await process_frame
	var player: AnimationPlayer = scene.player
	var sk: Skeleton3D = scene.skeleton
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	scene.toggle_pause()
	require(player.is_playing(), "Space from idle starts full demo")
	scene.toggle_pause()
	require(not player.is_playing(), "Pause")
	scene.toggle_pause()
	require(player.is_playing(), "Resume")
	scene.reset_folded()
	await process_frame
	require(not player.is_playing(), "Reset stops playback")
	var max_error := 0.0
	for i in range(sk.get_bone_count()):
		max_error = maxf(max_error, sk.get_bone_global_pose(i).origin.distance_to(sk.get_bone_global_rest(i).origin))
	require(max_error < 0.0001, "Reset returns all bones to rest")
	for name in scene.CLIPS:
		scene.play_clip(name)
		require(player.current_animation == name, "Clip button " + name)
		player.advance(0.1)
	scene.reset_folded()
	scene.play_sequence()
	for frame in range(440):
		player.advance(1.0 / 24.0)
	require(not player.is_playing(), "Sequence finishes stopped")
	max_error = 0.0
	for i in range(sk.get_bone_count()):
		max_error = maxf(max_error, sk.get_bone_global_pose(i).origin.distance_to(sk.get_bone_global_rest(i).origin))
	require(max_error < 0.0001, "Sequence resets to folded")
	await process_frame
	print("GODOT_TEST_CONTROLS ", "PASS" if failures.is_empty() else "FAIL", " failures=", failures)
	quit(0 if failures.is_empty() else 1)
