extends Node

## Screen-resolution tricks bottom out around 19 ms, which is shadow-map and geometry
## work independent of screen size. Find out how much of that is shadows.

var _lights: Array[Light3D] = []
var _out: Array = []

func _ready() -> void:
	Engine.max_fps = 0
	var env: Environment = (get_node("Main/WorldEnvironment") as WorldEnvironment).environment
	env.ssao_enabled = false
	var vp := get_viewport()
	vp.msaa_3d = Viewport.MSAA_DISABLED
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = 0.75
	for n in get_node("Main").get_children():
		if n is Light3D:
			_lights.append(n)

	# keep = how many shadow casters to leave on, directional first
	for keep in [6, 3, 2, 1, 0]:
		var left: int = keep
		for l in _lights:
			var want: bool = false
			if l is DirectionalLight3D:
				want = left > 0
			elif l.name in ["Mars_Entrance_Key", "Aircraft_Service_Key",
							"West_RoofBreach_Daylight", "Lamp_Area_-9_-7", "Lamp_Area_9_-7"]:
				want = left > 0
			if want:
				left -= 1
			l.shadow_enabled = want
		var ms := await _sample()
		print("SHADOW casters=%d  %6.1f fps  %6.1f ms" % [keep, 1000.0 / ms, ms])
		_out.append({"shadow_casters": keep, "fps": snappedf(1000.0 / ms, 0.1),
			"frame_ms": snappedf(ms, 0.1)})
	var f := FileAccess.open("res://perf_shadow.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(_out, "  "))
	f.close()
	get_tree().quit()

func _sample() -> float:
	for i in 40:
		await get_tree().process_frame
	var t := 0.0
	for i in 150:
		await get_tree().process_frame
		t += get_process_delta_time()
	return t / 150.0 * 1000.0
