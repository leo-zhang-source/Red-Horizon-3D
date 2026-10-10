extends SceneTree
const Scene = preload("res://场景/传统弹幕测试/classic_shmup_test.tscn")
const Bullet = preload("res://战斗/传统弹幕/legacy/玩家/bullet.tscn")
var checks: Array = []
func check(label: String, ok: bool) -> void:
	checks.append({"label":label,"pass":ok})
	print("PASS " if ok else "FAIL ",label)
func frames(n: int) -> void:
	for i in range(n): await process_frame
func _initialize() -> void: call_deferred("run")
func shot(bridge, target: Dictionary, damage := 1.0) -> void:
	var b = Bullet.instantiate()
	b.damage=damage
	bridge.game.add_child(b)
	bridge._adopt_rounds()
	var entry: Dictionary = bridge.rounds[b.get_instance_id()]
	entry.p=target.center-Vector3(0,0,5)
	entry.v=Vector3(0,0,600)
	bridge._step_rounds(1.0/60)
func run() -> void:
	root.size=Vector2i(3840,2160)
	var buses:=AudioServer.bus_count
	var s=Scene.instantiate()
	s.save_records=false
	s.sound_enabled=false
	root.add_child(s)
	await frames(4)
	var a=s.spatial
	var p=s.game.get_node("Player")
	var wave=s.game.get_node("WaveSpawner")
	check("title pauses encounter, not tree",s.session.paused and not paused)
	check("test invincible, no damage multiplier",s.session.practice_invincible and not p._god_mode)
	check("old health and speed unchanged",p.max_hearts==5 and p.last_stand and p.speed==1500)
	check("original main and side cadence",p.main_fire_rate==0.17 and p.side_fire_rate==0.11)
	check("same first-range movement and camera classes",a.player is CombatPlayer3D and a.chase is CombatCamera3D)
	check("first range radius72, FOV65, chase26",a.player.orbit_radius==72 and a.chase.fov==65 and a.chase.back_distance==26)
	check("world conversion remains50pixels per metre",a.player.lateral_speed==30 and a.player.vertical_speed==30)
	check("old background no longer loaded by view",s.view.ground_surface==null and s.view.landscape.name=="RedDesertAirspace")
	check("background contains real depth geometry",s.view.landscape.get_child_count()==39)
	var point=s.view.pixel_world(Vector2(2000,700))
	a.player._move(Vector3(12,0,0));a.chase.snap()
	check("camera motion cannot move world enemies",s.view.pixel_world(Vector2(2000,700)).is_equal_approx(point))
	a.player.reset(Vector3(0,17,-2));a.chase.snap()
	s._start()
	a.drive_externally=true
	await frames(20)
	check("no automatic fire without trigger",s.session.get_nodes_in_group("bullet").is_empty())
	var before: Vector3=a.player.position
	for i in range(60): a.move_player(1.0/60,Vector2.RIGHT)
	check("right follows arc, changes X and Z",a.player.position.x<before.x and a.player.position.z>before.z)
	check("arc radius constant",abs(Vector2(a.player.position.x,a.player.position.z-70).length()-72)<0.001)
	var xz:=Vector2(a.player.position.x,a.player.position.z)
	# Let lateral motion settle before the independent vertical check.
	for i in range(40): a.move_player(1.0/60,Vector2.ZERO)
	xz=Vector2(a.player.position.x,a.player.position.z)
	var y: float=a.player.position.y
	for i in range(10): a.move_player(1.0/60,Vector2.UP)
	check("up changes altitude, not forward distance",a.player.position.y>y and Vector2(a.player.position.x,a.player.position.z).distance_to(xz)<0.001)
	a.player._move(Vector3(10000,10000,0))
	check("no rear360 orbit",a.player.orbit_angle<PI*0.5 and a.player.position.z<70)
	check("height clamped",a.player.position.y<=a.player.max_altitude()+0.001)
	a.player.reset(Vector3(0,17,-2));a.chase.snap();a.intent=Vector3.LEFT;a.start_dash()
	check("first-range directional dash starts",a.player.dash.active() and a.player.dash.charges==0)
	a.player.step(0.1,Vector3.ZERO,false)
	check("dash invulnerability window",a.player.dash.invulnerable())
	var pose: Vector3=a.player.position
	s.set_encounter_paused(true)
	var elapsed: float=a.player.dash.elapsed
	await frames(40)
	check("pause freezes dash and movement",a.player.position==pose and a.player.dash.elapsed==elapsed)
	check("pause leaves global time and tree alone",Engine.time_scale==1 and not paused)
	s.set_encounter_paused(false)
	a.player.reset(Vector3(0,17,-2));a.chase.snap()
	await frames(300)
	var dust=s.session.get_nodes_in_group("enemy").filter(func(e):return e.has_method("can_dive"))
	check("original first wave5 after delay5",dust.size()==5 and wave.spawn_delay==5 and wave.dive_interval==5)
	check("original Dust50HP,1500 bullet speed",dust.size()==5 and dust[0]._hp==50 and dust[0].bullet_speed==1500)
	a._update_targets()
	check("3D target shapes exist for five enemies",a.targets.size()==5)
	var target: Dictionary=a.targets[0]
	var hp: float=target.owner._hp
	shot(a,target)
	check("swept3D shot calls original damage",target.owner._hp==hp-1)
	var miss=a._target_hit(target.center+Vector3(0,20,-5),target.center+Vector3(0,20,5),target,0.2)
	check("shot above enemy does not hit hidden2D shape",miss<0)
	p._invincible=0;s.session.practice_invincible=false
	a.player.dash.reset();a._hit_player(a.player.position+Vector3(0,0,10))
	check("normal damage uses original heart and100 penalty",p._hearts==4 and s.game.get_node("HUD").get_score()==-100)
	s.session.practice_invincible=true;p._invincible=0;a._hit_player(a.player.position+Vector3(0,0,10))
	check("practice prevents HP and score loss",p._hearts==4 and s.game.get_node("HUD").get_score()==-100)
	a.external_trigger=false;a.wants_fire();a.external_trigger=true
	a.external_cursor=a.chase.unproject_position(target.center)
	await frames(60)
	check("held mouse fires main/side real rounds",a.rounds.values().any(func(r):return not r.hostile))
	check("legacy bullets have no2D collision",s.session.get_nodes_in_group("bullet").all(func(b):return b.collision_layer==0 and b.collision_mask==0))
	a.external_trigger=false
	wave.jump_to_wave(2)
	await frames(70)
	check("original second wave3 Reapers and1 saw",s.session.get_nodes_in_group("side_reaper").size()==3 and s.session.get_nodes_in_group("enemy").size()==4)
	await frames(350)
	check("wave2 bridge survives beams and saw cycles",is_instance_valid(a.player))
	wave.jump_to_wave(3)
	await frames(300)
	var boss=s.session.get_first_node_in_group("boss")
	check("boss original50 body50turret200core",boss.max_hp==50 and boss.turret_hp==50 and boss.core_hp==200)
	check("boss original ring and burst timing",boss.ring_interval==1 and boss.ring_count==10 and boss.mg_rate==0.09 and boss.mg_burst==6)
	a._update_targets()
	check("boss4component shapes plus body",a.targets.size()==5)
	var body=a.targets.filter(func(t):return t.kind=="body")[0]
	var bullet=Bullet.instantiate();s.game.add_child(bullet)
	a._damage_target(body,bullet);bullet.queue_free()
	check("body shield blocks before turrets",boss._hp==50)
	for i in range(4):
		a._update_targets()
		var ts=a.targets.filter(func(t):return t.kind=="turret" and not t.entry.dead)
		if not ts.is_empty():
			# Aim vertically into its rendered extruded polygon; avoids other hull surfaces.
			var t: Dictionary=ts[0]
			var b=Bullet.instantiate();b.damage=50;s.game.add_child(b);a._adopt_rounds()
			var r: Dictionary=a.rounds[b.get_instance_id()];r.p=t.center+Vector3(0,5,0);r.v=Vector3(0,-600,0)
			a._step_rounds(1.0/60)
		await frames(1)
	check("actual3D hits advance all turrets to core",boss._turrets_alive==0 and boss._stage=="core")
	a._update_targets()
	var cores=a.targets.filter(func(t):return t.kind=="core")
	if not cores.is_empty(): shot(a,cores[0],200)
	await frames(2)
	check("core loss opens body and stops ring/laser",boss._body_vulnerable and not boss.ring_attack and not boss.laser_attack)
	a._update_targets()
	body=a.targets.filter(func(t):return t.kind=="body")[0]
	shot(a,body,50)
	await frames(460)
	check("boss kill produces original victory result",not s.last_result.is_empty() and s.last_result.outcome=="victory")
	check("diagnostic never accepted as normal record",s.last_result.get("diagnostic",false))
	s.restart_encounter()
	await frames(5)
	check("restart resets rounds and title",s.spatial.rounds.is_empty() and s.session.paused and not s.started)
	check("restart retains one spatial player",s.get_children().filter(func(n):return n.get_script()==preload("res://战斗/传统弹幕/classic_arc_bridge.gd")).size()==1)
	s.queue_free();await frames(6)
	check("audio buses cleaned",AudioServer.bus_count==buses)
	var embedded=Scene.instantiate();embedded.embedded=true;embedded.save_records=false;embedded.sound_enabled=false
	embedded.begin_encounter({"mission_id":"arc"});root.add_child(embedded);await frames(3)
	check("embedded defaults normal damage",not embedded.session.practice_invincible and embedded.started)
	embedded.request_return()
	check("return abort remains local and one result",embedded.last_result.outcome=="aborted" and embedded.return_emitted and not paused)
	embedded.queue_free();await frames(8);OS.delay_msec(250);await frames(3)
	var f=FileAccess.open("res://../arc_checks.json",FileAccess.WRITE);f.store_string(JSON.stringify(checks,"\t"));f.close()
	var failures=checks.filter(func(c):return not c.pass)
	print("CHECKS ",checks.size()," FAILED ",failures.size())
	quit(0 if failures.is_empty() else 1)
