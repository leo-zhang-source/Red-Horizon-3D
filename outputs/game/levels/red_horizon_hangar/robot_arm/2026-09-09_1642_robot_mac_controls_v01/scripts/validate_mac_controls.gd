extends SceneTree
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var arm: Node = load("res://robot_arm/robot_arm.tscn").instantiate()
	root.add_child(arm)
	arm.enable_shortcuts = true
	var keys := [KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7]
	var expected := [arm.DEPLOY, arm.WORK, arm.RETRACT, arm.FULL]
	var failures: Array[String] = []
	for i in keys.size():
		var event := InputEventKey.new()
		event.physical_keycode = keys[i]
		event.pressed = true
		arm._unhandled_key_input(event)
		if i < 4 and arm.player.current_animation != expected[i]:
			failures.append("wrong clip for key " + str(i + 1))
		if i == 4 and arm.player.is_playing():
			failures.append("pause failed")
		if i == 5 and arm.player.is_playing():
			failures.append("reset failed")
		if i == 6 and arm.player.current_animation != arm.DEPLOY:
			failures.append("sequence failed")
	var report := {"keys_tested": 7, "failures": failures}
	print("MAC_CONTROLS_RESULT=", JSON.stringify(report))
	FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
	arm.free()
	quit(0 if failures.is_empty() else 1)
