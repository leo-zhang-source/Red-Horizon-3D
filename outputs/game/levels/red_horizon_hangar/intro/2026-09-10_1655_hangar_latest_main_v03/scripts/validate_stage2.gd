extends SceneTree
var failures: Array[String] = []
var checks := 0
var samples: Array = []
func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures.append(message)
		push_error(message)
func _initialize() -> void:
	call_deferred("run")
func settle(frames: int = 8) -> void:
	for i in frames: await physics_frame
func walk_to(player: HangarGroundPlayer3D, target: Vector3) -> bool:
	for i in range(360):
		var diff := Vector2(target.x - player.position.x, target.z - player.position.z)
		player.move_input = diff.normalized() * minf(1, diff.length() / 0.4)
		await physics_frame
		samples.append([player.position.x,player.position.y,player.position.z,player.is_on_floor()])
		if diff.length() < 0.045 and Vector2(player.velocity.x,player.velocity.z).length() < 0.25:
			player.move_input = Vector2.ZERO
			return true
	player.move_input = Vector2.ZERO
	return false
func run() -> void:
	var intro: Node = load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate()
	root.add_child(intro)
	current_scene = intro
	var player := intro.ground_player as HangarGroundPlayer3D
	player.read_keyboard = false
	await settle(20)
	check(player.is_on_floor(), "spawn is on hangar floor")
	check(not intro.boarding_area.try_board(), "cannot board from stair bottom")
	check(not intro.prompt.visible, "no prompt at stair bottom")
	check(await walk_to(player,Vector3(-6.8,1.65,2.25)), "walk continuously from stair foot to platform")
	check(absf(player.position.y - 1.65) < 0.08 and player.is_on_floor(), "arrive on 1.65m platform")
	var top: Vector3 = intro.vector(intro.layout.boarding_standing_point)
	check(await walk_to(player,Vector3(-6.8,1.65,top.z)), "walk along deck")
	check(await walk_to(player,top), "walk to plane-facing edge")
	await settle()
	check(intro.boarding_area.overlaps_body(player), "inside real boarding Area3D")
	player.camera.look_at(player.camera.global_position + Vector3(-1,0,0),Vector3.UP)
	await settle(2)
	check(not intro.boarding_area.refresh(), "looking away hides prompt")
	check(not intro.boarding_area.try_board(), "looking away rejects interaction")
	var aim: Vector3 = intro.vector(intro.layout.boarding_target)
	player.camera.look_at(aim,Vector3.UP)
	await settle(2)
	check(intro.boarding_area.refresh(), "looking at actual plane enables prompt")
	check(intro.prompt.visible, "prompt visible in valid pose")
	var good_position := player.global_position
	player.global_position.y -= 1.65
	check(not intro.boarding_area.try_board(), "cannot board from below the platform even with stale area overlap")
	player.global_position = good_position
	await settle(3)
	var wall := StaticBody3D.new()
	wall.collision_layer = 1
	wall.position = player.camera.global_position.lerp(aim,0.5)
	intro.add_child(wall)
	var wall_shape := CollisionShape3D.new()
	var wall_box := BoxShape3D.new()
	wall_box.size = Vector3(0.1,1.0,1.0)
	wall_shape.shape = wall_box
	wall.add_child(wall_shape)
	await settle(3)
	check(not intro.boarding_area.try_board(), "cannot board through intervening solid geometry")
	wall.queue_free()
	await settle(3)
	var distance := player.camera.global_position.distance_to(aim)
	check(distance <= intro.interaction_distance, "measured interaction distance respected")
	# Mouse click through the actual view, not a direct call to the boarding callback.
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	click.position = player.camera.unproject_position(aim)
	intro._unhandled_input(click)
	await settle(3)
	check(intro.state == intro.State.BOARDING and intro.boarding_count == 1, "left click enters BOARDING once")
	check(not player.input_enabled and not player.visible, "ground player hidden and input locked")
	check(player.collision_layer == 0 and player.collision_mask == 0 and player.get_node("BodyShape").disabled, "ground collision disabled")
	check(intro.camera.current, "camera transfers out of hidden ground player")
	check(not intro.boarding_area.try_board() and intro.boarding_count == 1, "repeat interaction rejected")
	var position_after_boarding := player.position
	player.move_input = Vector2(1,1)
	await settle(20)
	check(player.position.distance_to(position_after_boarding) < 0.00001, "walking cannot move after boarding")
	var max_step := 0.0
	for i in range(1,samples.size()):
		if samples[i][2] < 5.82 and samples[i][2] > 2.85:
			max_step = maxf(max_step,absf(samples[i][1]-samples[i-1][1]))
	check(max_step < 0.08, "ramp movement has no step-height jumps")
	# Fresh scene verifies the E key path independently of the mouse path.
	current_scene = null
	intro.queue_free()
	await settle(3)
	var second: Node = load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate()
	root.add_child(second)
	current_scene = second
	second.ground_player.read_keyboard = false
	second.ground_player.position = top + Vector3(0,0.02,0)
	second.ground_player.camera.look_at(aim,Vector3.UP)
	await settle(12)
	var key := InputEventKey.new()
	key.physical_keycode = KEY_E
	key.pressed = true
	second._unhandled_input(key)
	await settle(3)
	check(second.state == second.State.BOARDING and second.boarding_count == 1, "E key enters BOARDING once")
	var report := {"checks":checks,"failures":failures,"walk_frames":samples.size(),"max_ramp_frame_height_change_m":max_step,"interaction_distance_m":distance,"standing_point":[top.x,top.y,top.z],"target":[aim.x,aim.y,aim.z],"walk_samples":samples}
	FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
	print("STAGE2_RESULT=",JSON.stringify({"checks":checks,"failures":failures,"max_height_step":max_step,"distance":distance,"walk_frames":samples.size()}))
	current_scene = null
	second.queue_free()
	await settle(3)
	quit(0 if failures.is_empty() else 1)
