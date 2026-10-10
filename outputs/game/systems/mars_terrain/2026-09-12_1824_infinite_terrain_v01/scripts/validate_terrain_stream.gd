extends SceneTree
## Headless streaming checks for MarsTerrainStreamer (real time, dummy renderer):
## initial load, holes while moving at 150 and 600 m/s, main-thread cost, collision rays,
## origin shift, a 1000 km jump and freeing the node with jobs in flight.
## Usage: godot --headless --path <validation copy> --script <this> -- <out.json>

const Settings := preload("res://场景/火星地表/mars_terrain_settings.gd")

var checks := 0
var failures: Array[String] = []
var report := {}
var cam: Camera3D
var terrain
var world: Node3D


func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures.append(message)
		push_error("CHECK FAILED: " + message)


func _initialize() -> void:
	create_timer(300.0).timeout.connect(func():
		push_error("WATCHDOG: streaming checks did not finish")
		quit(3))
	run.call_deferred()


func idle() -> bool:
	var st: Dictionary = terrain.get_stats()
	# Also wait for the one extra re-plan the streamer makes after the focus stops moving.
	var settled_plan: bool = terrain._focus.distance_to(terrain._last_plan_focus) <= 0.25
	return st.queued == 0 and st.in_flight == 0 and st.ready == 0 and not terrain._plan_dirty and settled_plan


func wait_idle(limit_s: float) -> float:
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < limit_s * 1000.0:
		await process_frame
		if idle():
			return (Time.get_ticks_msec() - t0) / 1000.0
	return -1.0


func chunk_under() -> Object:
	return terrain._chunks.get(Vector2i(floori((cam.position.x + terrain.origin_x) / 128.0), floori((cam.position.z + terrain.origin_z) / 128.0)))


func holes(radius: float) -> int:
	var fx: float = cam.position.x + terrain.origin_x
	var fz: float = cam.position.z + terrain.origin_z
	var r := int(ceil(radius / 128.0)) + 1
	var n := 0
	for j in range(floori(fz / 128.0) - r, floori(fz / 128.0) + r + 1):
		for i in range(floori(fx / 128.0) - r, floori(fx / 128.0) + r + 1):
			var dx := maxf(maxf(i * 128.0 - fx, 0.0), fx - (i + 1) * 128.0)
			var dz := maxf(maxf(j * 128.0 - fz, 0.0), fz - (j + 1) * 128.0)
			if sqrt(dx * dx + dz * dz) < radius:
				var c = terrain._chunks.get(Vector2i(i, j))
				if c == null or c.lod < 0:
					n += 1
	return n


func fly(speed: float, seconds: float, radius: float) -> Dictionary:
	var start := Time.get_ticks_usec()
	var last := start
	var next_check := 0.0
	var out := {"speed_m_s": speed, "seconds": seconds, "coverage_radius_m": radius, "frames": 0, "samples": 0,
		"samples_with_holes": 0, "max_holes": 0, "lod0_under_camera": 0, "max_process_ms": 0.0}
	terrain.stats.max_apply_ms = 0.0
	terrain.stats.max_process_ms = 0.0
	terrain.stats.max_plan_ms = 0.0
	terrain.stats.slow_frames = 0
	while true:
		await process_frame
		var now := Time.get_ticks_usec()
		var elapsed := (now - start) / 1e6
		if elapsed > seconds:
			break
		cam.position.x += speed * (now - last) / 1e6
		last = now
		out.frames += 1
		out.max_process_ms = maxf(out.max_process_ms, Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
		if elapsed >= next_check:
			next_check += 0.25
			var h := holes(radius)
			out.samples += 1
			out.max_holes = maxi(out.max_holes, h)
			if h > 0:
				out.samples_with_holes += 1
			var under = chunk_under()
			if under != null and under.lod == 0:
				out.lod0_under_camera += 1
	out["lod0_under_camera_fraction"] = float(out.lod0_under_camera) / maxi(out.samples, 1)
	out["max_apply_ms"] = terrain.stats.max_apply_ms
	out["streamer_max_process_ms"] = terrain.stats.max_process_ms
	out["streamer_max_plan_ms"] = terrain.stats.max_plan_ms
	out["streamer_slow_frames_over_8ms"] = terrain.stats.slow_frames
	out["distance_km"] = speed * seconds / 1000.0
	return out


func ray_errors(points: int) -> Dictionary:
	for k in 3:
		await physics_frame
	var space := world.get_world_3d().direct_space_state
	var worst := 0.0
	var misses := 0
	for k in points:
		var x := cam.position.x + (k % 7 - 3) * 14.0 + 0.5
		var z := cam.position.z + (k / 7 - 3) * 14.0 + 0.5
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x, 900.0, z), Vector3(x, -900.0, z), 1))
		if hit.is_empty():
			misses += 1
			continue
		worst = maxf(worst, absf(hit.position.y - terrain.height_at(x, z)))
	return {"points": points, "misses": misses, "max_error_m": worst}


func run() -> void:
	world = Node3D.new()
	root.add_child(world)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.5, 0.42, 0.38)
	world.add_child(env)
	cam = Camera3D.new()
	cam.far = 900.0
	cam.position = Vector3(300.0, 90.0, 900.0)
	world.add_child(cam)
	cam.make_current()
	var s: Settings = (load("res://场景/火星地表/default_mars_terrain.tres") as Settings).duplicate()
	s.replace_hangar_patch = false
	terrain = (load("res://场景/火星地表/mars_terrain.tscn") as PackedScene).instantiate()
	terrain.settings = s
	world.add_child(terrain)

	var load_s := await wait_idle(20.0)
	var st: Dictionary = terrain.get_stats()
	report["initial_load_s"] = load_s
	report["initial_stats"] = st
	check(load_s > 0.0 and load_s < 8.0, "initial ~1 km view finishes loading within 8 s")
	check(holes(900.0) == 0, "no holes within 900 m after the initial load")
	check(st.by_lod[0] >= 9, "at least 9 finest chunks around the camera")
	check(st.collision_chunks >= 4, "collision exists under and around the camera")
	var rays: Dictionary = await ray_errors(49)
	report["collision_rays_initial"] = rays
	check(rays.misses == 0 and rays.max_error_m < 0.15, "collision rays hit the terrain within 15 cm of height_at")

	report["fly_150"] = await fly(150.0, 12.0, 600.0)
	check(report.fly_150.max_holes == 0, "150 m/s: no holes within 600 m")
	check(report.fly_150.lod0_under_camera_fraction > 0.9, "150 m/s: finest chunk under the camera > 90% of the time")
	report["fly_600"] = await fly(600.0, 10.0, 400.0)
	check(report.fly_600.max_holes == 0, "600 m/s: no holes within 400 m")
	check(report.fly_600.max_apply_ms < 8.0, "main-thread chunk apply stays below 8 ms per frame")

	await wait_idle(10.0)
	var px: float = cam.position.x + 37.0
	var pz: float = cam.position.z - 21.0
	var h_before: float = terrain.height_at(px, pz)
	var jobs_before: int = terrain.stats.jobs_done
	var delta := Vector3(4096.0, 0.0, -2048.0)
	terrain.shift_origin(delta)
	cam.position -= delta
	var h_after: float = terrain.height_at(px - delta.x, pz - delta.z)
	for k in 30:
		await process_frame
	var pos_ok := true
	for c in terrain._chunks.values():
		if c.node:
			pos_ok = pos_ok and c.node.position.is_equal_approx(Vector3(c.coord.x * 128.0 - terrain.origin_x, 0.0, c.coord.y * 128.0 - terrain.origin_z))
	report["origin_shift"] = {"h_before": h_before, "h_after": h_after, "jobs_after_shift": terrain.stats.jobs_done - jobs_before}
	check(absf(h_after - h_before) < 1e-6, "origin shift keeps the same ground at the same world point")
	check(terrain.stats.jobs_done == jobs_before, "origin shift regenerates nothing")
	check(pos_ok, "chunk nodes move with the origin")
	report["collision_rays_after_shift"] = await ray_errors(21)
	check(report.collision_rays_after_shift.misses == 0 and report.collision_rays_after_shift.max_error_m < 0.15, "collision still matches after the origin shift")

	var t0 := Time.get_ticks_msec()
	terrain.shift_origin(Vector3(1000000.0, 0.0, 0.0))
	var first_ms := -1
	while Time.get_ticks_msec() - t0 < 10000:
		await process_frame
		var under = chunk_under()
		if under != null and under.lod >= 0:
			first_ms = Time.get_ticks_msec() - t0
			break
	var full_s := await wait_idle(20.0)
	var far_heights := []
	for k in 8:
		far_heights.append(terrain.height_at(cam.position.x + k * 40.0, cam.position.z))
	report["jump_1000km"] = {"world_x_km": (cam.position.x + terrain.origin_x) / 1000.0, "first_ground_under_camera_ms": first_ms,
		"full_view_s": full_s, "heights": far_heights, "stats": terrain.get_stats()}
	check(first_ms >= 0 and first_ms < 1500, "after a 1000 km jump, ground appears under the camera within 1.5 s")
	check(full_s > 0.0 and holes(900.0) == 0, "after the jump the whole view reloads without holes")
	var varied := false
	for h in far_heights:
		varied = varied or absf(h - far_heights[0]) > 0.05
	check(varied, "terrain at 1000 km still has relief")

	terrain.regenerate(123)
	for k in 3:
		await process_frame
	report["freed_with_jobs_in_flight"] = terrain.get_stats().in_flight
	terrain.queue_free()
	for k in 5:
		await process_frame
	check(not is_instance_valid(terrain), "streamer frees cleanly while jobs are in flight")

	report["checks"] = checks
	report["failures"] = failures
	FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
	print("STREAM_RESULT=", JSON.stringify({"checks": checks, "failures": failures}))
	world.queue_free()
	for k in 3:
		await process_frame
	quit(0 if failures.is_empty() else 1)
