extends SceneTree
var checks: Array = []
func check(label: String, ok: bool) -> void:
	checks.append({"label":label,"pass":ok});print("PASS " if ok else "FAIL ",label)
func frames(n: int) -> void:
	for i in range(n):await process_frame
func key(scene, code: Key) -> void:
	var event:=InputEventKey.new();event.keycode=code;event.pressed=true
	scene.legacy_viewport.push_input(event)
func _initialize() -> void:call_deferred("run")
func run() -> void:
	root.size=Vector2i(3840,2160)
	var scene=load("res://场景/传统弹幕测试/classic_shmup_test.tscn").instantiate()
	scene.production_aircraft=false;scene.save_records=false;scene.sound_enabled=false
	root.add_child(scene);await frames(3)
	var p=scene.game.get_node("Player")
	var hud=scene.game.get_node("HUD")
	check("BGM remains on Music",scene.game.get_node("BGM").bus==scene.session.audio_bus("Music"))
	check("main shot retains authored SFX routing",p.get_node("MainSound").bus==scene.session.audio_bus("SFX"))
	check("original BGM loop and -21.4 dB",scene.game.get_node("BGM").stream.loop and absf(scene.game.get_node("BGM").volume_db+21.4)<0.001)
	key(scene,KEY_SPACE);await frames(3)
	check("space starts through real viewport input",scene.started and not scene.session.paused and not p._dodging)
	key(scene,KEY_ESCAPE);await frames(3)
	check("escape opens original pause menu",scene.session.paused and scene.game.get_node("PauseMenu").visible)
	key(scene,KEY_SPACE);await frames(3)
	check("space resumes without rolling",not scene.session.paused and not p._dodging)
	key(scene,KEY_SPACE);await frames(2)
	check("space then rolls with original cooldown",p._dodging and p._dodge_cd>1.9 and p._invincible>0.5)
	await frames(40)
	check("authored roll animation completes",not p._dodging and p._dodge_cd>1.0)
	p.set_god_mode(true);p.set_god_mode(false)
	check("practice infinity label survives cheat off",hud._infinite and scene.session.diagnostic and not p._god_mode)
	var before: Vector2=p.position
	var tick0:=Engine.get_physics_frames()
	Input.action_press("ui_right");await frames(12);Input.action_release("ui_right")
	check("movement exactly1500 pixels per second",absf(p.position.x-before.x-float(Engine.get_physics_frames()-tick0)*25.0)<0.01)
	var sp=scene.game.get_node("WaveSpawner")
	sp.jump_to_wave(1);await frames(2)
	var dust=sp._enemies[0]
	dust.set_physics_process(false)
	dust.position=Vector2(500,500)
	await frames(1)
	var before_hp: float=dust._hp
	var bullet=load("res://战斗/传统弹幕/legacy/玩家/bullet.tscn").instantiate()
	bullet.position=dust.global_position;bullet.speed=0
	scene.game.add_child(bullet)
	await frames(4)
	check("real Area2D collision subtracts one HP",dust._hp==before_hp-1)
	check("hit bullet is actually consumed",not is_instance_valid(bullet))
	sp.jump_to_wave(3);await frames(3)
	var boss=scene.session.get_first_node_in_group("boss")
	boss.position=Vector2(1920,550);boss._entered=true
	p.set_physics_process(false)
	for b in scene.session.get_nodes_in_group("bullet"):b.queue_free()
	for t in boss._turrets:boss._destroy_turret(t)
	await frames(240)
	check("core phase reaches real sweeping laser",boss._laser_phase=="sweep" and boss._laser_beam.visible)
	check("3D beam displays source laser",scene.view.beam_nodes.any(func(n):return n.visible))
	var laser_t: float=boss._laser_t
	scene.set_encounter_paused(true);await frames(30)
	check("pause freezes actual boss attack timer",boss._laser_t==laser_t)
	scene.set_encounter_paused(false)
	boss._destroy_core()
	await frames(2)
	check("body phase hides live laser",not boss._laser_beam.visible and not boss.laser_attack)
	boss._die();await frames(430)
	check("victory interface visible",scene.game.get_node("Victory").visible)
	await frames(330)
	check("complete result animation reaches replay prompt",scene.game.get_node("Victory")._hint_blink)
	var result: Dictionary=scene.get_encounter_result();result["score"]=-999
	check("host result is copied",scene.get_encounter_result().score!=-999)
	scene.pending_start=false;scene.restart_encounter();await frames(4)
	check("restart clears frame samples",scene.frame_ms.is_empty() and not scene.started)
	root.size=Vector2i(1920,1200);await frames(5)
	check("viewport follows resize without fixed4K assumptions",scene.legacy_viewport.size==Vector2i(1920,1200))
	check("new viewport corner keeps exact projection",scene.view.camera.unproject_position(scene.view.pixel_world(Vector2(1900,1180))).distance_to(Vector2(1900,1180))<0.01)
	scene.queue_free();await frames(5);OS.delay_msec(250);await frames(3)
	var file=FileAccess.open("res://../edge_checks.json",FileAccess.WRITE);file.store_string(JSON.stringify(checks,"\t"));file.close()
	var fail=checks.filter(func(c):return not c.pass)
	print("CHECKS ",checks.size()," FAILED ",fail.size());quit(0 if fail.is_empty() else 1)
