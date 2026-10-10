extends SceneTree
func _initialize() -> void: call_deferred("run")
func run() -> void:
	var intro: Node = load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate();root.add_child(intro)
	var p: HangarGroundPlayer3D = intro.ground_player
	p.position = Vector3(-5.99,1.67,-1.91)
	for i in 30: await physics_frame
	p.camera.look_at(p.camera.global_position+Vector3.RIGHT,Vector3.UP)
	print("POSITION ",p.position," EYE ",p.camera.global_position," OVERLAP ",intro.boarding_area.overlaps_body(p)," FLOOR ",p.is_on_floor()," DIST ",p.camera.global_position.distance_to(intro.boarding_area.target_point))
	for dz in [-0.2,-0.1,0.0,0.1,0.2]:
		for dy in [-0.1,0.0,0.1]:
			var target: Vector3 = intro.boarding_area.target_point + Vector3(0.2,dy,dz)
			var ray := PhysicsRayQueryParameters3D.create(p.camera.global_position,target,3,[p.get_rid()])
			print("PROBE ",dz," ",dy," ",intro.get_world_3d().direct_space_state.intersect_ray(ray))
	print("HIT ",intro.boarding_area._hit())
	intro.free();quit()
