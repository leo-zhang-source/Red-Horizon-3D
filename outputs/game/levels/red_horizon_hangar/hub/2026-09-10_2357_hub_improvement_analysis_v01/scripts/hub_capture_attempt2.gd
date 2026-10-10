extends Node
## Analysis-only capture for the hub-improvement study (attempt 2).
## Runs inside a scratch copy of godot_project: loads the unchanged F5 hub scene,
## renders fixed viewpoints and records render counters. Writes only under --out=<batch>.
##
## Attempt 1 stalled after two views: it awaited RenderingServer.frame_post_draw, which
## never fires while macOS reports the window occluded (the engine skips drawing). This
## version only counts frames that were actually drawn and caps every wait, so it cannot hang.

const HUB := "res://场景/机库开场3D/hangar_intro_3d.tscn"
## Godot coordinates: +Z points toward the main hangar door, +X is the control-room side.
const VIEWS := [
	{"id": "01_spawn_forward", "pos": Vector3(-6.8, 1.70, 6.6), "at": Vector3(-6.8, 1.70, 0.0), "hud": true},
	{"id": "02_spawn_right", "pos": Vector3(-6.8, 1.70, 6.6), "at": Vector3(10.0, 1.70, 6.6), "hud": true},
	{"id": "03_spawn_back", "pos": Vector3(-6.8, 1.70, 6.6), "at": Vector3(-6.8, 1.70, 20.0), "hud": true},
	{"id": "04_spawn_left", "pos": Vector3(-6.8, 1.70, 6.6), "at": Vector3(-20.0, 1.70, 6.6), "hud": true},
	{"id": "05_boarding_spot", "pos": Vector3(-5.99, 3.27, -1.91), "at": Vector3(6.0, 3.3, -3.0), "hud": false},
	{"id": "06_toolbench", "pos": Vector3(-10.0, 1.70, 0.8), "at": Vector3(-10.0, 1.2, -3.8), "hud": false},
	{"id": "07_controlroom_console", "pos": Vector3(9.0, 6.82, -10.9), "at": Vector3(9.0, 6.2, -6.0), "hud": false},
	{"id": "08_controlroom_entry", "pos": Vector3(13.9, 6.82, -3.0), "at": Vector3(12.5, 6.6, -10.3), "hud": false},
	{"id": "09_east_stair_approach", "pos": Vector3(6.0, 1.70, 18.0), "at": Vector3(14.0, 3.0, 8.0), "hud": false},
	{"id": "10_door_vista", "pos": Vector3(0.0, 1.70, 16.0), "at": Vector3(0.0, 3.0, 60.0), "hud": false},
	{"id": "11_return_from_door", "pos": Vector3(0.0, 1.70, 27.0), "at": Vector3(0.0, 3.0, -10.0), "hud": false},
	{"id": "12_stores_corner", "pos": Vector3(-7.0, 1.70, -14.0), "at": Vector3(-13.0, 1.5, -24.0), "hud": false},
	{"id": "13_overview_high", "pos": Vector3(15.0, 11.0, 24.0), "at": Vector3(-2.0, 1.0, -8.0), "hud": false},
]
const MEASURE_KEYS := ["draw_visible", "draw_shadow", "objects_visible", "objects_shadow",
	"primitives_visible", "primitives_shadow", "gpu_ms", "cpu_ms", "frame_ms"]
const MAX_WAIT_FRAMES := 600

var out_dir := ""
var hub: Node3D
var cam: Camera3D
var quality: Node
var report := {}
var undrawn_waits := 0


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out_dir = arg.substr(6)
	assert(not out_dir.is_empty(), "pass -- --out=<batch dir>")
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	# Watchdog: never leave a window (and the journal lock) hanging if something stalls.
	get_tree().create_timer(200.0, true, false, true).timeout.connect(func():
		printerr("HUB_CAPTURE_TIMEOUT undrawn_waits=", undrawn_waits)
		get_tree().quit(3))
	_run.call_deferred()


func _run() -> void:
	var t0 := Time.get_ticks_usec()
	var packed := load(HUB) as PackedScene
	var t1 := Time.get_ticks_usec()
	hub = packed.instantiate() as Node3D
	var t2 := Time.get_ticks_usec()
	add_child(hub)
	var t3 := Time.get_ticks_usec()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var startup: Array[float] = []
	for i in 150:
		await get_tree().process_frame
		startup.append(snappedf(get_process_delta_time() * 1000.0, 0.1))
	report["load_ms"] = {
		"load_packed_scene": (t1 - t0) / 1000.0,
		"instantiate": (t2 - t1) / 1000.0,
		"ready_incl_main_tscn_lights_collision_robot": (t3 - t2) / 1000.0,
	}
	report["startup_frame_ms"] = startup
	report["startup_frames_over_50ms"] = startup.filter(func(ms): return ms > 50.0).size()
	report["startup_ms_sum_150_frames"] = startup.reduce(func(a, b): return a + b, 0.0)
	report["adapter"] = RenderingServer.get_video_adapter_name() + " / " + RenderingServer.get_video_adapter_api_version()
	var win := DisplayServer.window_get_size()
	report["window_px"] = [win.x, win.y]
	report["scene"] = _scene_stats()
	quality = hub.get_node_or_null("Quality")
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)

	cam = Camera3D.new()
	cam.name = "AnalysisCamera"
	cam.fov = 75.0
	cam.near = 0.05
	cam.far = 900.0
	hub.add_child(cam)
	cam.make_current()
	var views := []
	for v in VIEWS:
		cam.projection = Camera3D.PROJECTION_PERSPECTIVE
		cam.look_at_from_position(v.pos, v.at, Vector3.UP)
		_set_hud(v.hud)
		var entry := {"id": v.id, "pos": [v.pos.x, v.pos.y, v.pos.z], "at": [v.at.x, v.at.y, v.at.z]}
		for preset in [1, 3]:
			_set_preset(preset)
			await _drawn_frames(15)
			entry["preset_%d" % preset] = await _measure(20)
		await _drawn_frames(1)
		get_viewport().get_texture().get_image().save_png(out_dir.path_join("renders/preview/" + v.id + ".png"))
		views.append(entry)
		print("VIEW_DONE ", v.id)
	report["views"] = views

	# Roofless orthographic plan, for layout reading only (not a gameplay view).
	var hidden := 0
	for n in hub.find_children("*", "MeshInstance3D", true, false):
		var nm := String(n.name)
		if nm.begins_with("Roof") or nm.begins_with("Crane") or nm.begins_with("Lamp"):
			if n.visible:
				n.visible = false
				hidden += 1
	report["topdown_hidden_meshes"] = hidden
	_set_hud(false)
	_set_preset(3)
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 40.0
	cam.look_at_from_position(Vector3(0, 40, 0), Vector3(0, 0, 0), Vector3(1, 0, 0))
	await _drawn_frames(20)
	get_viewport().get_texture().get_image().save_png(out_dir.path_join("renders/preview/14_topdown_roofless.png"))

	# What _build_lighting() pays on every load and every R-restart: a full main.tscn instance.
	var m0 := Time.get_ticks_usec()
	var main_inst := (load("res://main.tscn") as PackedScene).instantiate()
	var m1 := Time.get_ticks_usec()
	main_inst.free()
	report["main_tscn_load_instantiate_ms"] = (m1 - m0) / 1000.0
	report["undrawn_waits"] = undrawn_waits
	report["memory_mb"] = {
		"video": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0,
		"texture": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0,
		"buffer": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0,
		"static": Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
	}
	var f := FileAccess.open(out_dir.path_join("data/hub_capture_metrics.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(report, "  "))
	f.close()
	print("HUB_CAPTURE_DONE views=", views.size(), " undrawn_waits=", undrawn_waits)
	get_tree().quit()


## Advance until `n` frames have actually been drawn (bounded; occluded windows skip drawing).
func _drawn_frames(n: int) -> void:
	var target := Engine.get_frames_drawn() + n
	var guard := 0
	while Engine.get_frames_drawn() < target and guard < MAX_WAIT_FRAMES:
		await get_tree().process_frame
		guard += 1
		if not DisplayServer.window_can_draw():
			undrawn_waits += 1


func _measure(n: int) -> Dictionary:
	var vp := get_viewport()
	var rid := vp.get_viewport_rid()
	var sum := {}
	for k in MEASURE_KEYS:
		sum[k] = 0.0
	var samples := 0
	var guard := 0
	var last_drawn := Engine.get_frames_drawn()
	while samples < n and guard < MAX_WAIT_FRAMES:
		await get_tree().process_frame
		guard += 1
		if Engine.get_frames_drawn() == last_drawn:
			undrawn_waits += 1
			continue
		last_drawn = Engine.get_frames_drawn()
		samples += 1
		sum["draw_visible"] += vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
		sum["draw_shadow"] += vp.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
		sum["objects_visible"] += vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_OBJECTS_IN_FRAME)
		sum["objects_shadow"] += vp.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_OBJECTS_IN_FRAME)
		sum["primitives_visible"] += vp.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
		sum["primitives_shadow"] += vp.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
		sum["gpu_ms"] += RenderingServer.viewport_get_measured_render_time_gpu(rid)
		sum["cpu_ms"] += RenderingServer.viewport_get_measured_render_time_cpu(rid)
		sum["frame_ms"] += get_process_delta_time() * 1000.0
	var out := {"samples": samples}
	for k in MEASURE_KEYS:
		out[k] = snappedf(sum[k] / maxi(samples, 1), 0.01)
	return out


func _set_preset(i: int) -> void:
	if quality:
		quality.set("_index", i)
		quality.call("_apply")


func _set_hud(on: bool) -> void:
	var ui := hub.get_node_or_null("InspectionUI") as CanvasLayer
	if ui:
		ui.visible = on
	if quality:
		var label = quality.get("_label")
		if label:
			label.visible = on


func _scene_stats() -> Dictionary:
	var s := {"mesh_instances": 0, "mesh_instances_casting_shadow": 0, "surfaces": 0,
		"lights": 0, "lights_with_shadow_now": 0, "omni": 0, "spot": 0, "directional": 0,
		"trimesh_shapes": 0, "trimesh_faces": 0, "convex_shapes": 0, "label3d": 0, "particles": 0}
	var stack: Array[Node] = [hub]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is MeshInstance3D and (n as MeshInstance3D).mesh:
			var mi := n as MeshInstance3D
			s["mesh_instances"] += 1
			s["surfaces"] += mi.mesh.get_surface_count()
			if mi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
				s["mesh_instances_casting_shadow"] += 1
		elif n is Light3D:
			s["lights"] += 1
			if (n as Light3D).shadow_enabled:
				s["lights_with_shadow_now"] += 1
			if n is OmniLight3D:
				s["omni"] += 1
			elif n is SpotLight3D:
				s["spot"] += 1
			elif n is DirectionalLight3D:
				s["directional"] += 1
		elif n is CollisionShape3D:
			var shape := (n as CollisionShape3D).shape
			if shape is ConcavePolygonShape3D:
				s["trimesh_shapes"] += 1
				s["trimesh_faces"] += (shape as ConcavePolygonShape3D).get_faces().size() / 3
			elif shape is ConvexPolygonShape3D:
				s["convex_shapes"] += 1
		elif n is Label3D:
			s["label3d"] += 1
		elif n is GPUParticles3D or n is CPUParticles3D:
			s["particles"] += 1
		for c in n.get_children():
			stack.append(c)
	return s
