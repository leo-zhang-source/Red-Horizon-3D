extends SceneTree
const Scene = preload("res://场景/传统弹幕测试/classic_shmup_test.tscn")
const Model = preload("res://战斗/传统弹幕/classic_model.gd")
var checks: Array[Dictionary] = []
func check(label: String, value: bool) -> void:
	checks.append({"name": label, "pass": value})
	print(("PASS " if value else "FAIL ") + label)
func _initialize() -> void: call_deferred("run")
func run() -> void:
	var scene = Scene.instantiate()
	scene.sound_enabled = false
	scene.save_records = false
	root.add_child(scene)
	current_scene = scene
	scene.set_process(false)
	scene.set_physics_process(false)
	await process_frame
	check("standalone defaults to invincible", scene.model.test_invincible)
	check("invincible run marked diagnostic", scene.model.diagnostic)
	check("ready screen says invincible", "无敌测试已开启" in scene.hud.body.text)
	scene._accept()
	for i in range(500): scene.model.damage(scene.model.player + Vector2.RIGHT)
	check("500 contacts cannot damage or defeat", scene.model.hp == 6 and scene.model.damage_taken == 0 and scene.model.state == "fight")
	scene.model.step(0.02, Vector2.ZERO)
	scene._refresh(0.02)
	check("HUD labels infinite test", "无敌测试 ∞" in scene.hud.stats.text)
	scene.restart_encounter()
	check("restart preserves test invincibility", scene.model.test_invincible)
	scene.begin_encounter({"seed": 17})
	check("standalone begin preserves default", scene.model.test_invincible)
	scene.model.score = 999999
	scene.model.finish("victory")
	scene._drain_events()
	check("invincible result explicitly tagged", scene.last_result.test_invincible and scene.last_result.diagnostic)
	check("invincible victory cannot write best", scene.best == 0)
	scene.begin_encounter({"test_invincible": false})
	scene.model.damage(scene.model.player)
	check("explicit normal mode restores damage", scene.model.hp == 5 and not scene.model.test_invincible)
	scene.embedded = true
	scene.begin_encounter({})
	check("formal embedding defaults to normal", not scene.model.test_invincible and not scene.model.diagnostic)
	scene.begin_encounter({"test_invincible": true})
	check("host can explicitly request invincible", scene.model.test_invincible and scene.model.diagnostic)
	check("perspective camera", scene.view.camera.projection == Camera3D.PROJECTION_PERSPECTIVE)
	check("moderate camera inclination", is_equal_approx(scene.view.camera_pitch, 50.0))
	check("camera pulled away from chase", scene.view.camera.position.distance_to(scene.view.camera_focus) >= 66)
	var camera_data: Array[Dictionary] = []
	for size in [Vector2i(1280,720),Vector2i(1920,1080),Vector2i(1440,900),Vector2i(800,600)]:
		root.size = size
		scene.view.resize_camera()
		var fits := true
		for x in [-38.4,38.4]:
			for z in [-21.6,21.6]:
				for height in [0.0,8.0]:
					var p: Vector2 = scene.view.camera.unproject_position(Vector3(x,height,z))
					if p.x < 0 or p.y < 0 or p.x > size.x or p.y > size.y: fits = false
		check("perspective corners and hull tops fit %s" % size, fits)
		camera_data.append({"size":str(size),"position":str(scene.view.camera.position),"fov":scene.view.camera.fov})
	var near_a: Vector2 = scene.view.camera.unproject_position(Vector3(-1,3.8,12))
	var near_b: Vector2 = scene.view.camera.unproject_position(Vector3(1,3.8,12))
	var far_a: Vector2 = scene.view.camera.unproject_position(Vector3(-1,3.8,-12))
	var far_b: Vector2 = scene.view.camera.unproject_position(Vector3(1,3.8,-12))
	check("perspective shows measurable near/far size", near_a.distance_to(near_b) > far_a.distance_to(far_b) * 1.1)
	var body: Vector2 = scene.view.camera.unproject_position(Vector3(0,3.8,0))
	var roof: Vector2 = scene.view.camera.unproject_position(Vector3(0,6.0,0))
	check("raised details have screen separation", body.distance_to(roof) > 5)
	scene.model.spawn_wave(1)
	scene.model.step(0.01,Vector2.ZERO)
	scene._refresh(0)
	var actor: Node3D = scene.view.actors.values()[0]
	var cylinder_count := 0
	for n in actor.get_children():
		if n is MeshInstance3D and n.mesh is CylinderMesh: cylinder_count += 1
	check("enemy has four volumetric engine/nozzle parts", cylinder_count == 4)
	var batch_material: StandardMaterial3D
	for n in scene.view.get_children():
		if n is MultiMeshInstance3D and n.multimesh == scene.view.bullet_mesh: batch_material = n.material_override
	check("bullet shells receive directional lighting", batch_material != null and batch_material.shading_mode == BaseMaterial3D.SHADING_MODE_PER_PIXEL)
	check("separate bright bullet tips share live count", scene.view.bullet_tips.visible_instance_count == scene.model.bullets.size())
	# Headless Dummy rendering returns a zero MultiMesh transform; inspect the actual
	# CPU transform passed by the drawing code, not unsupported GPU readback.
	check("CPU bullet and core share gameplay plane", is_equal_approx(scene.view.bullet_transform(scene.model.bullets[0]).origin.y, scene.view.core_marker.position.y))
	check("production aircraft loaded", scene.view.player_node.find_child("Aircraft_Root_Gameplay",true,false) != null)
	scene.queue_free()
	await process_frame
	var result := {"checks":checks,"all_pass":checks.all(func(c):return c.pass),"camera":camera_data,"visual_acceptance":false}
	var file := FileAccess.open("res://../../data/depth_checks.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(result,"\t"))
	file.close()
	quit(0 if result.all_pass else 1)
