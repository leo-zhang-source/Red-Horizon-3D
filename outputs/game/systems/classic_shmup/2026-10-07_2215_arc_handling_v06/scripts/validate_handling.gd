extends SceneTree
var checks: Array=[]
var measurements: Dictionary={}
func check(label: String, ok: bool) -> void:
	checks.append({"label":label,"pass":ok});print("PASS " if ok else "FAIL ",label)
func frames(n: int) -> void:
	for i in range(n): await process_frame
func duration(p: CombatPlayer3D, initial: float, wanted: float) -> float:
	p.reset(Vector3(0,17,-2));p.velocity.x=initial
	var t:=0.0
	while absf(p.velocity.x-wanted)>0.001 and t<2:
		p.step(1.0/120.0,Vector3(signf(wanted),0,0),false);t+=1.0/120.0
	return t
func _initialize() -> void: call_deferred("run")
func run() -> void:
	root.size=Vector2i(1920,1080)
	var s=load("res://场景/传统弹幕测试/classic_shmup_test.tscn").instantiate()
	s.production_aircraft=false;s.save_records=false;s.sound_enabled=false
	root.add_child(s);await frames(3);s._start()
	var a=s.spatial
	var source=s.game.get_node("Player")
	source.set_physics_process(false)
	var baseline:=CombatPlayer3D.new();root.add_child(baseline)
	baseline.orbit_center=Vector3(0,21,70);baseline.orbit_radius=72
	baseline.lateral_speed=30;baseline.vertical_speed=30
	baseline.configure(a.space,null)
	for item in [["start",0.0,30.0],["stop",30.0,0.0],["reverse",30.0,-30.0]]:
		var old:=duration(baseline,item[1],item[2]);var now:=duration(a.player,item[1],item[2])
		measurements[item[0]]={"v05_seconds":old,"v06_seconds":now}
		check(item[0]+" responds faster than unchanged first-range defaults",now<old*0.55)
	check("top speed remains30 on both axes",a.player.lateral_speed==30 and a.player.vertical_speed==30)
	check("dash mechanics unchanged",a.player.dash.distance==5.5 and a.player.dash.duration==0.32 and a.player.dash.recharge_time==1.6 and a.player.dash.invuln_start==0.03 and a.player.dash.invuln_end==0.26)
	a.player.reset(Vector3(0,17,-2));a.chase.snap()
	var old_cam:=CombatCamera3D.new();root.add_child(old_cam);old_cam.configure(a.player,a.player.core_position());old_cam.current=false;a.chase.current=true
	a.player._move(Vector3(10,0,0));old_cam.step(1.0/60);a.chase.step(1.0/60)
	check("camera closes movement lag faster",a.chase.focus.distance_to(a.player.core_position())<old_cam.focus.distance_to(a.player.core_position()))
	check("camera distance and FOV unchanged",a.chase.back_distance==26 and a.chase.fov==65)
	a.player.reset(Vector3(0,17,-2));a.chase.snap()
	for i in range(90): a.move_player(1.0/60,Vector2(1,-1).normalized())
	check("arc radius remains72",absf(Vector2(a.player.position.x,a.player.position.z-70).length()-72)<0.001)
	check("diagonal speed does not exceed30",a.player.velocity.length()<=30.001)
	a.player._move(Vector3(10000,10000,0))
	check("no rear orbit and no upper bound escape",a.player.orbit_angle<PI*0.5 and a.player.position.z<70 and a.player.position.y<=a.player.max_altitude()+0.001)
	a.player.reset(Vector3(0,17,-2));a.chase.snap();a.targets.clear()
	var over_limit:=false
	for point in [Vector2(5,5),Vector2(1915,5),Vector2(5,1075),Vector2(1915,1075),Vector2(960,540)]:
		a._update_aim(point)
		var origin: Vector3=a.player.core_position()+a.player.forward_direction()*5.2
		var direction: Vector3=a._shot_direction(origin)
		check("exact cursor projection "+str(point),a.chase.unproject_position(a.aim_point).distance_to(point)<0.01)
		check("unclamped muzzle direction "+str(point),direction.dot(origin.direction_to(a.aim_point))>0.999999)
		if direction.angle_to(a.player.forward_direction())>deg_to_rad(28):over_limit=true
	check("shots beyond former28-degree limit accepted",over_limit)
	var center:=Vector3(0,21,70)
	a.targets.append({"center":center,"radius":1.0,"attackable":true})
	var center_screen: Vector2=a.chase.unproject_position(center)
	var nearby:=center_screen+Vector2(40,0)
	a._update_aim(nearby)
	check("nearby target does not snap cursor",a.chase.unproject_position(a.aim_point).distance_to(nearby)<0.01 and a.aim_point.distance_to(center)>1)
	a._update_aim(center_screen)
	check("direct target aims at ray surface, not centre",absf(a.aim_point.distance_to(center)-1)<0.01)
	a.targets.clear()
	a.player.reset(Vector3(0,17,-2));a.intent=Vector3.ZERO
	Input.action_press("ui_right");a.start_dash();Input.action_release("ui_right")
	check("direction plus Space works without previous-frame intent",a.player.dash.uses==1 and a.player.dash.direction.x<0)
	a.player.dash.reset();a.intent=Vector3.ZERO;a.start_dash()
	check("brief direction buffer spends no idle charge",a.dash_buffer_left>0 and a.player.dash.charges==1)
	a.move_player(1.0/60,Vector2.UP)
	check("direction within80ms starts dash",a.player.dash.uses==1 and a.player.dash.direction.y>0)
	a.player.dash.reset();a.start_dash();s.set_encounter_paused(true);await frames(3)
	check("pause cancels buffered dash",a.dash_buffer_left==0 and a.player.dash.uses==0)
	s.set_encounter_paused(false);await frames(2)
	check("resume does not spend dash",a.player.dash.uses==0)
	baseline.queue_free();old_cam.queue_free();s.queue_free();await frames(6);OS.delay_msec(250);await frames(3)
	var f=FileAccess.open("res://../handling_checks.json",FileAccess.WRITE);f.store_string(JSON.stringify(checks,"\t"));f.close()
	f=FileAccess.open("res://../handling_measurements.json",FileAccess.WRITE);f.store_string(JSON.stringify(measurements,"\t"));f.close()
	var fail=checks.filter(func(c):return not c.pass);print("CHECKS ",checks.size()," FAILED ",fail.size());quit(0 if fail.is_empty() else 1)
