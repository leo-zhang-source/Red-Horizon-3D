extends Node
# Launch the real main scene with no --resolution override, so the window comes
# from project.godot, and report what the display server actually did.
func _ready() -> void:
	var main := get_node("Main")
	var p := main.get_node_or_null("Player")
	if p:
		p.process_mode = Node.PROCESS_MODE_DISABLED
	for i in 90:
		await get_tree().process_frame
	var t0 := Time.get_ticks_usec()
	var n := 180
	for i in n:
		await get_tree().process_frame
	var ms := float(Time.get_ticks_usec() - t0) / 1000.0 / n
	var vp := get_viewport().get_visible_rect().size
	print("FULLSCREEN mode=%d window=%s viewport=%.0fx%.0f screen=%s avg=%.1f fps (%.2f ms)" % [
		DisplayServer.window_get_mode(), str(DisplayServer.window_get_size()),
		vp.x, vp.y, str(DisplayServer.screen_get_size()), 1000.0 / ms, ms])
	get_tree().quit()
