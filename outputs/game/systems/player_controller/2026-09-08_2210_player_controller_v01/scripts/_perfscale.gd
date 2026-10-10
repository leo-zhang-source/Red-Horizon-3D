extends Node

## If frame time barely moves as the 3D render resolution drops, the cost is draw
## calls / vertex work, not pixels -- and resolution tricks will not save us.

var _steps := [1.0, 0.75, 0.5, 0.25]
var _out: Array = []

func _ready() -> void:
	Engine.max_fps = 0
	var vp := get_viewport()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	for s in _steps:
		vp.scaling_3d_scale = s
		for i in 40:
			await get_tree().process_frame
		var t := 0.0
		for i in 150:
			await get_tree().process_frame
			t += get_process_delta_time()
		var ms := t / 150.0 * 1000.0
		var calls: int = int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		print("SCALE %.2f  %6.1f fps  %6.1f ms  drawcalls=%d  render=%dx%d"
			% [s, 1000.0 / ms, ms, calls,
			   int(vp.get_visible_rect().size.x * s), int(vp.get_visible_rect().size.y * s)])
		_out.append({"scale": s, "fps": snappedf(1000.0 / ms, 0.1),
			"frame_ms": snappedf(ms, 0.1), "draw_calls": calls})
	# Occlusion culling is the other lever indoors.
	var f := FileAccess.open("res://perf_scale.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(_out, "  "))
	f.close()
	get_tree().quit()
