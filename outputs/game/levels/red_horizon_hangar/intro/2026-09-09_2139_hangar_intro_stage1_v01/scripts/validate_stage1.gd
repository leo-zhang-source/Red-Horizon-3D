extends SceneTree
var failures: Array[String] = []
var checks := 0
func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures.append(message)
		push_error(message)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var packed := load("res://场景/机库开场3D/hangar_intro_3d.tscn") as PackedScene
	check(packed != null, "independent intro scene loads")
	var intro := packed.instantiate()
	root.add_child(intro)
	var model := intro.get_node("V06Model")
	var aircraft := model.find_child("Aircraft_Root_Gameplay", true, false) as Node3D
	check(aircraft != null, "aircraft gameplay root exists")
	var structure := {}
	for node in model.find_children("*", "Node3D", true, false):
		structure[str(node.get_meta("extras", {}).get("source_object_name", node.name))] = str(model.get_path_to(node))
	var attached_meshes := aircraft.find_children("*", "MeshInstance3D", true, false)
	check(attached_meshes.size() == 343, "343 attached aircraft meshes")
	check(model.find_child("Aircraft_RemovedEngineCowl", true, false).get_parent().name == "Hangar_Static_Root", "removed cowl stays in hangar")
	for group in ["ChargingCable_Root", "WheelChocks_Root", "Robot_Service_Root", "Maintenance_Root"]:
		check(not aircraft.is_ancestor_of(model.find_child(group, true, false)), group + " remains independent")
	var gear_count := 0
	for node in attached_meshes:
		if "Gear" in str(node.name) or "Tyre" in str(node.name) or "Wheel" in str(node.name): gear_count += 1
	check(gear_count > 10, "landing gear attached to aircraft")
	var lo := Vector3(INF, INF, INF)
	var hi := -lo
	for node in attached_meshes:
		for surface in range(node.mesh.get_surface_count()):
			var arrays: Array = node.mesh.surface_get_arrays(surface)
			for vertex in arrays[Mesh.ARRAY_VERTEX]:
				var point: Vector3 = node.global_transform * vertex
				lo = lo.min(point)
				hi = hi.max(point)
	var size := hi - lo
	check(absf(size.x - 10.7806) < 0.001 and absf(size.y - 4.6454) < 0.001 and absf(size.z - 11.5) < 0.001, "actual imported aircraft dimensions")
	var positions := {}
	for node in model.find_children("*", "MeshInstance3D", true, false): positions[node] = node.global_position
	var shift := Vector3(0.25, 0.5, 1.0)
	aircraft.position += shift
	var max_error := 0.0
	for node in positions:
		var expected: Vector3 = positions[node] + (shift if aircraft.is_ancestor_of(node) else Vector3.ZERO)
		max_error = maxf(max_error, expected.distance_to(node.global_position))
	check(max_error < 0.00001, "moving aircraft carries all its parts and no ground equipment")
	aircraft.position -= shift
	check(model.find_children("Review_*", "MeshInstance3D", true, false).is_empty(), "review volume is not solid game geometry")
	check(model.find_children("*", "AnimationPlayer", true, false).is_empty(), "no invented source animation")
	check(intro.get_node("InspectionCamera").current, "inspection camera active")
	for i in range(3): intro.set_view(i)
	check(is_instance_valid(load("res://main.tscn")), "original 2D main scene still loads")
	check(not FileAccess.get_file_as_string("res://project.godot").contains("window/stretch/"), "no window stretch mode added")
	var report := {"checks": checks, "failures": failures, "aircraft_meshes": attached_meshes.size(), "gear_meshes": gear_count, "aircraft_size_godot_xyz": [size.x,size.y,size.z], "hierarchy_motion_max_error_m": max_error, "godot_forward": [0,0,1], "imported_nodes": structure}
	FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
	print("STAGE1_RESULT=", JSON.stringify({"checks":checks,"failures":failures,"size":str(size),"motion_error":max_error}))
	intro.free()
	quit(0 if failures.is_empty() else 1)
