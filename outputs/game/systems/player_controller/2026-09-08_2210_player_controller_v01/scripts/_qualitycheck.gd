extends Node

## Earlier numbers were wrong: sampling started 40 frames after load, while Godot was
## still compiling shaders for 39 materials across shadow and depth passes. Warm up
## until frame times actually settle, then measure.

func _ready() -> void:
	Engine.max_fps = 0
	var q := get_node("Main/Quality")
	# Touch every preset once so all shader variants compile before any measurement.
	for i in q.PRESETS.size():
		q._index = i
		q._apply()
		for f in 90:
			await get_tree().process_frame
	var out: Array = []
	for i in q.PRESETS.size():
		q._index = i
		q._apply()
		await _wait_stable()
		var t := 0.0
		for f in 200:
			await get_tree().process_frame
			t += get_process_delta_time()
		var ms := t / 200.0 * 1000.0
		var p: Dictionary = q.PRESETS[i]
		print("QUALITY %-4s scale=%.2f shadows=%d  %7.1f fps  %6.2f ms"
			% [p.name, p.scale, p.shadows, 1000.0 / ms, ms])
		out.append({"preset": p.name, "scale": p.scale, "shadows": p.shadows,
			"ssao": p.ssao, "msaa": p.msaa, "fps": snappedf(1000.0 / ms, 0.1),
			"frame_ms": snappedf(ms, 0.01)})
	var fh := FileAccess.open("res://quality_perf.json", FileAccess.WRITE)
	fh.store_string(JSON.stringify(out, "  "))
	fh.close()
	q._index = 1
	q._apply()
	for f in 60:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(OS.get_environment("RH_SHOT"))
	print("SHOT %dx%d" % [img.get_width(), img.get_height()])
	get_tree().quit()


## Wait until 30 consecutive frames stay within 15% of their running mean.
func _wait_stable() -> void:
	var recent: Array[float] = []
	for f in 400:
		await get_tree().process_frame
		recent.append(get_process_delta_time())
		if recent.size() > 30:
			recent.pop_front()
		if recent.size() == 30:
			var mean := 0.0
			for r in recent: mean += r
			mean /= 30.0
			var spread := 0.0
			for r in recent: spread = maxf(spread, absf(r - mean))
			if spread < mean * 0.15:
				return
