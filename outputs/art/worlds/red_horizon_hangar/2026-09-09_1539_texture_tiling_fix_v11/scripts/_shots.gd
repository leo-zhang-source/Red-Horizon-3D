extends Node

# Same viewpoints as scripts/render_checks.py so Blender and Godot frames line up.
# Blender is Z-up, Godot is Y-up: (x, y, z)_blender -> (x, z, -y)_godot.
const SHOTS := [
	["01_toolwall",  Vector3(-10.05, 1.62, -1.35), Vector3(-10.05, 1.68, -3.62), 42.0],
	["02_bench_top", Vector3(-10.90, 1.72, -2.15), Vector3(-9.85, 1.15, -3.45), 34.0],
	["03_racks",     Vector3(-12.90, 1.85, -18.10), Vector3(-13.20, 1.70, -22.30), 32.0],
	["04_player",    Vector3(0.20, 1.62, 18.60), Vector3(0.60, 2.40, 2.00), 30.0],
	["05_floor",     Vector3(3.40, 1.55, 12.60), Vector3(-1.20, 0.05, 20.50), 34.0],
	["06_damagebay", Vector3(-6.00, 2.60, -9.00), Vector3(-15.50, 3.20, -20.50), 30.0],
	["07_wide",      Vector3(14.20, 8.40, 24.00), Vector3(-2.00, 2.00, -6.00), 26.0],
	["08_door",      Vector3(0.00, 1.62, 26.00), Vector3(0.00, 3.20, 34.00), 30.0],
	["09_cart",      Vector3(-7.20, 1.55, 6.40), Vector3(-9.60, 0.55, 4.30), 36.0],
	["10_aircraft",  Vector3(-3.60, 2.05, 7.20), Vector3(1.60, 2.20, 1.60), 45.0],
	["11_robotarm",  Vector3(4.20, 2.60, -8.20), Vector3(5.40, 1.80, -3.90), 45.0],
	# player-eye views of the long west wall - the surface the tiling complaint is about
	["12_westwall",  Vector3(-6.00, 1.65, 20.00), Vector3(-13.00, 3.00, -2.00), 30.0],
	["13_wallclose", Vector3(-12.60, 1.70, 6.00), Vector3(-17.80, 2.60, 2.00), 40.0],
	["14_wallflat",  Vector3(-13.00, 3.00, -6.00), Vector3(-17.90, 3.00, -6.00), 40.0],
]

func _ready() -> void:
	var out := OS.get_environment("RH_OUTDIR")
	var main := get_node("Main")
	var p := main.get_node_or_null("Player")
	if p:
		p.process_mode = Node.PROCESS_MODE_DISABLED
	var cam := Camera3D.new()
	main.add_child(cam)
	cam.current = true
	var vp := get_viewport().get_visible_rect().size
	var aspect := vp.x / vp.y
	for i in 40:
		await get_tree().process_frame
	for s in SHOTS:
		cam.global_position = s[1]
		cam.look_at(s[2], Vector3.UP)
		# render_checks.py lenses are on a 36 mm sensor; convert to Godot's vertical fov
		var hfov: float = 2.0 * atan(18.0 / float(s[3]))
		cam.fov = rad_to_deg(2.0 * atan(tan(hfov * 0.5) / aspect))
		cam.current = true
		for i in 12:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		var err := img.save_png("%s/%s.png" % [out, s[0]])
		print("SHOT %s err=%d fov=%.1f" % [s[0], err, cam.fov])
	print("SHOTS_DONE")
	get_tree().quit()
