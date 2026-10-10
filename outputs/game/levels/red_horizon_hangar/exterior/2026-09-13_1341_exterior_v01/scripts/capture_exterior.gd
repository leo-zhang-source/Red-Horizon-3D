extends SceneTree
## Plan-batch capture of the F5 hangar: exterior views plus interior reference views.
## Runs only in a throwaway project copy whose config/name was changed (no writes to the real user://).
## macOS skips drawing for hidden windows, so run it with a visible window:
##   godot --path <copy> --windowed --resolution 1280x720 --script res://_plan/capture_exterior.gd \
##     -- --out=<batch dir> --mode=<label> [--concept=res://_plan/<builder>.gd] [--preset=<0..3>]
## Every view is written as soon as it is done, so a timeout keeps the finished views.

const PATH := "res://场景/机库开场3D/hangar_intro_3d.tscn"
const MAX_WAIT := 4000
const EXTERIOR_FOV := 62.0 # free-flight chase FOV (hangar_intro_3d.gd chase_fov)
const INTERIOR_FOV := 75.0 # same as the terrain batch's comparison views
const EXTERIOR := [
	{"id": "e1_front_approach", "pos": Vector3(48, 22, 100), "at": Vector3(0, 9, 8)},
	{"id": "e2_front_ground", "pos": Vector3(7, 1.8, 82), "at": Vector3(0, 10, 0)},
	{"id": "e3_west_sunlit", "pos": Vector3(-85, 12, 18), "at": Vector3(0, 9, -2)},
	{"id": "e4_east_shade", "pos": Vector3(82, 10, -24), "at": Vector3(0, 9, 0)},
	{"id": "e5_rear_high", "pos": Vector3(-62, 42, -100), "at": Vector3(0, 6, 0)},
	{"id": "e6_top_140m", "pos": Vector3(22, 140, 88), "at": Vector3(0, 0, -4)},
	{"id": "e7_wide_establishing", "pos": Vector3(-170, 110, 260), "at": Vector3(0, 6, 0)},
	{"id": "e8_breach_closeup", "pos": Vector3(-52, 26, -48), "at": Vector3(-16, 12, -21)},
]
const INTERIOR := [
	{"id": "i1_door_eye", "pos": Vector3(0.0, 1.7, 16.0), "at": Vector3(0.0, 3.0, 120.0)},
	{"id": "i2_platform", "pos": Vector3(-5.99, 3.27, -1.91), "at": Vector3(0.0, 3.0, 60.0)},
	{"id": "i3_chase_cam", "pos": Vector3(0.0, 6.2, -10.0), "at": Vector3(0.0, 2.4, 3.0)},
	{"id": "i4_ceiling", "pos": Vector3(0.0, 2.0, 5.0), "at": Vector3(2.0, 15.0, -12.0)},
	{"id": "i5_overview", "pos": Vector3(-15.0, 9.5, -26.0), "at": Vector3(4.0, 1.5, 8.0)},
	{"id": "i6_apron_out", "pos": Vector3(0.0, 1.7, 44.0), "at": Vector3(0.0, 6.0, 400.0)},
	# The v11 storm breach seen from inside: daylight through the torn roof and wall must not change.
	{"id": "i7_breach_from_floor", "pos": Vector3(-6.0, 1.7, -8.0), "at": Vector3(-15.0, 15.0, -21.0)},
	{"id": "i8_breach_looking_up", "pos": Vector3(-13.5, 1.7, -16.5), "at": Vector3(-15.5, 17.0, -22.0)},
]

var out_dir := ""
var mode := "before"
var concept_path := ""
var preset := -1
var only := PackedStringArray() # --only=id1,id2 re-shoots a subset under a new mode name
var on_top := false # --on-top keeps the window above other apps (occluded windows are not drawn)
var intro: Node3D
var terrain
var cam: Camera3D
var quality: Node
var report := {"views": [], "undrawn_waits": 0}


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out_dir = arg.substr(6)
		elif arg.begins_with("--mode="):
			mode = arg.substr(7)
		elif arg.begins_with("--concept="):
			concept_path = arg.substr(10)
		elif arg.begins_with("--preset="):
			preset = int(arg.substr(9))
		elif arg.begins_with("--only="):
			only = arg.substr(7).split(",")
		elif arg == "--on-top":
			on_top = true
	create_timer(540.0).timeout.connect(func():
		report["watchdog_fired"] = true
		save()
		push_error("WATCHDOG: exterior capture did not finish")
		quit(3))
	run.call_deferred()


func save() -> void:
	FileAccess.open(out_dir.path_join("data/capture_%s.json" % mode), FileAccess.WRITE).store_string(JSON.stringify(report, "  "))


## Waits (by time, not loop count) until n more frames have really been drawn.
## Occluded macOS windows keep ticking process_frame without drawing, so a loop-count guard runs out in seconds.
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
	var sums := {"draw_visible": 0.0, "draw_shadow": 0.0, "primitives_visible": 0.0, "primitives_shadow": 0.0, "objects_visible": 0.0, "frame_ms": 0.0}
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
		sums.objects_visible += vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_OBJECTS_IN_FRAME)
	var out := {"samples": samples}
	for k in sums:
		out[k] = snappedf(sums[k] / maxi(samples, 1), 0.01)
	return out


func shot(v: Dictionary, fov: float) -> void:
	cam.fov = fov
	cam.look_at_from_position(v.pos, v.at, Vector3.UP)
	var settle := await settle_terrain(30.0)
	var moved_at := Engine.get_frames_drawn()
	await drawn(10)
	var entry := {"id": v.id, "mode": mode, "fov": fov, "pos": [v.pos.x, v.pos.y, v.pos.z], "at": [v.at.x, v.at.y, v.at.z], "terrain_settle_s": settle}
	entry["metrics"] = await measure(24)
	await drawn(2)
	entry["frames_drawn_after_move"] = Engine.get_frames_drawn() - moved_at
	if entry.frames_drawn_after_move < 3:
		# Nothing new reached the screen after the camera moved: the viewport still holds the previous view.
		entry["stale"] = true
		report.views.append(entry)
		save()
		print("VIEW_STALE ", v.id)
		return
	var img := root.get_viewport().get_texture().get_image()
	entry["image_size"] = [img.get_width(), img.get_height()]
	img.save_png(out_dir.path_join("renders/comparison/%s_%s.png" % [v.id, mode]))
	report.views.append(entry)
	save()
	print("VIEW_DONE ", v.id)


func freeze_animation(node: Node) -> void:
	# Interior views are compared pixel by pixel between runs; stop the looping robot arm and sparks.
	node.process_mode = Node.PROCESS_MODE_DISABLED
	for child in node.find_children("*", "AnimationPlayer", true, false):
		(child as AnimationPlayer).pause()
	for child in node.find_children("*", "GPUParticles3D", true, false):
		(child as GPUParticles3D).emitting = false


func run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	intro = (load(PATH) as PackedScene).instantiate() as Node3D
	var t0 := Time.get_ticks_usec()
	root.add_child(intro)
	report["ready_ms"] = (Time.get_ticks_usec() - t0) / 1000.0
	var ext := intro.get_node_or_null("HangarExterior")
	if ext != null and ext.has_method("stats"):
		report["exterior_stats"] = ext.stats()
	terrain = intro.get_node_or_null("MarsTerrain")
	var robot := intro.get_node_or_null("RobotArm")
	if robot:
		freeze_animation(robot)
	if not concept_path.is_empty():
		var t1 := Time.get_ticks_usec()
		var concept := Node3D.new()
		concept.name = "ExteriorConcept"
		concept.set_script(load(concept_path))
		intro.add_child(concept)
		report["concept"] = concept_path
		report["concept_build_ms"] = (Time.get_ticks_usec() - t1) / 1000.0
		if concept.has_method("stats"):
			report["concept_stats"] = concept.stats()
	report["adapter"] = RenderingServer.get_video_adapter_name()
	report["window"] = [DisplayServer.window_get_size().x, DisplayServer.window_get_size().y]
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var ui := intro.get_node_or_null("InspectionUI") as CanvasLayer
	if ui:
		ui.visible = false
	quality = intro.get_node_or_null("Quality")
	if quality:
		if preset >= 0:
			quality.set("_index", preset)
			quality.call("_apply")
		if quality.get("_label"):
			quality.get("_label").visible = false
		var idx: int = quality.get("_index")
		report["quality_preset"] = {"index": idx, "name": quality.get("PRESETS")[idx].name}
	cam = Camera3D.new()
	cam.near = 0.05
	cam.far = 900.0
	intro.add_child(cam)
	cam.make_current()
	if on_top:
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_ALWAYS_ON_TOP, true)
		DisplayServer.window_move_to_foreground()
	report["only"] = only
	report["on_top"] = on_top
	report["first_settle_s"] = await settle_terrain(40.0)
	for v in EXTERIOR:
		if only.is_empty() or only.has(v.id):
			await shot(v, EXTERIOR_FOV)
	for v in INTERIOR:
		if only.is_empty() or only.has(v.id):
			await shot(v, INTERIOR_FOV)
	report["completed"] = true
	save()
	print("CAPTURE_DONE mode=", mode, " undrawn_waits=", report.undrawn_waits)
	quit(0)
