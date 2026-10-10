extends SceneTree
## Exterior checks on the F5 hangar with HangarExterior (implementation batch v01).
## Usage: godot --headless --path <copy> --script res://_tests/validate_exterior.gd -- <absolute out dir>
## Writes <out dir>/exterior_validation.json.

const PATH := "res://场景/机库开场3D/hangar_intro_3d.tscn"
var checks := 0
var failures: Array[String] = []
var report := {"probes": {}}


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
		push_error(label)


func _initialize() -> void:
	call_deferred("run")


func settle(n := 4) -> void:
	for i in n:
		await physics_frame


func frames(n := 3) -> void:
	for i in n:
		await process_frame


func run() -> void:
	var hub: Node3D = (load(PATH) as PackedScene).instantiate()
	root.add_child(hub)
	current_scene = hub
	await settle(12)
	var ext := hub.get_node_or_null("HangarExterior")
	check(ext != null, "HangarExterior is in the F5 scene")
	if ext == null:
		finish(hub)
		return
	var st: Dictionary = ext.stats()
	report["stats"] = st
	check(float(st.build_ms) < 400.0, "exterior builds in under 400 ms (%.1f ms)" % float(st.build_ms))
	var body := ext.get_node_or_null("ExteriorCollision") as StaticBody3D
	check(body != null and body.collision_layer == 1 and body.collision_mask == 0, "exterior collision is a static body on layer 1")
	if body == null:
		finish(hub)
		return
	var space := hub.get_world_3d().direct_space_state

	# Rays that must hit the new exterior first (the old hangar ends at 15.24 m / its own walls).
	var probes := {
		"roof crown from above": [Vector3(0, 40, 0), Vector3(0, 0, 0)],
		"tarp over the roof breach": [Vector3(-16.0, 40, -21.0), Vector3(-16.0, 0, -21.0)],
		"front gable": [Vector3(0, 18, 60), Vector3(0, 18, 0)],
		"door header": [Vector3(0, 11.5, 60), Vector3(0, 11.5, 0)],
		"east annex": [Vector3(40, 3, -9), Vector3(0, 3, -9)],
		"west airlock": [Vector3(-40, 2, 15.25), Vector3(0, 2, 15.25)],
		"west scaffold": [Vector3(-40, 8, -21), Vector3(0, 8, -21)],
		"flood mast": [Vector3(27, 5, 40), Vector3(27, 5, 20)],
		"west wall base (plinth)": [Vector3(-40, 0.6, 2.0), Vector3(0, 0.6, 2.0)],
	}
	for label in probes:
		var seg: Array = probes[label]
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(seg[0], seg[1], 1))
		var ok: bool = not hit.is_empty() and hit.collider == body
		report.probes[label] = {"hit": not hit.is_empty(), "exterior": ok, "point": [hit.position.x, hit.position.y, hit.position.z] if not hit.is_empty() else null}
		check(ok, "ray hits the new exterior: " + str(label))
	var crown: Dictionary = space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(3, 40, 20), Vector3(3, 0, 20), 1))
	check(not crown.is_empty() and crown.position.y > 20.5, "roof surface is above 20.5 m near the crown")

	# The launch corridor (aircraft ±5.39 m, up to 5.65 m with lift, chase camera up to 6.65 m) stays clear.
	var corridor := BoxShape3D.new()
	corridor.size = Vector3(12.0, 6.65, 46.0)
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = corridor
	q.collision_mask = 1
	q.transform = Transform3D(Basis.IDENTITY, Vector3(0, 0.25 + 3.325, 47.0))
	var touching := []
	for r in space.intersect_shape(q, 64):
		if r.collider == body:
			touching.append(r.shape)
	report["corridor_contacts"] = touching.size()
	check(touching.is_empty(), "launch corridor x ±6, y 0.25–6.9, z 24–70 does not touch the exterior")

	# An aircraft-sized box flying at 19 m (above the old 15.24 m roof) is stopped by the new roof.
	var plane := BoxShape3D.new()
	plane.size = Vector3(10.8, 4.65, 11.5)
	var fly := PhysicsShapeQueryParameters3D.new()
	fly.shape = plane
	fly.collision_mask = 1
	fly.transform = Transform3D(Basis.IDENTITY, Vector3(0, 19.0 + 2.33, 90.0))
	fly.motion = Vector3(0, 0, -90.0)
	var frac := space.cast_motion(fly)
	var stop_z := 90.0 - 90.0 * frac[0]
	report["plane_stop_z"] = stop_z
	check(frac[0] < 1.0, "aircraft-sized box at 19 m is stopped before crossing the hangar (stops at z %.2f)" % stop_z)
	fly.transform.origin += fly.motion * frac[1]
	fly.motion = Vector3.ZERO
	var rest := space.get_rest_info(fly)
	check(not rest.is_empty() and int(rest.collider_id) == body.get_instance_id(), "the obstacle at 19 m is the new exterior")

	# The walking player's capsule is stopped by the new wall base from outside.
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.32
	capsule.height = 1.75
	var walk := PhysicsShapeQueryParameters3D.new()
	walk.shape = capsule
	walk.collision_mask = 1
	walk.transform = Transform3D(Basis.IDENTITY, Vector3(-25.0, 0.9, 2.0))
	walk.motion = Vector3(10.0, 0, 0)
	var wf := space.cast_motion(walk)
	report["player_stop_x"] = -25.0 + 10.0 * wf[0]
	check(wf[0] < 1.0 and -25.0 + 10.0 * wf[0] < -18.7, "player capsule stops at the new west wall base (x %.2f)" % (-25.0 + 10.0 * wf[0]))

	# Lights: four floods, no shadows, not managed by the Quality presets.
	var spots := ext.find_children("*", "SpotLight3D", false, false)
	report["spot_lights"] = spots.size()
	check(spots.size() == 4, "four exterior flood lights")
	var shadowless := true
	for l in spots:
		shadowless = shadowless and not (l as SpotLight3D).shadow_enabled
	check(shadowless, "exterior flood lights cast no shadows")
	var quality := hub.get_node_or_null("Quality")
	if quality != null:
		var managed: Array = quality.get("_lights")
		var overlap := false
		for l in spots:
			overlap = overlap or managed.has(l)
		check(not overlap, "quality presets do not manage the exterior lights")

	# Visibility rule: inside the hangar only the door zone shows; outside everything shows.
	var cam := Camera3D.new()
	hub.add_child(cam)
	cam.make_current()
	var outside_root := ext.get_node("OutsideOnly") as Node3D
	var door_zone := ext.get_node("DoorZone") as Node3D
	var repair := ext.get_node_or_null("TemporaryRepair") as Node3D
	var views := {"inside floor": Vector3(0, 2, 0), "inside platform": Vector3(-6, 3.3, -2), "inside near breach": Vector3(-14, 2, -21)}
	for label in views:
		cam.global_position = views[label]
		await frames(3)
		check(not outside_root.visible and door_zone.visible, "camera %s: only the door zone is shown" % label)
		check(repair == null or not repair.visible, "camera %s: repair hidden from inside" % label)
	cam.global_position = Vector3(0, 30, 90)
	await frames(3)
	check(outside_root.visible and door_zone.visible and (repair == null or repair.visible), "camera outside: whole exterior shown")
	cam.global_position = Vector3(0, 20, 0) # above the old roof, inside the new arch
	await frames(3)
	check(outside_root.visible, "camera above the old roof counts as outside")
	ext.set("repair_visible_inside", true)
	cam.global_position = Vector3(0, 2, 0)
	await frames(3)
	check(repair == null or repair.visible, "repair_visible_inside keeps the repair visible from inside")
	ext.set("repair_visible_inside", false)
	finish(hub)


func finish(hub: Node) -> void:
	report["checks"] = checks
	report["failures"] = failures
	var out_dir := OS.get_cmdline_user_args()[0] if not OS.get_cmdline_user_args().is_empty() else "user://"
	FileAccess.open(out_dir.path_join("exterior_validation.json"), FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
	print("EXTERIOR_CHECKS ", checks, " failures=", failures)
	current_scene = null
	hub.free()
	await settle(3)
	quit(0 if failures.is_empty() else 1)
