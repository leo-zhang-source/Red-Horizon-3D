extends SceneTree
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var world: Node = load("res://robot_arm/hangar_with_robot.tscn").instantiate()
	root.add_child(world)
	current_scene = world
	world.get_node("Hangar/Player").process_mode = Node.PROCESS_MODE_DISABLED
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.position = Vector3(11, 5.7, 5)
	camera.look_at(Vector3(5.05, 2.0, -3.5))
	camera.fov = 38
	camera.make_current()
	var arm := world.get_node("RobotArm") as AresRobotArm
	arm.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	arm.play_full()
	arm.player.seek(5.0, true)
	arm.player.advance(0.0)
	for i in range(12):
		await process_frame
	await RenderingServer.frame_post_draw
	var path := OS.get_cmdline_user_args()[0]
	var result := root.get_texture().get_image().save_png(path)
	print("CAPTURE_RESULT=", result)
	quit(result)
