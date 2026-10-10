extends Node

## Two questions the earlier runs got wrong:
##   1. How long is the shader-compilation stall after load?  (that is the real problem)
##   2. With v-sync off, how much GPU headroom does each preset actually have?

func _ready() -> void:
	Engine.max_fps = 0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var q := get_node("Main/Quality")
	q._index = 3                       # worst case: full resolution, SSAO, 6 shadows
	q._apply()

	# 1. time until frame times settle from a cold start
	var t0 := Time.get_ticks_msec()
	var slow_frames := 0
	var settle_ms := -1
	var recent: Array[float] = []
	for f in 900:
		await get_tree().process_frame
		var dt := get_process_delta_time()
		if dt > 0.05:
			slow_frames += 1
		recent.append(dt)
		if recent.size() > 30:
			recent.pop_front()
		if settle_ms < 0 and recent.size() == 30:
			var mx := 0.0
			for r in recent: mx = maxf(mx, r)
			if mx < 0.033:
				settle_ms = Time.get_ticks_msec() - t0
	print("WARMUP 稳定耗时=%d ms  慢帧(>50ms)=%d" % [settle_ms, slow_frames])

	# 2. steady-state cost per preset, v-sync off
	var out: Array = []
	for i in q.PRESETS.size():
		q._index = i
		q._apply()
		for f in 120:
			await get_tree().process_frame
		var t := 0.0
		for f in 200:
			await get_tree().process_frame
			t += get_process_delta_time()
		var ms := t / 200.0 * 1000.0
		var p: Dictionary = q.PRESETS[i]
		print("TRUTH %-4s scale=%.2f shadows=%d  %7.1f fps  %6.2f ms"
			% [p.name, p.scale, p.shadows, 1000.0 / ms, ms])
		out.append({"preset": p.name, "scale": p.scale, "shadows": p.shadows,
			"vsync": "disabled", "fps": snappedf(1000.0 / ms, 0.1),
			"frame_ms": snappedf(ms, 0.01)})
	var fh := FileAccess.open("res://perf_truth.json", FileAccess.WRITE)
	fh.store_string(JSON.stringify({"warmup_ms": settle_ms, "slow_frames": slow_frames,
		"presets": out, "window": [DisplayServer.window_get_size().x,
		DisplayServer.window_get_size().y]}, "  "))
	fh.close()
	get_tree().quit()
