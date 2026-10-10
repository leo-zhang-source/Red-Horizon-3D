extends SceneTree
var game: Node2D
var controller: Node
var original := false
var trace: Array = []
func _initialize() -> void: call_deferred("run")
func frames(n: int) -> void:
	for i in range(n):await process_frame
func group(name: String) -> Array:
	return get_nodes_in_group(name) if original else controller.session.get_nodes_in_group(name)
func run() -> void:
	original = "--golden" in OS.get_cmdline_user_args()
	root.size=Vector2i(3840,2160)
	seed(713)
	if original:
		for bus in ["Music","SFX"]:
			AudioServer.add_bus();AudioServer.set_bus_name(AudioServer.bus_count-1,bus)
		game=load("res://golden/main.tscn").instantiate()
		root.add_child(game)
	else:
		controller=load("res://场景/传统弹幕测试/classic_shmup_test.tscn").instantiate()
		controller.production_aircraft=false
		controller.save_records=false
		controller.sound_enabled=false
		root.add_child(controller)
		game=controller.game
	await frames(3)
	var player=game.get_node("Player")
	if original:
		player.set_god_mode(true)
		player.god_damage_mult=1.0 # Diagnostic parity with practice immunity, without changing normal rules.
	game.get_node("StartScreen")._start_game()
	var spawner=game.get_node("WaveSpawner")
	for tick in range(1200):
		if tick==60:Input.action_press("ui_right")
		if tick==90:Input.action_release("ui_right")
		if tick==100:player._start_dodge()
		if tick==360:spawner.jump_to_wave(2)
		if tick==720:spawner.jump_to_wave(3)
		await process_frame
		if tick%30==0 or tick in [298,299,300,301,302,359,360,361,719,720,721]:
			var enemies=[]
			for e in group("enemy"):
				var item={"script":e.get_script().resource_path.get_file(),"p":[e.position.x,e.position.y],"rotation":e.rotation}
				for key in ["_hp","_phase","_entered","_stage","_ring_t","_mg_t","_mg_shots_left","_dive_state","_waiting","_fire_cd","_swing_y"]:
					if key in e:item[key]=e.get(key)
				enemies.append(item)
			var shots=[]
			for bullet in group("bullet")+group("enemy_bullet"):
				shots.append([bullet.position.x,bullet.position.y,bullet.speed,bullet.rotation])
			trace.append({"tick":tick,"player":[player.position.x,player.position.y],"dodge":[player._dodge_cd,player._dodging,player._invincible],"enemies":enemies,"bullets":shots,"score":game.get_node("HUD").get_score(),"time":game.get_node("HUD").get_time()})
	var f=FileAccess.open("res://../trace_"+("golden" if original else "ported")+".json",FileAccess.WRITE)
	f.store_string(JSON.stringify(trace,"\t"));f.close()
	for audio in game.find_children("*","AudioStreamPlayer",true,false):audio.stop();audio.stream=null
	if original:game.queue_free()
	else:controller.queue_free()
	paused=false
	await frames(4)
	OS.delay_msec(250)
	await frames(3)
	print("TRACE ","original" if original else "ported", " ",trace.size()," samples")
	quit()
