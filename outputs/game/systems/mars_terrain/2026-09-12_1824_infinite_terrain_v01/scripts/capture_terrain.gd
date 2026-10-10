extends SceneTree
## Windowed capture of the patched F5 hangar (validation copy): screenshots and render counters.
## Mode "after" (default) shows the terrain; "before" removes MarsTerrain so the old slab stays.
## Needs a visible window (macOS skips drawing otherwise): --windowed --resolution 1280x720.
## Usage: godot --path <copy> --windowed --resolution 1280x720 --script <this> -- --out=<batch> [--mode=before]

const PATH := "res://场景/机库开场3D/hangar_intro_3d.tscn"
const MAX_WAIT := 4000
const COMMON := [
	{"id": "01_door_eye", "pos": Vector3(0.0, 1.7, 16.0), "at": Vector3(0.0, 3.0, 120.0)},
	{"id": "02_platform", "pos": Vector3(-5.99, 3.27, -1.91), "at": Vector3(0.0, 3.0, 60.0)},
	{"id": "03_apron_out", "pos": Vector3(0.0, 1.7, 44.0), "at": Vector3(0.0, 6.0, 400.0)},
	{"id": "04_chase_cam", "pos": Vector3(0.0, 6.2, -10.0), "at": Vector3(0.0, 2.4, 3.0)},
	{"id": "05_back_at_hangar", "pos": Vector3(70.0, 28.0, 190.0), "at": Vector3(0.0, 6.0, 0.0)},
]

var out_dir := ""
var mode := "after"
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
	create_timer(420.0).timeout.connect(func():
		report["watchdog_fired"] = true
		save()
		push_error("WATCHDOG: capture did not finish")
		quit(3))
	run.call_deferred()


func save() -> void:
	FileAccess.open(out_dir.path_join("data/capture_%s.json" % mode), FileAccess.WRITE).store_string(JSON.stringify(report, "  "))


func drawn(n: int) -> void:
	var target := Engine.get_frames_drawn() + n
	var guard := 0
	while Engine.get_frames_drawn() < target and guard < MAX_WAIT:
		await process_frame
		guard += 1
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
	var guard := 0
	while samples < n and guard < MAX_WAIT:
		await process_frame
		guard += 1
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


func shot(id: String, pos: Vector3, at: Vector3, folder: String, do_measure: bool) -> void:
	cam.look_at_from_position(pos, at, Vector3.UP)
	var settle := await settle_terrain(30.0)
	await drawn(10)
	var entry := {"id": id, "mode": mode, "pos": [pos.x, pos.y, pos.z], "at": [at.x, at.y, at.z], "terrain_settle_s": settle}
	if terrain:
		entry["terrain"] = terrain.get_stats()
	if do_measure:
		entry["preset_1_mid"] = await measure(24)
	await drawn(2)
	var name := "%s_%s.png" % [id, mode] if folder == "comparison" else "%s.png" % id
	root.get_viewport().get_texture().get_image().save_png(out_dir.path_join("renders/%s/%s" % [folder, name]))
	report.views.append(entry)
	save()
	print("VIEW_DONE ", id)


func find_spot(kind: String) -> Vector3:
	var gen = terrain.generator
	var empty: Array[Vector4] = []
	var best := Vector3.ZERO
	var best_score := -INF
	for j in range(-30, 31):
		for i in range(-30, 31):
			var x := 9000.0 + i * 600.0
			var z := -6000.0 + j * 600.0
			var v: Vector4 = gen.sample(x, z, empty)
			var score: float = {"mountain": v.x, "dunes": v.y * 100.0 - absf(v.x) * 0.2 - v.z * 50.0, "rocky": v.z * 100.0 - maxf(v.x - 90.0, 0.0), "low": -v.x}[kind]
			if score > best_score:
				best_score = score
				best = Vector3(x, v.x, z)
	return best


func run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var packed := load(PATH) as PackedScene
	intro = packed.instantiate() as Node3D
	var t_node = intro.get_node_or_null("MarsTerrain")
	if mode == "before" and t_node:
		intro.remove_child(t_node)
		t_node.free()
	var t0 := Time.get_ticks_usec()
	root.add_child(intro)
	report["ready_ms"] = (Time.get_ticks_usec() - t0) / 1000.0
	terrain = intro.get_node_or_null("MarsTerrain")
	report["adapter"] = RenderingServer.get_video_adapter_name()
	report["window"] = [DisplayServer.window_get_size().x, DisplayServer.window_get_size().y]
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var ui := intro.get_node_or_null("InspectionUI") as CanvasLayer
	if ui:
		ui.visible = false
	quality = intro.get_node_or_null("Quality")
	if quality and quality.get("_label"):
		quality.get("_label").visible = false
	cam = Camera3D.new()
	cam.fov = 75.0
	cam.near = 0.05
	cam.far = 900.0
	intro.add_child(cam)
	cam.make_current()
	report["first_settle_s"] = await settle_terrain(40.0)
	for v in COMMON:
		await shot(v.id, v.pos, v.at, "comparison", true)
	if mode == "after":
		await after_views()
	report["completed"] = true
	save()
	print("CAPTURE_DONE mode=", mode, " undrawn_waits=", report.undrawn_waits)
	quit(0)


func after_views() -> void:
	# MultiMesh transform packing (the headless unit run cannot read MultiMesh buffers).
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = BoxMesh.new()
	mm.instance_count = 1
	var b := Basis.from_euler(Vector3(0.2, 1.1, -0.1)) * Basis.from_scale(Vector3(1.2, 0.5, 0.9))
	mm.set_instance_transform(0, Transform3D(b, Vector3(3, 4, 5)))
	var expect := [b.x.x, b.y.x, b.z.x, 3.0, b.x.y, b.y.y, b.z.y, 4.0, b.x.z, b.y.z, b.z.z, 5.0]
	var got: PackedFloat32Array = mm.buffer
	var ok := got.size() >= 12
	for k in mini(12, got.size()):
		ok = ok and absf(got[k] - expect[k]) < 1e-5
	report["multimesh_layout_ok"] = ok
	await shot("06_overview_300m", Vector3(-240.0, 300.0, -260.0), Vector3(150.0, 0.0, 520.0), "final", true)
	if quality:
		quality.set("_index", 0)
		quality.call("_apply")
		await shot("07_overview_low_preset_no_fog", Vector3(-240.0, 300.0, -260.0), Vector3(150.0, 0.0, 520.0), "final", false)
		quality.set("_index", 1)
		quality.call("_apply")
	for kind in ["dunes", "rocky", "mountain", "low"]:
		var p := find_spot(kind)
		await shot("08_%s" % kind, p + Vector3(-260.0, 120.0, -260.0), p, "final", false)
	var crater_list: Array = terrain.generator.craters_near(5000.0, 5000.0, 9000.0, 9000.0)
	var big: Vector4 = crater_list[0]
	for c in crater_list:
		if c.z > big.z:
			big = c
	var ch: float = terrain.generator.height_at(big.x, big.y)
	await shot("09_crater", Vector3(big.x - big.z * 1.3, ch + big.z * 0.8, big.y - big.z * 1.3), Vector3(big.x, ch, big.y), "final", false)
	for d in [20000.0, 100000.0]:
		var h: float = terrain.generator.height_at(d, d * 0.37)
		await shot("10_far_%dkm" % int(d / 1000.0), Vector3(d, h + 70.0, d * 0.37), Vector3(d + 400.0, h, d * 0.37 + 700.0), "final", true)
	# The hangar and its lights stay at the scene origin, so frame the 1000 km view 3-4 km away from them.
	terrain.shift_origin(Vector3(1000000.0, 0.0, 0.0))
	var hf: float = terrain.height_at(3000.0, 3000.0)
	await shot("11_far_1000km_origin_shift", Vector3(3000.0, hf + 80.0, 3000.0), Vector3(3400.0, hf, 3700.0), "final", true)
	terrain.shift_origin(Vector3(-1000000.0, 0.0, 0.0))
	# Debug view without fog so the four detail rings are readable.
	var env: Environment = intro.get_world_3d().environment
	var fog_was := env.fog_enabled
	env.fog_enabled = false
	terrain._sync_view_and_horizon()
	terrain._material.set_shader_parameter("debug_lod", true)
	await shot("12_lod_rings_debug", Vector3(0.0, 420.0, -420.0), Vector3(0.0, 0.0, 200.0), "final", false)
	terrain._material.set_shader_parameter("debug_lod", false)
	env.fog_enabled = fog_was
	terrain._sync_view_and_horizon()
