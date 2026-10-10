extends Node

func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var out := OS.get_environment("RH_OUTDIR")
	await get_tree().physics_frame
	var p: CharacterBody3D = get_node("Main/Player")
	var pivot: Node3D = p.get_node("CamPivot")

	# 1. what the player sees on spawn
	await _place(p, pivot, Vector3(-5, 0.4, 17), -0.279, -0.06)
	await _shot(out, "01_spawn_first_person")

	# 2. at the foot of the maintenance stair, looking up it
	await _place(p, pivot, Vector3(-6.8, 0.4, 8.6), 0.0, 0.12)
	await _shot(out, "02_stair_foot")

	# 3. walk up, then look back down from the platform
	Input.action_press("move_forward")
	for i in 260: await get_tree().physics_frame
	Input.action_release("move_forward")
	for i in 30: await get_tree().physics_frame
	p.rotation.y = PI
	pivot.rotation.x = -0.35
	for i in 10: await get_tree().physics_frame
	await _shot(out, "03_from_platform_looking_down")
	print("PLATFORM_Y %.3f" % p.global_position.y)

	# 4. third person, so the body itself is visible
	await _place(p, pivot, Vector3(-5, 0.4, 12.0), -0.279, 0.0)
	var cam := Camera3D.new()
	get_node("Main").add_child(cam)
	cam.global_position = p.global_position + Vector3(2.2, 1.9, 3.0)
	cam.look_at(p.global_position + Vector3(0, 0.9, 0), Vector3.UP)
	cam.fov = 55.0
	cam.make_current()
	for i in 20: await get_tree().physics_frame
	await _shot(out, "04_player_body_third_person")
	get_tree().quit()


func _place(p: CharacterBody3D, pivot: Node3D, pos: Vector3, yaw: float, pitch: float) -> void:
	p.global_position = pos
	p.rotation = Vector3(0, yaw, 0)
	p.velocity = Vector3.ZERO
	pivot.rotation.x = pitch
	p.get_node("CamPivot/Camera3D").make_current()
	for i in 60:
		await get_tree().physics_frame


func _shot(dir: String, name: String) -> void:
	for i in 20:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	print("SHOT %s err=%d" % [name, img.save_png("%s/%s.png" % [dir, name])])
