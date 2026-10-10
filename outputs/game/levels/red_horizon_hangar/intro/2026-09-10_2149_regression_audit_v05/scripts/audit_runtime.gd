extends SceneTree
func _initialize() -> void: call_deferred("run")
func settle(frames: int = 6) -> void:
	for i in frames: await physics_frame
func lighting(scene: Node) -> Dictionary:
	var we := scene.find_child("WorldEnvironment",true,false) as WorldEnvironment
	var env := we.environment
	var lamps: Array = []
	for n: Light3D in scene.find_children("*","Light3D",true,false):
		lamps.append({"name":str(n.name),"type":n.get_class(),"energy":n.light_energy,"shadows":n.shadow_enabled})
	return {"environment":{"background_color":str(env.background_color),"background_energy":env.background_energy_multiplier,"ambient_color":str(env.ambient_light_color),"ambient_energy":env.ambient_light_energy,"tonemap_mode":env.tonemap_mode,"exposure":env.tonemap_exposure,"ssao":env.ssao_enabled,"glow":env.glow_enabled,"fog":env.fog_enabled},"lights":lamps}
func jump_trial(player: CharacterBody3D) -> Dictionary:
	await settle(120)
	var start := player.position.y
	var grounded := player.is_on_floor()
	Input.action_press("jump")
	await settle(2)
	Input.action_release("jump")
	var peak := maxf(start,player.position.y)
	for i in 90:
		await physics_frame
		peak = maxf(peak,player.position.y)
	return {"grounded_before":grounded,"rise_m":peak-start,"grounded_after":player.is_on_floor()}
func run() -> void:
	var report := {}
	var old: Node = load("res://main.tscn").instantiate()
	root.add_child(old)
	await settle()
	report.old_lighting = lighting(old)
	var old_player := old.find_child("Player",true,false) as CharacterBody3D
	assert(old_player != null)
	report.old_jump = await jump_trial(old_player)
	old.free()
	await settle()
	var intro: Node = load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate()
	root.add_child(intro)
	await settle()
	report.new_lighting = lighting(intro)
	var player: HangarGroundPlayer3D = intro.ground_player
	player.read_keyboard = false
	report.new_jump = await jump_trial(player)
	var rows: Array = []
	for z in [2.25,1.0,0.0,-1.0,-1.91,-2.5]:
		player.position = Vector3(-5.99,1.67,z)
		player.velocity = Vector3.ZERO
		await settle(12)
		for down in [0,15,30,45,55,65]:
			var angle := deg_to_rad(float(down))
			player.camera.look_at(player.camera.global_position + Vector3(cos(angle),-sin(angle),0),Vector3.UP)
			await settle(2)
			var eye := player.camera.global_position
			var ray := PhysicsRayQueryParameters3D.create(eye,eye-player.camera.global_basis.z*1.8,3,[player.get_rid()])
			var hit: Dictionary = intro.get_world_3d().direct_space_state.intersect_ray(ray)
			rows.append({"z":z,"look_down_degrees":down,"on_floor":player.is_on_floor(),"in_boarding_area":intro.boarding_area.overlaps_body(player),"prompt":intro.boarding_area.refresh(),"first_hit":"none" if hit.is_empty() else str(hit.collider.get_path())})
	report.boarding_samples=rows
	player.position = intro.vector(intro.layout.boarding_standing_point) + Vector3(0,0.02,0)
	player.camera.look_at(intro.vector(intro.layout.boarding_target),Vector3.UP)
	await settle(12)
	report.precisely_aimed_can_board = intro.boarding_area.refresh()
	var event := InputEventKey.new()
	event.physical_keycode = KEY_E
	event.pressed = true
	intro._unhandled_input(event)
	await settle()
	report.after_e_state = intro.state
	report.after_e_message = intro.status.text
	report.animation_players = intro.find_children("*","AnimationPlayer",true,false).size()
	FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
	print("AUDIT jump_old=",report.old_jump," jump_new=",report.new_jump," precise_board=",report.precisely_aimed_can_board," state=",report.after_e_state)
	intro.free()
	await settle()
	quit()
