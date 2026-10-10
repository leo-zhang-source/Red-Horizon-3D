extends Node
# Frame time of each quality preset at whatever the project's window mode gives us.
func _ready() -> void:
	var main := get_node("Main")
	var p := main.get_node_or_null("Player")
	if p:
		p.process_mode = Node.PROCESS_MODE_DISABLED
	var q = main.get_node_or_null("Quality")
	if q == null:
		for c in main.get_children():
			if c is CanvasLayer and c.has_method("_apply"):
				q = c
	for i in 90:
		await get_tree().process_frame
	for idx in 4:
		q.set("_index", idx)
		q.call("_apply")
		for i in 40:
			await get_tree().process_frame
		var t0 := Time.get_ticks_usec()
		var n := 150
		for i in n:
			await get_tree().process_frame
		var ms := float(Time.get_ticks_usec() - t0) / 1000.0 / n
		var vp := get_viewport().get_visible_rect().size
		print("PRESET %d %-4s window=%s render3d=%.0fx%.0f  %.1f fps (%.2f ms)" % [
			idx, q.get("PRESETS")[idx]["name"], str(DisplayServer.window_get_size()),
			vp.x * q.get("PRESETS")[idx]["scale"], vp.y * q.get("PRESETS")[idx]["scale"],
			1000.0 / ms, ms])
	get_tree().quit()
