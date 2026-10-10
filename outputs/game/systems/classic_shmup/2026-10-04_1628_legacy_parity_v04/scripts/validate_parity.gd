extends SceneTree
const Scene = preload("res://场景/传统弹幕测试/classic_shmup_test.tscn")
var checks: Array = []
func check(label: String, ok: bool) -> void:
	checks.append({"label":label,"pass":ok})
	print("PASS " if ok else "FAIL ",label)
func frames(n: int) -> void:
	for i in range(n): await process_frame
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	root.size = Vector2i(3840,2160)
	var original_bus_count := AudioServer.bus_count
	var scene = Scene.instantiate()
	scene.sound_enabled=false
	scene.save_records=false
	root.add_child(scene)
	await frames(3)
	var p = scene.game.get_node("Player")
	check("title pauses encounter only", scene.session.paused and not paused)
	check("normal time scale unchanged", is_equal_approx(Engine.time_scale,1.0))
	check("standalone practice on, damage multiplier unchanged", scene.session.practice_invincible and not p._god_mode)
	check("player HP 5 plus core",p._hearts==5 and p._core_intact)
	check("player speed 1500 and margin20",p.speed==1500.0 and p.edge_margin==20.0)
	check("main .17, side .11, original offsets",p.main_fire_rate==0.17 and p.side_fire_rate==0.11 and p.muzzle_offset==260.0 and p.side_offset_y==150.0)
	check("scene override finale acceleration25000",p.finale_burst_accel==25000.0)
	check("camera closer50 with 50degree slope",absf(scene.view.camera.position.distance_to(scene.view.camera_focus)-50.0)<0.01 and scene.view.camera_pitch==50.0)
	for point in [Vector2(20,20),Vector2(3820,2140),Vector2(1920,1080)]:
		check("screen projection roundtrip "+str(point),scene.view.camera.unproject_position(scene.view.pixel_world(point)).distance_to(point)<0.01)
	check("world hidden and HUD retained",scene.game.get_node("Player/Sprite2D").visibility_layer==2 and scene.game.get_node("Player").visibility_layer==1 and scene.game.get_node("HUD/Score").visibility_layer==1)
	var sp = scene.game.get_node("WaveSpawner")
	check("authored spawn intervals",sp.spawn_delay==5.0 and sp.reaper_delay==5.0 and sp.reaper_interval==0.5 and sp.boss_delay==2.5)
	await frames(30)
	check("title holds initial spawn timer",not sp._wave_done and scene.session.timers[0].time_left==5.0)
	scene._start()
	await frames(3)
	var shots = scene.session.get_nodes_in_group("bullet")
	check("three independent main/side shots",shots.size()==3)
	check("bullet speed3000 damage1",shots.size()>0 and shots[0].speed==3000.0 and shots[0].damage==1.0)
	p._take_damage()
	check("practice immune without triple damage",p._hearts==5 and not p._god_mode)
	scene.set_encounter_paused(true)
	var before: Vector2 = p.position
	var timer_before: float = scene.session.timers[0].time_left
	await frames(30)
	check("pause freezes player and wave timer",p.position==before and scene.session.timers[0].time_left==timer_before)
	check("pause leaves outer tree active",not paused)
	scene.set_encounter_paused(false)
	await frames(301)
	check("wave1 spawns five actual enemies",sp._wave_done and sp._enemies.size()==5)
	var dust = sp._enemies[0]
	check("dust hp speed bullet timing",dust.max_hp==50 and dust.entry_speed==350 and dust.fire_rate==1.5 and dust.bullet_speed==1500)
	check("dust V anchor exact",dust.target_y==240.0 and dust.sway_phase==0.0)
	for e in sp._enemies:
		if is_instance_valid(e): e._die()
	await frames(2)
	check("clear schedules full five second wait",sp._reaper_spawned and scene.session.get_nodes_in_group("side_reaper").is_empty())
	await frames(370)
	check("all three reapers listed",sp._reapers_listed and sp._reapers.size()==3)
	var reaper = sp._reapers[0]
	check("reaper timing hp movement original",reaper.max_hp==25 and reaper.move_speed==1600 and reaper.off_margin==1000 and reaper.lock_time==0.1 and reaper.windup_time==0.5 and reaper.beam_time==0.42)
	var arm: Node
	for enemy in scene.session.get_nodes_in_group("enemy"):
		if enemy.get_script().resource_path.ends_with("mech_arm.gd"):arm=enemy
	check("saw exists with original random lower-half target",arm!=null and arm._swing_y+40>=1080 and arm._swing_y+40<=2080)
	for e in sp._reapers:
		if is_instance_valid(e): e._die()
	await frames(165)
	var boss = scene.session.get_first_node_in_group("boss")
	check("boss natural transition",boss!=null and sp._boss_spawned)
	check("boss scene overrides retained",boss.max_hp==50 and boss.turret_score==200 and boss.core_score==1000)
	check("boss independent component HP",boss.turret_hp==50 and boss.core_hp==200 and boss._turrets.size()==4)
	check("boss ring/gun speeds",boss.ring_bullet_speed==1000 and boss.mg_bullet_speed==650 and boss.mg_burst==6 and boss.mg_rate==0.09)
	check("boss lasers timings",boss.laser_warn_time==1.6 and boss.laser_sweep_time==5.5 and boss.laser_cooldown==2.0)
	for entry in boss._turrets:
		if not entry.dead: boss._destroy_turret(entry)
	check("all turrets open core",boss._stage=="core" and boss._core_alive)
	boss._destroy_core()
	check("core opens body and stops attacks",boss._stage=="body" and boss._body_vulnerable and not boss.ring_attack and not boss.laser_attack)
	boss._die()
	await frames(2)
	check("victory waits for authored finale",not scene.game.get_node("Victory").visible and scene.last_result.is_empty())
	await frames(215)
	check("finale starts after 3.5 sec",p._finale)
	await frames(215)
	check("victory after seven seconds",scene.game.get_node("Victory").visible and scene.last_result.get("outcome")=="victory")
	check("test result never claims perfect",scene.last_result.diagnostic and not scene.last_result.perfect)
	check("no runtime 3D bullet cap",scene.view.bullet_mesh.instance_count>=scene.view.bullet_mesh.visible_instance_count)
	scene.pending_start=false
	scene.restart_encounter()
	await frames(3)
	check("restart preserves practice and clears result",scene.session.practice_invincible and scene.last_result.is_empty() and not scene.started)
	scene.pending_context={"test_invincible":false}
	scene.restart_encounter()
	await frames(2)
	p=scene.game.get_node("Player")
	var hud=scene.game.get_node("HUD")
	p._take_damage()
	check("normal first hit loses one and100points",p._hearts==4 and hud.get_score()==-100)
	for i in range(4):p._take_damage()
	check("five hits empty shields, core remains",p._hearts==0 and p._core_intact and not p._dying)
	p._take_damage()
	check("sixth hit starts death",not p._core_intact and p._dying)
	scene.session.time_scale=0.5
	check("local slowdown leaves Engine unchanged",Engine.time_scale==1.0)
	scene.queue_free()
	await frames(5)
	check("cleanup removes scoped audio buses",AudioServer.bus_count==original_bus_count)
	var formal=Scene.instantiate()
	formal.embedded=true
	formal.sound_enabled=false
	formal.save_records=false
	formal.begin_encounter({"mission_id":"parity"})
	root.add_child(formal)
	await frames(3)
	check("host starts normally without practice",formal.started and not formal.session.practice_invincible)
	formal.set_encounter_paused(true)
	check("host pause stays local",formal.session.paused and not paused)
	formal.request_return()
	check("host return aborts once",formal.last_result.outcome=="aborted" and formal.return_emitted)
	formal.queue_free()
	await frames(6)
	OS.delay_msec(250) # Let the real audio mixer release stopped playbacks after fast simulated frames.
	await frames(3)
	var file=FileAccess.open("res://../parity_checks.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(checks,"\t"));file.close()
	var fail=checks.filter(func(c):return not c.pass)
	print("CHECKS ",checks.size()," FAILED ",fail.size())
	quit(0 if fail.is_empty() else 1)
