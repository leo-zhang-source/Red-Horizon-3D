extends SceneTree
## v02 batch: windowed captures of the F5 hangar scene in a project copy (config/name changed), with the
## plan batch's exact camera set (same spots as zion_r4Rp) plus hangar interior views.
## Runs in either copy: the v02 copy (implemented terrain) or the plan copy (v01 terrain, interior baseline).
## The robot arm and sparks are frozen so interior frames can be compared pixel by pixel.
## macOS skips drawing hidden windows: --windowed --resolution 1280x720, --on-top, wrap in caffeinate -du.
## godot --path <copy> --windowed --resolution 1280x720 --script <abs path to this> \
##   -- --out=<batch> --mode=<label> --spots=<plan capture json> [--only=a,b] [--on-top]

const PATH := "res://场景/机库开场3D/hangar_intro_3d.tscn"
const COMPARE := [
	{"id": "01_door_eye", "pos": Vector3(0.0, 1.7, 16.0), "at": Vector3(0.0, 3.0, 120.0)},
	{"id": "03_apron_out", "pos": Vector3(0.0, 1.7, 44.0), "at": Vector3(0.0, 6.0, 400.0)},
	{"id": "05_back_at_hangar", "pos": Vector3(70.0, 28.0, 190.0), "at": Vector3(0.0, 6.0, 0.0)},
	{"id": "06_overview_300m", "pos": Vector3(-240.0, 300.0, -260.0), "at": Vector3(150.0, 0.0, 520.0)},
	{"id": "13_flight_low", "pos": Vector3(40.0, 45.0, 380.0), "at": Vector3(0.0, 15.0, 900.0)},
	{"id": "14_flight_high", "pos": Vector3(-100.0, 180.0, 250.0), "at": Vector3(150.0, 0.0, 1200.0)},
	{"id": "16_side_700m", "pos": Vector3(420.0, 30.0, 520.0), "at": Vector3(900.0, 5.0, 900.0)},
]
# Interior views from the exterior batches. i2 sees out of the door; the others must not change at all.
const INTERIOR := [
	{"id": "i2_platform", "pos": Vector3(-5.99, 3.27, -1.91), "at": Vector3(0.0, 3.0, 60.0)},
	{"id": "i4_ceiling", "pos": Vector3(0.0, 2.0, 5.0), "at": Vector3(2.0, 15.0, -12.0)},
	{"id": "i5_overview", "pos": Vector3(-15.0, 9.5, -26.0), "at": Vector3(4.0, 1.5, 8.0)},
	{"id": "i7_breach_from_floor", "pos": Vector3(-6.0, 1.7, -8.0), "at": Vector3(-15.0, 15.0, -21.0)},
	{"id": "i8_breach_looking_up", "pos": Vector3(-13.5, 1.7, -16.5), "at": Vector3(-15.5, 17.0, -22.0)},
]

var out_dir := ""
var mode := "v02"
var spots_path := ""
var only := PackedStringArray()
var on_top := false
var intro: Node3D
var terrain
var cam: Camera3D
var report := {"views": [], "undrawn_waits": 0}


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out_dir = arg.substr(6)
		elif arg.begins_with("--mode="):
			mode = arg.substr(7)
		elif arg.begins_with("--spots="):
			spots_path = arg.substr(8)
		elif arg.begins_with("--only="):
			only = arg.substr(7).split(",")
		elif arg == "--on-top":
			on_top = true
	create_timer(600.0).timeout.connect(func():
		report["watchdog_fired"] = true
		save()
		push_error("WATCHDOG: v02 capture did not finish")
		quit(3))
	run.call_deferred()


func save() -> void:
	FileAccess.open(out_dir.path_join("data/capture_%s.json" % mode), FileAccess.WRITE).store_string(JSON.stringify(report, "  "))


func drawn(n: int, limit_s := 20.0) -> void:
	var target := Engine.get_frames_drawn() + n
	var t0 := Time.get_ticks_msec()
	while Engine.get_frames_drawn() < target and Time.get_ticks_msec() - t0 < limit_s * 1000.0:
		await process_frame
		if not DisplayServer.window_can_draw():
			report.undrawn_waits += 1


func settle_terrain(limit_s: float) -> float:
	if terrain == null:
		return 0.0
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < limit_s * 1000.0:
		await process_frame
		var st: Dictionary = terrain.get_stats()
		if st.queued == 0 and st.in_flight == 0 and st.ready == 0 and not terrain._plan_dirty and terrain._patch_task < 0:
			return (Time.get_ticks_msec() - t0) / 1000.0
	return -1.0


func measure(n: int) -> Dictionary:
	var vp := root.get_viewport()
	var sums := {"draw_visible": 0.0, "draw_shadow": 0.0, "primitives_visible": 0.0, "primitives_shadow": 0.0, "frame_ms": 0.0}
	var samples := 0
	var last := Engine.get_frames_drawn()
	var t_last := Time.get_ticks_usec()
	var t0 := Time.get_ticks_msec()
	while samples < n and Time.get_ticks_msec() - t0 < 20000:
		await process_frame
		if Engine.get_frames_drawn() == last:
			continue
		last = Engine.get_frames_drawn()
		var now := Time.get_ticks_usec()
		samples += 1
		sums.frame_ms += (now - t_last) / 1000.0
		t_last = now
		sums.draw_visible += vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
		sums.draw_shadow += vp.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
		sums.primitives_visible += vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
		sums.primitives_shadow += vp.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
	var out := {"samples": samples}
	for k in sums:
		out[k] = snappedf(sums[k] / maxi(samples, 1), 0.01)
	return out


func shot(v: Dictionary, fov: float, do_measure: bool) -> void:
	if not only.is_empty() and not only.has(v.id):
		return
	cam.fov = fov
	cam.look_at_from_position(v.pos, v.at, Vector3.UP)
	var settle := await settle_terrain(30.0)
	var moved_at := Engine.get_frames_drawn()
	await drawn(10)
	var entry := {"id": v.id, "mode": mode, "fov": fov, "pos": [v.pos.x, v.pos.y, v.pos.z], "at": [v.at.x, v.at.y, v.at.z], "terrain_settle_s": settle}
	if terrain:
		entry["terrain"] = terrain.get_stats()
	if do_measure:
		entry["metrics"] = await measure(24)
	await drawn(2)
	entry["frames_drawn_after_move"] = Engine.get_frames_drawn() - moved_at
	if entry.frames_drawn_after_move < 3:
		entry["stale"] = true
		report.views.append(entry)
		save()
		print("VIEW_STALE ", v.id)
		return
	var img := root.get_viewport().get_texture().get_image()
	entry["image_size"] = [img.get_width(), img.get_height()]
	entry["file"] = "renders/comparison/%s_%s.png" % [v.id, mode]
	img.save_png(out_dir.path_join(entry.file))
	report.views.append(entry)
	save()
	print("VIEW_DONE ", v.id)


func freeze_animation(node: Node) -> void:
	node.process_mode = Node.PROCESS_MODE_DISABLED
	for child in node.find_children("*", "AnimationPlayer", true, false):
		(child as AnimationPlayer).pause()
	for child in node.find_children("*", "GPUParticles3D", true, false):
		(child as GPUParticles3D).emitting = false


func run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	if on_top:
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_ALWAYS_ON_TOP, true)
	intro = (load(PATH) as PackedScene).instantiate() as Node3D
	root.add_child(intro)
	terrain = intro.get_node_or_null("MarsTerrain")
	var robot := intro.get_node_or_null("RobotArm")
	if robot:
		freeze_animation(robot)
	report["adapter"] = RenderingServer.get_video_adapter_name()
	report["window"] = [DisplayServer.window_get_size().x, DisplayServer.window_get_size().y]
	report["project"] = ProjectSettings.get_setting("application/config/name")
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var ui := intro.get_node_or_null("InspectionUI") as CanvasLayer
	if ui:
		ui.visible = false
	var quality := intro.get_node_or_null("Quality")
	if quality and quality.get("_label"):
		quality.get("_label").visible = false
	cam = Camera3D.new()
	cam.fov = 75.0
	cam.near = 0.05
	cam.far = 900.0
	intro.add_child(cam)
	cam.make_current()
	report["first_settle_s"] = await settle_terrain(40.0)
	for v in INTERIOR:
		await shot(v, 75.0, false)
	for v in COMPARE:
		await shot(v, 70.0, true)
	var spots: Dictionary = (JSON.parse_string(FileAccess.get_file_as_string(spots_path)) as Dictionary)["spots"]
	report["spots"] = spots
	for kind in spots:
		var p := Vector2(float(spots[kind][0]), float(spots[kind][1]))
		var hg: float = terrain.height_at(p.x, p.y)
		var close_cam := Vector3(p.x - 50.0, 0.0, p.y - 50.0)
		close_cam.y = maxf(terrain.height_at(close_cam.x, close_cam.z), hg) + 14.0
		await shot({"id": "20_%s_close" % kind, "pos": close_cam, "at": Vector3(p.x, hg + 2.0, p.y)}, 70.0, false)
		var mid_cam := Vector3(p.x - 240.0, 0.0, p.y - 240.0)
		mid_cam.y = maxf(terrain.height_at(mid_cam.x, mid_cam.z), hg) + 110.0
		await shot({"id": "21_%s_mid" % kind, "pos": mid_cam, "at": Vector3(p.x, hg, p.y)}, 70.0, false)
	report["completed"] = true
	save()
	print("CAPTURE_DONE mode=", mode, " undrawn_waits=", report.undrawn_waits)
	quit(0)
