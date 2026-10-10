extends SceneTree
const BASE := "res://场景/机库开场3D/"
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var model: Node = load(BASE + "art/Red_Horizon_ARES07_v11_gameplay.glb").instantiate()
	root.add_child(model)
	var refs: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(BASE + "data/v11_reference.json"))
	DirAccess.make_dir_recursive_absolute(BASE + "data/collisions_v11")
	var counts := {}
	var omitted: Array[String] = []
	var aircraft_vertices := PackedVector3Array()
	for group_name in ["Hangar_Static_Root", "Aircraft_Root_Gameplay", "ChargingCable_Root", "WheelChocks_Root", "Robot_Service_Root", "Maintenance_Root"]:
		var group := model.find_child(group_name, true, false) as Node3D
		var faces := PackedVector3Array()
		for node in group.find_children("*", "MeshInstance3D", true, false):
			var mi := node as MeshInstance3D
			var source: String = mi.get_meta("extras", {}).get("source_object_name", str(mi.name))
			if source in ["MaintenancePlatform_Access_TreadModule", "MaintenancePlatform_Access_YellowNosing"]:
				omitted.append(source)
				continue
			var box: Dictionary = refs.expected_bounds_blender.get(source, {})
			# Floor paint and tiny coplanar labels are not physical barriers.
			if not box.is_empty() and float(box.max[2]) - float(box.min[2]) < 0.004:
				omitted.append(source)
				continue
			var xf := group.global_transform.affine_inverse() * mi.global_transform
			for vertex in mi.mesh.get_faces():
				faces.append(xf * vertex)
			if group_name == "Aircraft_Root_Gameplay":
				for surface in mi.mesh.get_surface_count():
					for vertex in mi.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
						aircraft_vertices.append(mi.global_transform * vertex)
		var shape := ConcavePolygonShape3D.new()
		shape.set_faces(faces)
		var error := ResourceSaver.save(shape, BASE + "data/collisions_v11/" + group_name + ".res", ResourceSaver.FLAG_COMPRESS)
		assert(error == OK)
		counts[group_name] = faces.size() / 3
	# Pick a reachable wing point from the actual imported vertices, not the cockpit origin.
	var deck: Dictionary = refs.deck_bounds_blender
	var x: float = deck.max[0] - 0.34
	var top: float = deck.max[2]
	var best_distance := INF
	var standing := Vector3.ZERO
	var target := Vector3.ZERO
	for vertex in aircraft_vertices:
		var z := clampf(vertex.z, -float(deck.max[1]) + 0.65, -float(deck.min[1]) - 0.65)
		var feet := Vector3(x, top, z)
		var eye := feet + Vector3(0, 1.62, 0)
		var distance := eye.distance_to(vertex)
		if distance < best_distance:
			best_distance = distance
			standing = feet
			target = vertex
	var stairs: Dictionary = refs.stair_bounds_blender
	var report := {"collision_triangles":counts,"omitted_collision_meshes":omitted,"boarding_standing_point":[standing.x,standing.y,standing.z],"boarding_target":[target.x,target.y,target.z],"target_eye_distance_m":best_distance,"ramp":{"x_min":stairs.min[0],"x_max":stairs.max[0],"z_bottom":-float(stairs.min[1]) + 0.22,"z_top":-float(stairs.max[1]) - 0.05,"height":top},"spawn":[(float(stairs.min[0])+float(stairs.max[0]))/2.0,0.08,-float(stairs.min[1])+1.0]}
	FileAccess.open(BASE + "data/stage2_layout_v11.json", FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
	print("GROUND_COLLISION_BAKE=",JSON.stringify(report))
	model.free()
	quit()
