extends Node

## Full resolution, one post-process disabled at a time. Avoids multi-line lambdas,
## which is what killed the earlier sweep.

var _env: Environment
var _out: Array = []

func _ready() -> void:
	Engine.max_fps = 0
	_env = (get_node("Main/WorldEnvironment") as WorldEnvironment).environment
	for step in 6:
		_apply(step)
		var ms := await _sample()
		var label: String = ["基线", "关 SSAO", "关 SSAO+MSAA", "关 SSAO+MSAA+辉光",
					  "关 SSAO+MSAA+辉光+雾", "上面全关 + 渲染比例 0.75"][step]
		print("FX %-32s %6.1f fps  %6.1f ms" % [label, 1000.0 / ms, ms])
		_out.append({"config": label, "fps": snappedf(1000.0 / ms, 0.1),
			"frame_ms": snappedf(ms, 0.1)})
	var f := FileAccess.open("res://perf_fx.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(_out, "  "))
	f.close()
	get_tree().quit()


func _apply(step: int) -> void:
	var vp := get_viewport()
	_env.ssao_enabled = step < 1
	vp.msaa_3d = Viewport.MSAA_2X if step < 2 else Viewport.MSAA_DISABLED
	_env.glow_enabled = step < 3
	_env.fog_enabled = step < 4
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = 1.0 if step < 5 else 0.75


func _sample() -> float:
	for i in 40:
		await get_tree().process_frame
	var t := 0.0
	for i in 150:
		await get_tree().process_frame
		t += get_process_delta_time()
	return t / 150.0 * 1000.0
