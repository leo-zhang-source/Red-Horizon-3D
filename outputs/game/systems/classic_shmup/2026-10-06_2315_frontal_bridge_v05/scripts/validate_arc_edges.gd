extends SceneTree
var checks: Array=[]
func check(label: String, ok: bool) -> void: checks.append({"label":label,"pass":ok});print("PASS " if ok else "FAIL ",label)
func frames(n: int) -> void:
	for i in range(n): await process_frame
func key(scene, code: Key) -> void:
	var event:=InputEventKey.new();event.keycode=code;event.pressed=true
	scene.legacy_viewport.push_input(event)
func _initialize() -> void: call_deferred("run")
func run() -> void:
	root.size=Vector2i(1920,1080)
	var s=load("res://场景/传统弹幕测试/classic_shmup_test.tscn").instantiate()
	s.production_aircraft=false;s.save_records=false;s.sound_enabled=false
	root.add_child(s);await frames(4)
	var a=s.spatial
	var p=s.game.get_node("Player")
	check("authored logic plane stays3840x2160",s.game.get_viewport_rect().size==Vector2(3840,2160))
	check("BGM remains Music, looping,-21.4dB",s.game.get_node("BGM").bus==s.session.audio_bus("Music") and s.game.get_node("BGM").stream.loop and absf(s.game.get_node("BGM").volume_db+21.4)<0.001)
	check("main audio remains SFX",p.get_node("MainSound").bus==s.session.audio_bus("SFX"))
	key(s,KEY_SPACE);await frames(3)
	check("Space starts without dash",s.started and not s.session.paused and a.player.dash.uses==0)
	key(s,KEY_ESCAPE);await frames(3)
	check("Esc opens legacy local pause",s.session.paused and not paused)
	key(s,KEY_SPACE);await frames(3)
	check("Space resumes without accidental dash",not s.session.paused and a.player.dash.uses==0)
	Input.action_press("ui_right");await frames(20)
	var before: Vector3=a.player.position
	key(s,KEY_SPACE);await frames(5)
	check("movement plus Space starts first-style dash",a.player.dash.uses==1 and a.player.position.x<before.x)
	Input.action_release("ui_right")
	await frames(120)
	check("dash recharges exactly one charge",a.player.dash.charges==1 and not a.player.dash.active())
	a.player.reset(Vector3(0,17,-2));a.chase.snap()
	var sp=s.game.get_node("WaveSpawner")
	sp.jump_to_wave(2);await frames(40)
	var enemy=s.session.get_first_node_in_group("side_reaper")
	enemy.set_physics_process(false)
	enemy.global_position=Vector2(1920,550)
	enemy._phase="aiming";enemy._aim_line.visible=true;enemy._laser.visible=false
	a._update_beams()
	enemy._phase="locked";a._update_beams()
	var lock: Vector3=enemy.get_meta("arc_lock")
	a.player._move(Vector3(0,10,0));a._update_beams()
	check("Reaper3D lock freezes height and position",enemy.get_meta("arc_lock")==lock)
	enemy._phase="firing";enemy._aim_line.visible=false;enemy._laser.visible=true
	s.session.practice_invincible=false;p._invincible=0
	var hearts: int=p._hearts
	a._update_beams()
	check("moving vertically escapes locked laser",p._hearts==hearts)
	a.player.reset(Vector3(0,17,-2));p._invincible=0;a._update_beams()
	check("locked beam3D line hits core",p._hearts==hearts-1)
	s.session.practice_invincible=true
	sp.jump_to_wave(3);await frames(280)
	var boss=s.session.get_first_node_in_group("boss")
	for entry in boss._turrets: boss._destroy_turret(entry)
	await frames(245)
	check("boss laser real timer reaches sweep",boss._laser_phase=="sweep" and boss._laser_beam.visible)
	check("active rendered beam and test share segment",a.beams.any(func(b):return b.active) and s.view.beam_nodes.any(func(n):return n.visible))
	var t: float=boss._laser_t
	s.set_encounter_paused(true);await frames(30)
	check("pause freezes original boss laser",boss._laser_t==t)
	var world_before: Vector3=s.view.pixel_world(Vector2(1920,550))
	root.size=Vector2i(1440,1000);await frames(6)
	check("resize scales UI viewport",s.legacy_viewport.size==Vector2i(1440,1000))
	check("resize leaves3D positions and simulation bounds stable",s.game.get_viewport_rect().size==Vector2(3840,2160) and s.view.pixel_world(Vector2(1920,550))==world_before)
	var event:=InputEventKey.new();event.keycode=KEY_R;event.pressed=true
	root.push_input(event);await frames(5)
	check("R resets even from pause through input",not s.started and s.session.paused and s.spatial.player.dash.uses==0)
	var click:=InputEventMouseButton.new();click.button_index=MOUSE_BUTTON_LEFT;click.pressed=true
	Input.parse_input_event(click);await frames(2)
	check("mouse starts and latches fire",s.started and s.spatial.trigger_latched)
	s.spatial.drive_externally=true;s.spatial.external_trigger=true
	await frames(5)
	check("start click cannot fire until released",s.session.get_nodes_in_group("bullet").is_empty())
	s.spatial.external_trigger=false;await frames(2);s.spatial.external_trigger=true
	await frames(3)
	check("release then press allows fire",not s.session.get_nodes_in_group("bullet").is_empty())
	s.set_encounter_paused(true);await frames(2);s.set_encounter_paused(false)
	await frames(3)
	check("resume requires new trigger release",s.spatial.trigger_latched)
	click.pressed=false;Input.parse_input_event(click)
	s.queue_free();await frames(6);OS.delay_msec(250);await frames(3)
	var f=FileAccess.open("res://../arc_edge_checks.json",FileAccess.WRITE);f.store_string(JSON.stringify(checks,"\t"));f.close()
	var failures=checks.filter(func(c):return not c.pass);print("CHECKS ",checks.size()," FAILED ",failures.size());quit(0 if failures.is_empty() else 1)
