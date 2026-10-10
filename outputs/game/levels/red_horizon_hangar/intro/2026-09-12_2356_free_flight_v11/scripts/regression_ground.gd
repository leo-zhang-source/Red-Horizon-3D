extends SceneTree
const PATH := "res://场景/机库开场3D/hangar_intro_3d.tscn"
var failures: Array[String] = []
var checks := 0
var samples: Array = []
func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok: failures.append(message); push_error(message)
func _initialize() -> void: call_deferred("run")
func settle(frames: int = 6) -> void:
	for i in frames: await physics_frame
func intent(direction: Vector2) -> void:
	for action in ["move_left","move_right","move_forward","move_back"]: Input.action_release(action)
	if direction.x < 0: Input.action_press("move_left",-direction.x)
	if direction.x > 0: Input.action_press("move_right",direction.x)
	if direction.y < 0: Input.action_press("move_forward",-direction.y)
	if direction.y > 0: Input.action_press("move_back",direction.y)
func walk(player: CharacterBody3D, target: Vector3) -> bool:
	player.rotation = Vector3.ZERO
	for i in 480:
		var diff := Vector2(target.x-player.position.x,target.z-player.position.z)
		intent(diff.normalized()*minf(1.0,diff.length()/0.25))
		await physics_frame
		samples.append([player.position.x,player.position.y,player.position.z])
		if diff.length() < 0.06:
			intent(Vector2.ZERO)
			await settle(10)
			return true
	intent(Vector2.ZERO)
	return false
func snapshot(scene: Node) -> Dictionary:
	var lamps := {}
	for node in scene.get_children():
		if node is Light3D:
			lamps[str(node.name)] = [str(node.transform),str(node.light_color),node.light_energy,node.shadow_enabled]
	var env: Environment = scene.get_node("WorldEnvironment").environment
	return {"lights":lamps,"environment":[str(env.background_color),str(env.ambient_light_color),env.ambient_light_energy,env.tonemap_mode,env.tonemap_exposure,env.fog_enabled,env.glow_enabled,env.ssao_enabled],"quality":scene.get_node("Quality").start_preset}
func run() -> void:
	var baseline: Node = load("res://main.tscn").instantiate()
	root.add_child(baseline)
	await settle()
	var appearance := snapshot(baseline)
	baseline.free()
	await settle()
	var intro: Node = load(PATH).instantiate()
	root.add_child(intro)
	current_scene = intro
	await settle(30)
	check(snapshot(intro) == appearance,"original 17 lights, environment and quality restored exactly")
	check(intro.get_node("Quality").start_preset == 1,"original saved medium quality preset restored")
	var robot: AresRobotArm = intro.get_node("RobotArm")
	check(robot.auto_repeat and robot.repeat_delay == 10.0 and robot.sparks_enabled,"robot autoplay, 10s wait and sparks restored")
	check(not intro.get_node("Model").find_child("Robot_Service_Root",true,false).visible,"no duplicate static arm visible")
	check(intro.get_node("Model").find_child("Robot_Service_Root",true,false).find_child("GroundCollision",true,false) == null,"no ghost static arm collision")
	var player: HangarGroundPlayer3D = intro.ground_player
	check(player.is_on_floor(),"spawn grounded")
	var start := player.position.y
	Input.action_press("jump")
	await settle(2)
	Input.action_release("jump")
	var peak := player.position.y
	for i in 90: await physics_frame; peak = maxf(peak,player.position.y)
	check(peak-start > 0.7 and player.is_on_floor(),"Space jump rises and lands with original controller")
	check(player.walk_speed == 3.4 and player.sprint_speed == 6.2 and player.mouse_sensitivity == 0.0022,"original movement settings inherited")
	check(not intro.boarding_area.try_board(),"no boarding at stair foot")
	check(await walk(player,Vector3(-6.8,1.65,2.25)),"walk up stairs continuously")
	check(absf(player.position.y-1.65)<0.08 and player.is_on_floor(),"arrive at deck height")
	check(not intro.boarding_area.try_board(),"stair landing outside boarding distance")
	check(await walk(player,Vector3(-6.8,1.65,-1.0)),"walk along deck to marker")
	check(await walk(player,Vector3(-5.99,1.65,-1.0)),"walk toward aircraft-facing deck edge")
	player.camera.look_at(player.camera.global_position+Vector3.RIGHT,Vector3.UP)
	await settle()
	print("BOARD_DEBUG pos=",player.position," overlap=",intro.boarding_area.overlaps_body(player)," target=",intro.boarding_area.target_point," distance=",player.camera.global_position.distance_to(intro.boarding_area.target_point)," floor=",player.is_on_floor()," forward=",-player.camera.global_basis.z)
	check(intro.boarding_area.refresh(),"level gaze works at previously failing Z=-1 station")
	check(intro.prompt.visible,"E prompt shown without downward aiming")
	player.camera.look_at(player.camera.global_position+Vector3.LEFT,Vector3.UP)
	check(not intro.boarding_area.try_board(),"looking away rejected")
	player.camera.look_at(player.camera.global_position+Vector3.RIGHT,Vector3.UP)
	var wall := StaticBody3D.new()
	wall.collision_layer = 1
	wall.position = player.camera.global_position.lerp(intro.boarding_area.target_point,0.5)
	intro.add_child(wall)
	var box := BoxShape3D.new(); box.size = Vector3(0.2,1,1)
	var collision := CollisionShape3D.new(); collision.shape = box; wall.add_child(collision)
	await settle()
	check(not intro.boarding_area.try_board(),"intervening wall blocks boarding")
	wall.free()
	await settle()
	var valid_pos := player.position
	player.position.y -= 1.65
	check(not intro.boarding_area.try_board(),"below-platform boarding rejected")
	player.position = valid_pos
	await settle(12)
	var key := InputEventKey.new(); key.physical_keycode = KEY_E; key.pressed = true
	intro._unhandled_input(key)
	await settle(12)
	check(intro.boarding_count == 1 and intro.state == intro.State.BOARDING,"E boards once from level gaze")
	check(not player.input_enabled and player.collision_layer == 0 and player.get_node("BodyShape").disabled,"walking and hidden player collision disabled")
	check(intro.preflight.active,"boarding automatically starts preparation without P")
	await settle(425)
	check(intro.state == intro.State.LAUNCH_ASSIST,"automatic sequence ends in throttle-controlled launch ready state")
	check(intro.camera.current and intro.camera.get_parent() is SpringArm3D,"camera switched to collision-protected third-person rig")
	var cam: Camera3D = intro.camera
	check(cam.global_position.z < -5.3 and cam.global_position.y > 4.5,"camera behind and above aircraft")
	check(not cam.is_position_behind(Vector3(0,2.4,0)),"aircraft is in front of camera")
	check(cam.fov == 62.0,"boarding FOV 62")
	var camera_query := PhysicsShapeQueryParameters3D.new()
	var camera_sphere := SphereShape3D.new(); camera_sphere.radius = 0.2
	camera_query.shape = camera_sphere; camera_query.transform.origin = cam.global_position; camera_query.collision_mask = 1
	check(intro.get_world_3d().direct_space_state.intersect_shape(camera_query).is_empty(),"camera body is clear of environment")
	check(not intro.boarding_area.try_board(),"repeat boarding rejected")
	var frozen := player.position
	intent(Vector2(1,1)); Input.action_press("jump"); await settle(15)
	intent(Vector2.ZERO); Input.action_release("jump")
	check(player.position == frozen,"no walking or jumping after boarding")
	check(robot.spark_count > 0,"restored arm emitted contact sparks during test")
	var camera_pos := cam.global_position
	current_scene = null; intro.free(); await settle()
	# A separate cursor-click branch tests clicking the actual visible aircraft.
	var second: Node = load(PATH).instantiate(); root.add_child(second); current_scene = second
	second.ground_player.position = Vector3(-5.99,1.67,-1.91)
	second.ground_player.camera.look_at(second.boarding_area.target_point,Vector3.UP)
	await settle(20)
	var click := InputEventMouseButton.new(); click.button_index = MOUSE_BUTTON_LEFT; click.pressed = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	click.position = second.ground_player.camera.unproject_position(second.boarding_area.target_point)
	second.ground_player._unhandled_input(click)
	second._unhandled_input(click)
	await settle(12)
	check(second.boarding_count == 1 and second.camera.current,"free-cursor aircraft click changes camera")
	var report := {"checks":checks,"failures":failures,"jump_rise_m":peak-start,"walk_frames":samples.size(),"camera_position":[camera_pos.x,camera_pos.y,camera_pos.z],"original_lights":appearance.lights.size(),"walk_samples":samples}
	FileAccess.open(OS.get_cmdline_user_args()[0]+"/ground.json",FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
	print("RESTORE_RESULT=",JSON.stringify({"checks":checks,"failures":failures,"jump":peak-start,"camera":str(camera_pos)}))
	current_scene = null; second.free(); await settle(); quit(0 if failures.is_empty() else 1)
