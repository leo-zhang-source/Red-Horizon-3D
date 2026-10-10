extends SceneTree
var failures: Array[String] = []
var checks := 0
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
		push_error(label)
func advance(arm: AresRobotArm, seconds: float) -> void:
	for i in range(int(round(seconds * 24.0))):
		arm.player.advance(1.0 / 24.0)
func rest_error(arm: AresRobotArm) -> float:
	var result := 0.0
	arm.skeleton.force_update_all_bone_transforms()
	for i in range(arm.skeleton.get_bone_count()):
		result = maxf(result, arm.skeleton.get_bone_global_pose(i).origin.distance_to(arm.skeleton.get_bone_global_rest(i).origin))
	return result
func run() -> void:
	var world: Node = load("res://robot_arm/hangar_with_robot.tscn").instantiate()
	root.add_child(world)
	current_scene = world
	var arm := world.get_node("RobotArm") as AresRobotArm
	arm.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	check(get_first_node_in_group("robot_arm") == arm, "group API registration")
	check(arm.skeleton.get_bone_count() == 32, "32 bones")
	check(world.removed_static_meshes == 95, "all 95 static robot meshes hidden")
	check(world.collision_triangles > 1000, "hangar collision preserved")
	for item in [[arm.DEPLOY, 3.0], [arm.WORK, 4.0], [arm.RETRACT, 3.0], [arm.FULL, 12.0]]:
		check(arm.play_clip(item[0]), "play " + str(item[0]))
		check(is_equal_approx(arm.player.get_animation(item[0]).length, item[1]), "duration " + str(item[0]))
		advance(arm, item[1] + 0.1)
		check(arm.player.is_playing() == (item[0] == arm.WORK), "loop behavior " + str(item[0]))
	arm.play_full()
	advance(arm, 1.0)
	arm.pause()
	check(not arm.player.is_playing(), "pause")
	var paused_at := arm.player.current_animation_position
	arm.resume()
	check(arm.player.is_playing() and is_equal_approx(arm.player.current_animation_position, paused_at), "resume preserves time")
	arm.reset_folded()
	check(not arm.player.is_playing() and rest_error(arm) < 0.00001, "stop and rest")
	arm.toggle_pause()
	check(arm.player.current_animation == arm.FULL, "idle toggle starts full")
	arm.play_sequence(3)
	advance(arm, 18.25)
	check(not arm.player.is_playing() and rest_error(arm) < 0.00001, "deploy work x3 retract sequence")
	arm.play_sequence()
	advance(arm, 1.0)
	arm.work_loop()
	advance(arm, 8.0)
	check(arm.player.is_playing() and arm.player.current_animation == arm.WORK, "new call cancels sequence")
	arm.reset_folded()
	advance(arm, 3.0)
	check(not arm.player.is_playing() and rest_error(arm) < 0.00001, "reset cancels sequence")
	check(not arm.play_clip(&"missing") and not arm.player.is_playing(), "unknown clip rejected")
	var other := load("res://robot_arm/robot_arm.tscn").instantiate() as AresRobotArm
	root.add_child(other)
	other.work_loop()
	arm.play_sequence()
	advance(arm, 3.1)
	check(other.player.get_animation(arm.WORK).loop_mode == Animation.LOOP_LINEAR, "instance resources isolated")
	other.free()
	arm.reset_folded()
	var references: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://v09_robot_test/blender_pose_reference.json"))
	var max_error := 0.0
	for clip in references:
		arm.play_clip(clip)
		for frame in references[clip]:
			arm.player.seek((float(frame) - 1.0) / 24.0, true)
			arm.player.advance(0.0)
			arm.skeleton.force_update_all_bone_transforms()
			for bone in references[clip][frame]:
				var xyz: Array = references[clip][frame][bone].position
				var expected := Vector3(xyz[0], xyz[2], -xyz[1])
				var actual := (arm.skeleton.global_transform * arm.skeleton.get_bone_global_pose(arm.skeleton.find_bone(bone))).origin
				max_error = maxf(max_error, actual.distance_to(expected))
	check(max_error < 0.0001, "integrated world-space poses match Blender")
	arm.reset_folded()
	for key in [KEY_F5, KEY_F6, KEY_F7, KEY_F8, KEY_F9, KEY_F10, KEY_F11]:
		var event := InputEventKey.new()
		event.physical_keycode = key
		event.pressed = true
		arm._unhandled_key_input(event)
	check(arm.player.current_animation == arm.DEPLOY, "shortcuts reach sequence")
	arm.reset_folded()
	var report := {"checks": checks, "failures": failures, "max_blender_error_m": max_error, "static_hidden": world.removed_static_meshes, "collision_triangles": world.collision_triangles, "collision_build_ms": world.collision_build_ms}
	print("INTEGRATION_TEST_RESULT=", JSON.stringify(report))
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		var file := FileAccess.open(args[0], FileAccess.WRITE)
		file.store_string(JSON.stringify(report, "  "))
	world.free()
	quit(0 if failures.is_empty() else 1)
