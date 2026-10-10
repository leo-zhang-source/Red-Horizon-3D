extends SceneTree
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var world: Node = load(ProjectSettings.get_setting("application/run/main_scene")).instantiate()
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
	await process_frame
	arm.player.seek(4.7, true)
	while arm.player.current_animation_position < 5.14:
		await process_frame
	await RenderingServer.frame_post_draw
	print("VISIBLE_SPARK_EVENT_COUNT=", arm.spark_count)
	var result := root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
	print("CAPTURE_RESULT=", result)
	quit(result)
