extends Node

## Where does the frame time go at 3420x1932? Toggle one thing at a time at runtime.

var _lights: Array[Light3D] = []
var _shadow_default: Array[bool] = []
var _results: Array = []


func _ready() -> void:
	Engine.max_fps = 0
	var main := get_node("Main")
	for n in main.get_children():
		if n is Light3D:
			_lights.append(n)
			_shadow_default.append((n as Light3D).shadow_enabled)
	var shadow_count := 0
	for s in _shadow_default:
		if s: shadow_count += 1
	print("SETUP lights=%d shadow_casters=%d" % [_lights.size(), shadow_count])

	await _measure("基线（当前配置）", func(): pass)
	await _measure("只留太阳阴影", func(): _shadows_only_directional())
	await _measure("全部关阴影", func(): _all_shadows(false))
	await _measure("关 MSAA", func(): _restore(); get_viewport().msaa_3d = Viewport.MSAA_DISABLED)
	await _measure("3D 渲染比例 0.6", func(): _restore(); _scale(0.6))
	await _measure("比例0.6 + 只留太阳阴影", func(): _scale(0.6); _shadows_only_directional())
	await _measure("比例0.7 + 只留太阳阴影 + 关MSAA", func():
		_scale(0.7); _shadows_only_directional(); get_viewport().msaa_3d = Viewport.MSAA_DISABLED)

	var f := FileAccess.open("res://perf_sweep.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(_results, "  "))
	f.close()
	get_tree().quit()


func _restore() -> void:
	_scale(1.0)
	get_viewport().msaa_3d = Viewport.MSAA_2X
	for i in _lights.size():
		_lights[i].shadow_enabled = _shadow_default[i]


func _scale(v: float) -> void:
	get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	get_viewport().scaling_3d_scale = v


func _all_shadows(on: bool) -> void:
	_restore()
	for l in _lights:
		l.shadow_enabled = on


func _shadows_only_directional() -> void:
	for l in _lights:
		l.shadow_enabled = l is DirectionalLight3D


func _measure(label: String, setup: Callable) -> void:
	_restore()
	setup.call()
	for i in 40:
		await get_tree().process_frame
	var samples: Array[float] = []
	for i in 180:
		await get_tree().process_frame
		samples.append(get_process_delta_time())
	samples.sort()
	var avg := 0.0
	for s in samples: avg += s
	avg /= samples.size()
	var fps := 1.0 / avg
	var calls: float = Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	print("PERF %-30s %6.1f fps  (%.1f ms)  drawcalls=%d" % [label, fps, avg * 1000.0, calls])
	_results.append({"config": label, "fps": snappedf(fps, 0.1),
		"frame_ms": snappedf(avg * 1000.0, 0.1), "draw_calls": int(calls)})
