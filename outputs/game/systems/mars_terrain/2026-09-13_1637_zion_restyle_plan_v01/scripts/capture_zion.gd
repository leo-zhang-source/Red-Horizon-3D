extends SceneTree
## Plan batch: windowed captures of the F5 hangar scene inside the plan copy, v01 terrain vs Zion prototype.
##   --set=chart  albedo swatches on the take-off strip under the unchanged main.tscn light (no fog on swatches)
##   --set=views  hangar comparison views, flight views and landform views
## Runs only in the plan copy (config/name changed). macOS skips drawing hidden windows: keep it visible.
## godot --path <copy> --windowed --resolution 1280x720 --script res://_plan/capture_zion.gd \
##   -- --out=<batch> --mode=<label> --variant=old|new --set=chart|views [--on-top] [--swatches=<json>] [--only=a,b]

const PATH := "res://场景/机库开场3D/hangar_intro_3d.tscn"
const Settings := preload("res://场景/火星地表/mars_terrain_settings.gd")
const OldGen := preload("res://场景/火星地表/mars_terrain_generator.gd")
const NewGen := preload("res://_plan/zion_generator.gd")
const COMPARE := [
	{"id": "01_door_eye", "pos": Vector3(0.0, 1.7, 16.0), "at": Vector3(0.0, 3.0, 120.0)},
	{"id": "03_apron_out", "pos": Vector3(0.0, 1.7, 44.0), "at": Vector3(0.0, 6.0, 400.0)},
	{"id": "05_back_at_hangar", "pos": Vector3(70.0, 28.0, 190.0), "at": Vector3(0.0, 6.0, 0.0)},
	{"id": "06_overview_300m", "pos": Vector3(-240.0, 300.0, -260.0), "at": Vector3(150.0, 0.0, 520.0)},
	{"id": "13_flight_low", "pos": Vector3(40.0, 45.0, 380.0), "at": Vector3(0.0, 15.0, 900.0)},
	{"id": "14_flight_high", "pos": Vector3(-100.0, 180.0, 250.0), "at": Vector3(150.0, 0.0, 1200.0)},
	{"id": "16_side_700m", "pos": Vector3(420.0, 30.0, 520.0), "at": Vector3(900.0, 5.0, 900.0)},
]
const CHART_Z := 214.0
const RAMP := [0.03, 0.06, 0.10, 0.15, 0.20, 0.28, 0.36, 0.45, 0.55, 0.66, 0.80, 1.0]

var out_dir := ""
var mode := "before"
var variant := "old"
var which := "views"
var swatch_path := ""
var palette_path := ""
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
		elif arg.begins_with("--variant="):
			variant = arg.substr(10)
		elif arg.begins_with("--set="):
			which = arg.substr(6)
		elif arg.begins_with("--swatches="):
			swatch_path = arg.substr(11)
		elif arg.begins_with("--palette="):
			palette_path = arg.substr(10)
		elif arg.begins_with("--only="):
			only = arg.substr(7).split(",")
		elif arg == "--on-top":
			on_top = true
	create_timer(600.0).timeout.connect(func():
		report["watchdog_fired"] = true
		save()
		push_error("WATCHDOG: zion capture did not finish")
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


func shot(v: Dictionary, folder: String, fov: float, do_measure: bool) -> Dictionary:
	if not only.is_empty() and not only.has(v.id):
		return {}
	cam.fov = fov
	cam.look_at_from_position(v.pos, v.at, Vector3.UP)
	var settle := await settle_terrain(30.0)
	var moved_at := Engine.get_frames_drawn()
	await drawn(10)
	var entry := {"id": v.id, "mode": mode, "variant": variant, "fov": fov, "pos": [v.pos.x, v.pos.y, v.pos.z], "at": [v.at.x, v.at.y, v.at.z], "terrain_settle_s": settle}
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
		return entry
	var img := root.get_viewport().get_texture().get_image()
	entry["image_size"] = [img.get_width(), img.get_height()]
	entry["file"] = "renders/%s/%s_%s.png" % [folder, v.id, mode]
	img.save_png(out_dir.path_join(entry.file))
	report.views.append(entry)
	save()
	print("VIEW_DONE ", v.id)
	return entry


func run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	if on_top:
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_ALWAYS_ON_TOP, true)
	var packed := load(PATH) as PackedScene
	intro = packed.instantiate() as Node3D
	terrain = intro.get_node_or_null("MarsTerrain")
	if variant == "new" and terrain:
		var rm := ShaderMaterial.new()
		rm.shader = load("res://_plan/zion_rock.gdshader")
		if palette_path != "":
			var pd: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(palette_path))
			NewGen.palette_override = pd
			var rc: Array = pd["rock"]
			rm.set_shader_parameter("albedo_color", Color(float(rc[0]), float(rc[1]), float(rc[2])))
			report["palette"] = palette_path
		terrain.generator_script = load("res://_plan/zion_generator.gd")
		terrain.terrain_shader = load("res://_plan/zion_terrain.gdshader")
		terrain.rock_material_override = rm
	root.add_child(intro)
	report["adapter"] = RenderingServer.get_video_adapter_name()
	report["window"] = [DisplayServer.window_get_size().x, DisplayServer.window_get_size().y]
	report["variant"] = variant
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
	var env: Environment = intro.get_world_3d().environment
	report["environment"] = {"background": [env.background_color.r, env.background_color.g, env.background_color.b], "background_energy": env.background_energy_multiplier,
		"fog_enabled": env.fog_enabled, "fog_density": env.fog_density, "tonemap": env.tonemap_mode, "exposure": env.tonemap_exposure}
	var sun := root.find_child("Mars_LowSun", true, false) as DirectionalLight3D
	if sun:
		var to_sun := sun.global_transform.basis.z.normalized()
		report["sun"] = {"to_sun": [to_sun.x, to_sun.y, to_sun.z], "elevation_deg": rad_to_deg(asin(to_sun.y)), "energy": sun.light_energy, "color": [sun.light_color.r, sun.light_color.g, sun.light_color.b]}
	if which == "chart":
		await chart(sun)
	else:
		await views()
	report["completed"] = true
	save()
	print("CAPTURE_DONE mode=", mode, " undrawn_waits=", report.undrawn_waits)
	quit(0)


func swatch_material(albedo_linear: Color) -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = "shader_type spatial;\nrender_mode cull_disabled, diffuse_burley, specular_schlick_ggx;\nuniform vec3 albedo_lin;\nvoid fragment() {\n\tALBEDO = albedo_lin;\n\tROUGHNESS = 0.93;\n\tSPECULAR = 0.25;\n\tFOG = vec4(0.0);\n}\n"
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("albedo_lin", Vector3(albedo_linear.r, albedo_linear.g, albedo_linear.b))
	return m


func add_patch(center: Vector3, normal: Vector3, albedo_linear: Color, size: float, id: String, list: Array) -> void:
	var mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(size, size)
	mi.mesh = pm
	mi.material_override = swatch_material(albedo_linear)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	intro.add_child(mi)
	var up := normal.normalized()
	var side := Vector3.FORWARD.cross(up)
	if side.length() < 0.01:
		side = Vector3.RIGHT
	side = side.normalized()
	var fwd := up.cross(side).normalized()
	mi.global_transform = Transform3D(Basis(side, up, -fwd).orthonormalized(), center)
	list.append({"id": id, "center": center, "normal": [up.x, up.y, up.z], "albedo_linear": [albedo_linear.r, albedo_linear.g, albedo_linear.b]})


func chart(sun: DirectionalLight3D) -> void:
	var y := -0.2 + 0.03
	var patches := []
	for k in RAMP.size():
		var g: float = RAMP[k]
		add_patch(Vector3(-9.0 + (k % 6) * 3.6, y, CHART_Z + (k / 6) * 3.6), Vector3.UP, Color(g, g, g), 3.0, "gray_%.2f" % g, patches)
	# Slope response for a mid grey: facing the sun, facing away, and sideways, 30° and 60°.
	var flat_sun := Vector3(1, 0, 0)
	if sun:
		flat_sun = Vector3(sun.global_transform.basis.z.x, 0.0, sun.global_transform.basis.z.z).normalized()
	var perp := flat_sun.cross(Vector3.UP).normalized()
	var tilts := [["flat", Vector3.UP], ["sun30", Vector3.UP.rotated(perp, deg_to_rad(-30))], ["sun60", Vector3.UP.rotated(perp, deg_to_rad(-60))],
		["away30", Vector3.UP.rotated(perp, deg_to_rad(30))], ["side30", Vector3.UP.rotated(flat_sun, deg_to_rad(30))], ["side30b", Vector3.UP.rotated(flat_sun, deg_to_rad(-30))]]
	# With swatches, skip the tilt row: on screen it covers the first swatch row (verifypal_r3 outliers).
	for k in (0 if swatch_path != "" else tilts.size()):
		var t: Array = tilts[k]
		add_patch(Vector3(-9.0 + k * 3.6, y + 1.2, CHART_Z + 8.4), t[1], Color(0.36, 0.36, 0.36), 2.6, "tilt_%s" % t[0], patches)
	# Optional candidate albedos (sRGB in the file) on further rows.
	if swatch_path != "":
		var data = JSON.parse_string(FileAccess.get_file_as_string(swatch_path))
		var k := 0
		for sw in data:
			var c := Color(sw.srgb[0], sw.srgb[1], sw.srgb[2]).srgb_to_linear()
			add_patch(Vector3(-9.0 + (k % 6) * 3.6, y, CHART_Z + 12.6 + (k / 6) * 3.6), Vector3.UP, c, 3.0, "sw_%s" % sw.name, patches)
			k += 1
	var rows := int(ceil(patches.size() / 6.0))
	var far_row := 9.0 + maxf(0.0, rows - 3) * 3.6
	var views := [{"id": "chart", "pos": Vector3(0.0, 11.0, CHART_Z - 9.0), "at": Vector3(0.0, -0.2, CHART_Z + far_row * 0.55)}]
	for v in views:
		var entry := await shot(v, "concept", 60.0, false)
		var sp := []
		for p in patches:
			var sc := cam.unproject_position(p.center)
			sp.append({"id": p.id, "screen": [sc.x, sc.y], "albedo_linear": p.albedo_linear, "normal": p.normal})
		entry["viewport_size"] = [root.get_viewport().get_visible_rect().size.x, root.get_viewport().get_visible_rect().size.y]
		entry["patches"] = sp
		save()


func views() -> void:
	for v in COMPARE:
		await shot(v, "comparison", 70.0, true)
	var s: Settings = load("res://场景/火星地表/default_mars_terrain.tres")
	var zg = NewGen.new(s)
	var og = OldGen.new(s)
	var empty: Array[Vector4] = []
	var spots := {}
	for kind in ["badlands", "slickrock", "mesa", "canyon"]:
		var best := Vector2.ZERO
		var best_score := -INF
		for j in range(-24, 25):
			for i in range(-24, 25):
				var x := 6000.0 + i * 470.0
				var z := 5000.0 + j * 470.0
				var w: Vector4 = zg.landform_weights(x, z)
				var score: float = {"badlands": w.x - w.z - w.w, "slickrock": w.y - w.z - w.w, "mesa": w.z - w.w * 0.5 + 0.2 * w.y, "canyon": w.w - w.z}[kind]
				score += zg.hash01(i, j, 77) * 0.01
				if score > best_score:
					best_score = score
					best = Vector2(x, z)
		spots[kind] = best
	var dune := Vector2.ZERO
	var dune_best := -1.0
	for j in range(-24, 25):
		for i in range(-24, 25):
			var v: Vector4 = og.sample(3000.0 + i * 470.0, 3000.0 + j * 470.0, empty)
			if v.y > dune_best:
				dune_best = v.y
				dune = Vector2(3000.0 + i * 470.0, 3000.0 + j * 470.0)
	spots["old_dune_site"] = dune
	var crater: Vector4 = Vector4.ZERO
	for c in zg.craters_near(0.0, 0.0, 30000.0, 30000.0):
		if c.z > crater.z:
			crater = c
	spots["crater"] = Vector2(crater.x, crater.y)
	report["spots"] = {}
	for kind in spots:
		var p: Vector2 = spots[kind]
		report.spots[kind] = [p.x, p.y]
		var hg: float = terrain.height_at(p.x, p.y)
		var close_cam := Vector3(p.x - 50.0, 0.0, p.y - 50.0)
		close_cam.y = maxf(terrain.height_at(close_cam.x, close_cam.z), hg) + 14.0
		await shot({"id": "20_%s_close" % kind, "pos": close_cam, "at": Vector3(p.x, hg + 2.0, p.y)}, "concept", 70.0, false)
		var mid_cam := Vector3(p.x - 240.0, 0.0, p.y - 240.0)
		mid_cam.y = maxf(terrain.height_at(mid_cam.x, mid_cam.z), hg) + 110.0
		await shot({"id": "21_%s_mid" % kind, "pos": mid_cam, "at": Vector3(p.x, hg, p.y)}, "concept", 70.0, false)
