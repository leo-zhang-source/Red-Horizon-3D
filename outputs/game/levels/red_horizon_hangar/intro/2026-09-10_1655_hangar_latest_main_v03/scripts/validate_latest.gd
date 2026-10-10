extends SceneTree
const BASE := "res://场景/机库开场3D/"
var failures: Array[String] = []
var checks := 0
func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok: failures.append(message)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	check(ProjectSettings.get_setting("application/run/main_scene") == BASE + "hangar_intro_3d.tscn", "F5 selects latest hangar")
	var intro: Node = load(ProjectSettings.get_setting("application/run/main_scene")).instantiate()
	root.add_child(intro)
	current_scene = intro
	await physics_frame
	var model: Node3D = intro.get_node("Model")
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	check(meshes.size() == 2451, "2451 meshes imported once each")
	var names := {}
	var textured := 0
	var bounds_errors := {}
	var refs: Dictionary = intro.references.expected_bounds_blender
	for mesh: MeshInstance3D in meshes:
		var source: String = mesh.get_meta("extras", {}).get("source_object_name", "")
		check(not source.is_empty() and not names.has(source), "unique source node: " + source)
		names[source] = mesh
		for surface in mesh.mesh.get_surface_count():
			var mat := mesh.get_active_material(surface) as BaseMaterial3D
			if mat != null and mat.albedo_texture != null: textured += 1
		if source in ["Aircraft_Port_SweptWing", "Aircraft_Nose_GearPiston", "Aircraft_Port_Tyre", "MaintenancePlatform_Access_TreadModule", "MaintenancePlatform_Port_Deck", "Robot_ServiceBase", "PowerCable_ToAircraft"]:
			var measured := AABB()
			var first := true
			for surface in mesh.mesh.get_surface_count():
				for v: Vector3 in mesh.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
					var g: Vector3 = mesh.global_transform * v
					var b := Vector3(g.x, -g.z, g.y)
					if first: measured = AABB(b, Vector3.ZERO); first = false
					else: measured = measured.expand(b)
			var expected: Dictionary = refs[source]
			var err := maxf(measured.position.distance_to(intro.vector(expected.min)), measured.end.distance_to(intro.vector(expected.max)))
			bounds_errors[source] = err
			check(err < 0.03, "v11 Blender/Godot bounds match: " + source)
	check(textured > 500, "latest textured materials reach imported meshes")
	var plane: Node3D = intro.aircraft_root
	var gear: Node3D = names["Aircraft_Nose_GearPiston"]
	var gear_start := gear.global_position
	var cable: Node3D = names["PowerCable_ToAircraft"]
	var cable_start := cable.global_position
	plane.position.x += 1.0
	check(gear.global_position.distance_to(gear_start + Vector3.RIGHT) < 0.001, "landing gear follows aircraft root")
	check(cable.global_position.distance_to(cable_start) < 0.001, "charging cable stays in hangar")
	plane.position.x -= 1.0
	# Activate the same button the user sees, then exercise the original title's Space action.
	intro.get_node("InspectionUI/ClassicGameButton").pressed.emit()
	for i in 10: await process_frame
	check(current_scene != null and current_scene.scene_file_path == "res://main.tscn", "classic button opens preserved 2D main")
	check(paused, "2D title starts normally")
	var title := get_first_node_in_group("start_screen")
	check(title != null, "original title UI available")
	if title != null: title._start_game()
	for i in 20: await process_frame
	check(not paused, "original 2D gameplay starts")
	var report := {"checks":checks,"failures":failures,"mesh_count":meshes.size(),"textured_surfaces":textured,"bounds_error_m":bounds_errors}
	FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
	print("LATEST_VALIDATION=",JSON.stringify(report))
	current_scene.queue_free()
	current_scene = null
	for i in 3: await process_frame
	quit(0 if failures.is_empty() else 1)
