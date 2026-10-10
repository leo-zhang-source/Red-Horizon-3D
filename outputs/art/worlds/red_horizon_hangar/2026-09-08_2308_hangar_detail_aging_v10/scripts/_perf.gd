extends Node
# Average frame time over a fixed window, from the player spawn viewpoint, so the
# v02 and v10 scenes are compared on the same camera and resolution.
func _ready() -> void:
	var main := get_node("Main")
	var p := main.get_node_or_null("Player")
	if p:
		p.process_mode = Node.PROCESS_MODE_DISABLED
	var cam := Camera3D.new()
	main.add_child(cam)
	cam.global_position = Vector3(0.20, 1.62, 18.60)
	cam.look_at(Vector3(0.60, 2.40, 2.00), Vector3.UP)
	cam.fov = 37.3
	cam.current = true
	for i in 90:
		await get_tree().process_frame
	var t0 := Time.get_ticks_usec()
	var n := 240
	for i in n:
		await get_tree().process_frame
	var ms := float(Time.get_ticks_usec() - t0) / 1000.0 / n
	print("PERF %s  avg=%.1f fps (%.2f ms)  static_mem=%.1f MB  video_mem=%.1f MB" % [
		OS.get_environment("RH_TAG"), 1000.0 / ms, ms,
		OS.get_static_memory_usage() / 1048576.0,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0])
	get_tree().quit()
