extends SceneTree
var checks: Array=[]
func check(label: String, ok: bool) -> void: checks.append({"label":label,"pass":ok});print("PASS " if ok else "FAIL ",label)
func frames(n: int) -> void:
	for i in range(n): await process_frame
func _initialize() -> void: call_deferred("run")
func run() -> void:
	root.size=Vector2i(1920,1080)
	var s=load("res://场景/传统弹幕测试/classic_shmup_test.tscn").instantiate()
	s.save_records=false;s.sound_enabled=false
	root.add_child(s);await frames(3);s._start()
	await frames(380)
	var a=s.spatial
	var sp=s.game.get_node("WaveSpawner")
	var enemy=sp._enemies[2]
	enemy.set_physics_process(false)
	var before_hp: float=enemy._hp
	a._update_targets()
	var target=a.targets.filter(func(t):return t.owner==enemy)[0]
	a.drive_externally=true;a.external_cursor=a.chase.unproject_position(target.center)
	a.external_trigger=false;await frames(2);a.external_trigger=true
	await frames(110)
	check("real held-trigger rounds travel from muzzles and hit",enemy._hp<before_hp and a.shots_hit>0)
	check("each natural hit retains one damage",fmod(before_hp-enemy._hp,1.0)==0 and not s.game.get_node("Player")._god_mode)
	check("enemy and player are in front of live camera",not a.chase.is_position_behind(target.center) and not a.chase.is_position_behind(a.player.core_position()))
	var screen: Vector2=a.chase.unproject_position(target.center)
	check("central enemy visible in actual window",Rect2(Vector2.ZERO,Vector2(root.size)).has_point(screen))
	var player_screen: Vector2=a.chase.unproject_position(a.player.core_position())
	check("player core visible in actual window",Rect2(Vector2.ZERO,Vector2(root.size)).has_point(player_screen))
	a.external_trigger=false
	var hp: float=enemy._hp
	await frames(180)
	var settled_hp: float=enemy._hp
	await frames(60)
	check("release stops new fire after travelling rounds clear",enemy._hp==settled_hp and settled_hp<=hp)
	var c: Vector3=a.player.orbit_center
	for side in [-1,1]:
		a.player._move(Vector3(side*10000,0,0));a.chase.snap()
		var projected: Vector2 =a.chase.unproject_position(c)
		check("enemy centre visible at arc end"+str(side),Rect2(Vector2.ZERO,Vector2(root.size)).has_point(projected) and not a.chase.is_position_behind(c))
	s.queue_free();await frames(6);OS.delay_msec(250);await frames(3)
	var f=FileAccess.open("res://../live_fire_checks.json",FileAccess.WRITE);f.store_string(JSON.stringify(checks,"\t"));f.close()
	var failures=checks.filter(func(c):return not c.pass);print("CHECKS ",checks.size()," FAILED ",failures.size());quit(0 if failures.is_empty() else 1)
