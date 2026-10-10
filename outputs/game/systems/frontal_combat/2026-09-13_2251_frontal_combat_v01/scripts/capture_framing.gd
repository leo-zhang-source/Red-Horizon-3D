extends SceneTree
## M1 / A2 framing and a first real-render frame-time sample, in a windowed 1280x720 run on this
## Mac (a project copy; not the user's fullscreen play, which remains the A9 reference).
## Views: centre, four screen corners, nearest / farthest depth and one combined extreme, each
## with a wall mid-flight. Then one bot-played match with frame times from actually drawn frames.
## macOS skips drawing hidden windows: --windowed --resolution 1280x720, --on-top, caffeinate -du.
## godot --path <copy> --windowed --resolution 1280x720 --script <abs> -- --out=<batch> --tag=r1 [--on-top]
const SCENE := "res://场景/正面弹幕测试/frontal_combat_test.tscn"

var BOT: Script
var out_dir := ""
var tag := "r1"
var on_top := false
var scene: Node3D
var report := {"views": [], "undrawn_waits": 0}

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="): out_dir = arg.substr(6)
		elif arg.begins_with("--tag="): tag = arg.substr(6)
		elif arg == "--on-top": on_top = true
	BOT = load((get_script() as Script).resource_path.get_base_dir().path_join("combat_bot.gd"))
	create_timer(420.0).timeout.connect(func():
		report["watchdog_fired"] = true
		save()
		push_error("WATCHDOG: framing capture did not finish")
		quit(3))
	run.call_deferred()

func save() -> void:
	FileAccess.open(out_dir.path_join("data/framing_%s.json" % tag), FileAccess.WRITE).store_string(JSON.stringify(report, "  "))

func drawn(n: int, limit_s := 20.0) -> void:
	var target := Engine.get_frames_drawn() + n
	var t0 := Time.get_ticks_msec()
	while Engine.get_frames_drawn() < target and Time.get_ticks_msec() - t0 < limit_s * 1000.0:
		await process_frame
		if not DisplayServer.window_can_draw(): report.undrawn_waits += 1

func shoot(file_id: String) -> String:
	var img := root.get_viewport().get_texture().get_image()
	var rel := "renders/preview/%s_%s.png" % [file_id, tag]
	img.save_png(out_dir.path_join(rel))
	return rel

func measure() -> Dictionary:
	var cam: Camera3D = scene.camera
	var size := root.get_viewport().get_visible_rect().size
	var rect := Rect2()
	for i in 8:
		var p := cam.unproject_position(scene.player.position + scene.player.hull.get_endpoint(i))
		rect = Rect2(p, Vector2.ZERO) if i == 0 else rect.expand(p)
	var enemy_rect: Rect2 = scene.enemy.bracket_rect(cam)
	var covered := rect.intersection(enemy_rect).get_area() / maxf(enemy_rect.get_area(), 1.0)
	var core := cam.unproject_position(scene.player.core_position())
	return {"aircraft_width_fraction": snappedf(rect.size.x / size.x, 0.001),
		"aircraft_box_px": [snappedf(rect.position.x, 1), snappedf(rect.position.y, 1), snappedf(rect.size.x, 1), snappedf(rect.size.y, 1)],
		"aircraft_fully_on_screen": Rect2(Vector2.ZERO, size).encloses(rect),
		"enemy_box_px": [snappedf(enemy_rect.position.x, 1), snappedf(enemy_rect.position.y, 1), snappedf(enemy_rect.size.x, 1), snappedf(enemy_rect.size.y, 1)],
		"enemy_covered_by_aircraft_box": snappedf(covered, 0.001),
		"core_screen_fraction": [snappedf(core.x / size.x, 0.001), snappedf(core.y / size.y, 0.001)],
		"camera": str(cam.global_position), "fov": cam.fov}

func run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	if on_top: DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_ALWAYS_ON_TOP, true)
	scene = (load(SCENE) as PackedScene).instantiate()
	root.add_child(scene)
	await drawn(5)
	scene.drive_externally = true
	report["adapter"] = RenderingServer.get_video_adapter_name()
	report["window"] = [DisplayServer.window_get_size().x, DisplayServer.window_get_size().y]
	report["project"] = ProjectSettings.get_setting("application/config/name")
	var limits: AABB = scene.space.origin_limits(scene.player.hull)
	var c := limits.get_center()
	var low_left_y: float = scene.ridge.end.y # +X (screen-left) low is the ridge; sit on top of it.
	var views := [
		["v01_centre", c], ["v02_top_left", Vector3(limits.end.x, limits.end.y, c.z)],
		["v03_top_right", Vector3(limits.position.x, limits.end.y, c.z)], ["v04_bottom_left", Vector3(limits.end.x, low_left_y, c.z)],
		["v05_bottom_right", Vector3(limits.position.x, limits.position.y, c.z)], ["v06_nearest", Vector3(c.x, c.y, limits.position.z)],
		["v07_farthest", Vector3(c.x, c.y, limits.end.z)], ["v08_far_top_left", limits.end],
		["v09_after_pass", c, 270]] # r2: just after the first wall passes the core (spent rounds fade).
	for v in views:
		scene.reset_match()
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE # Never confine the user's cursor during capture.
		scene.player.invincible = true # Diagnostic only, so the frame shows the wall, not a hit flash.
		scene.player.reset(v[1])
		scene.camera.snap()
		scene.start_fight()
		scene.wall_timer = 0.0
		var frames: int = v[2] if v.size() > 2 else 150
		for i in frames:
			var cursor: Vector2 = scene.camera.unproject_position(scene.enemy.aim_point())
			scene.simulate(1.0 / 60.0, {"move": Vector3.ZERO, "fire": i > 2, "cursor": cursor})
		var before := Engine.get_frames_drawn()
		await drawn(8)
		var entry := measure()
		entry["id"] = v[0]
		entry["origin"] = str(scene.player.position)
		entry["enemy_rounds"] = scene.rounds.count
		var between := 0 # Live rounds between the camera and the aircraft core (should be ~0 after a pass).
		for r in scene.rounds.count:
			if scene.rounds.spent[r] <= 0.0 and scene.rounds.pos[r].z < scene.player.core_position().z - 2.0: between += 1
		entry["live_rounds_behind_core"] = between
		entry["frames_drawn"] = Engine.get_frames_drawn() - before
		if entry.frames_drawn < 3:
			entry["stale"] = true
		else:
			entry["file"] = shoot(v[0])
		report.views.append(entry)
		save()
		print("VIEW_DONE ", v[0], " width=", entry.aircraft_width_fraction, " covered=", entry.enemy_covered_by_aircraft_box)
	# Bot-played match with real frame pacing (vsync off, windowed 1280x720).
	var bot = BOT.new()
	scene.reset_match()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	scene.player.invincible = false
	scene.bot = func(d: float) -> Dictionary: return bot.input(scene, d)
	scene.drive_externally = false
	scene.start_fight()
	var times := PackedFloat32Array()
	var slow := [] # [fight_time, ms, enemy rounds] for every frame over 16.7 ms.
	var last := Engine.get_frames_drawn()
	var t_last := Time.get_ticks_usec()
	var t0 := Time.get_ticks_msec()
	var shots_at := [8.0, 20.0, 32.0]
	var peak := 0
	while scene.state == 1 and Time.get_ticks_msec() - t0 < 120000:
		await process_frame
		if Engine.get_frames_drawn() == last: continue
		last = Engine.get_frames_drawn()
		var now := Time.get_ticks_usec()
		times.append((now - t_last) / 1000.0)
		if times[-1] > 16.7: slow.append([snappedf(scene.fight_time, 0.01), snappedf(times[-1], 0.1), scene.rounds.count])
		t_last = now
		peak = maxi(peak, scene.rounds.count)
		if not shots_at.is_empty() and scene.fight_time >= shots_at[0]:
			report["match_shot_%d" % int(shots_at[0])] = shoot("m%02d_match" % int(shots_at[0]))
			shots_at.pop_front()
	var sorted := times.duplicate()
	sorted.sort()
	var total := 0.0
	var over := 0
	for v in times:
		total += v
		if v > 16.7: over += 1
	var pick := func(q: float) -> float: return snappedf(sorted[mini(sorted.size() - 1, int(q * sorted.size()))], 0.01)
	report["match"] = {"result": scene.STATE_NAMES[scene.state], "fight_time": snappedf(scene.fight_time, 0.01),
		"frames": times.size(), "avg_ms": snappedf(total / maxi(times.size(), 1), 0.01), "p50_ms": pick.call(0.5),
		"p95_ms": pick.call(0.95), "p99_ms": pick.call(0.99), "max_ms": snappedf(sorted[sorted.size() - 1], 0.01) if sorted.size() > 0 else 0.0,
		"frames_over_16_7ms": over, "slow_frames": slow, "peak_enemy_rounds": peak, "hits_taken": scene.player.hits_taken}
	report["completed"] = true
	save()
	print("CAPTURE_DONE ", report.match)
	quit(0)
