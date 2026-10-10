extends SceneTree
## Headless checks of the terrain inside the patched F5 hangar scene (validation copy):
## old slab and ridges hidden with their collision removed, rays hit terrain / apron,
## view distance follows the 900 m walking camera, the walker stands on the new ground.
## Usage: godot --headless --path <patched copy> --script <this> -- <out.json>

const PATH := "res://场景/机库开场3D/hangar_intro_3d.tscn"

var checks := 0
var failures: Array[String] = []
var report := {}
var intro: Node3D
var terrain


func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures.append(message)
		push_error("CHECK FAILED: " + message)


func _initialize() -> void:
	create_timer(300.0).timeout.connect(func():
		push_error("WATCHDOG: hangar terrain checks did not finish")
		quit(3))
	run.call_deferred()


func settled() -> bool:
	var st: Dictionary = terrain.get_stats()
	return st.queued == 0 and st.in_flight == 0 and st.ready == 0 and not terrain._plan_dirty and terrain._patch_task < 0


func wait_settled(limit_s: float) -> float:
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < limit_s * 1000.0:
		await process_frame
		if settled():
			for k in 3:
				await physics_frame
			return (Time.get_ticks_msec() - t0) / 1000.0
	return -1.0


func ray_y(x: float, z: float, from_y: float) -> float:
	var space := intro.get_world_3d().direct_space_state
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x, from_y, z), Vector3(x, -400.0, z), 1))
	return hit.position.y if not hit.is_empty() else NAN


func run() -> void:
	intro = load(PATH).instantiate()
	root.add_child(intro)
	current_scene = intro
	terrain = intro.get_node_or_null("MarsTerrain")
	check(terrain != null, "MarsTerrain instance is part of the F5 hangar scene")
	if terrain == null:
		finish()
		return
	var load_s := await wait_settled(40.0)
	var st: Dictionary = terrain.get_stats()
	report["settle_s"] = load_s
	report["stats_at_spawn"] = st
	check(load_s > 0.0, "terrain settles after the hangar loads")
	check(st.get("patch_meshes_hidden", 0) == 21, "old slab and 20 ridges hidden (%s)" % st.get("patch_meshes_hidden", 0))
	var still_visible := []
	for n in intro.get_node("Model").find_children("*", "MeshInstance3D", true, false):
		if (n.name == "Mars_DesertBase" or String(n.name).begins_with("Mars_Ridge_")) and n.visible:
			still_visible.append(String(n.name))
	check(still_visible.is_empty(), "no old patch mesh left visible")
	check(st.patch_faces_removed > 300 and st.patch_faces_removed < 12000, "only the old patch triangles left the collision (%d removed)" % st.patch_faces_removed)
	check(absf(st.view_distance - 964.0) < 1.0, "view distance follows the 900 m walking camera (%.0f m)" % st.view_distance)
	check(st.collision_chunks >= 1, "terrain collision exists near the walker")

	# Rays near the spawn: former ridge 18 sits in the flat takeoff corridor, the apron stays concrete.
	var ridge18 := ray_y(11.7, 53.5, 60.0)
	var apron := ray_y(0.0, 38.0, 60.0)
	var corridor := ray_y(0.0, 95.0, 60.0)
	report["rays_near_spawn"] = {"former_ridge18": ridge18, "apron": apron, "corridor_z95": corridor}
	check(absf(ridge18 - (-0.2)) < 0.05, "former 11 m ridge 18 no longer blocks: ground at -0.2 m")
	check(absf(apron) < 0.05, "launch apron concrete still collides at y = 0")
	check(absf(corridor - (-0.2)) < 0.05, "flat takeoff corridor in front of the door at -0.2 m")
	var flat_ok := true
	for p in [Vector2(0, 0), Vector2(-40, -50), Vector2(40, 50), Vector2(0, 240), Vector2(-39, 200)]:
		flat_ok = flat_ok and absf(terrain.height_at(p.x, p.y) - (-0.2)) < 0.001
	check(flat_ok, "terrain under and around the hangar and along the corridor is exactly -0.2 m")

	# Former ridges and slab away from the spawn: follow a marker there so collision is generated.
	var marker := Node3D.new()
	intro.add_child(marker)
	terrain.focus_path = terrain.get_path_to(marker)
	var far_points := {"ridge12": Vector2(-73.5, 72.6), "ridge13": Vector2(-77.1, 107.2), "ridge17": Vector2(64.5, 86.4), "old_slab_edge": Vector2(120.0, 170.0)}
	var far := {}
	var far_ok := true
	for key in far_points:
		var p: Vector2 = far_points[key]
		marker.position = Vector3(p.x, 0.0, p.y)
		await wait_settled(20.0)
		var y := ray_y(p.x, p.y, 120.0)
		var expect: float = terrain.height_at(p.x, p.y)
		far[key] = {"ray": y, "height_at": expect}
		far_ok = far_ok and not is_nan(y) and absf(y - expect) < 0.15
	report["rays_old_patch_area"] = far
	check(far_ok, "old ridge and slab spots now collide with the new terrain surface (within 15 cm)")

	# The walker can leave through the door and stand on the new ground.
	var player: CharacterBody3D = intro.ground_player
	var stands := {}
	for key in ["corridor", "hill"]:
		var p := Vector2(6.0, 120.0) if key == "corridor" else Vector2(-150.0, 260.0)
		marker.position = Vector3(p.x, 0.0, p.y)
		player.process_mode = Node.PROCESS_MODE_DISABLED
		player.global_position = Vector3(p.x, terrain.height_at(p.x, p.y) + 1.0, p.y)
		player.velocity = Vector3.ZERO
		await wait_settled(20.0)
		player.process_mode = Node.PROCESS_MODE_INHERIT
		for k in 90:
			await physics_frame
		stands[key] = {"y": player.global_position.y, "ground": terrain.height_at(player.global_position.x, player.global_position.z), "on_floor": player.is_on_floor()}
	report["walker"] = stands
	check(stands.corridor.on_floor and absf(stands.corridor.y - stands.corridor.ground) < 0.1, "walker stands on the flat corridor outside the door")
	check(stands.hill.on_floor and absf(stands.hill.y - stands.hill.ground) < 0.35, "walker stands on natural terrain 300 m out")
	report["stats_end"] = terrain.get_stats()
	finish()


func finish() -> void:
	report["checks"] = checks
	report["failures"] = failures
	FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
	print("HANGAR_TERRAIN_RESULT=", JSON.stringify({"checks": checks, "failures": failures}))
	current_scene = null
	if is_instance_valid(intro):
		intro.free()
	for k in 3:
		await process_frame
	quit(0 if failures.is_empty() else 1)
