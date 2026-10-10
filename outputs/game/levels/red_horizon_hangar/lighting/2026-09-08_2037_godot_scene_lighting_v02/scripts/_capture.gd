extends Node

# Uses the shot list, not main.tscn's own camera: the project viewport and the
# scoring resolution differ, and a mismatched fov silently changes the framing.
func _ready() -> void:
	var src: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("RH_CAMS")))
	var shot: Dictionary = src["shots"][0]
	var main := get_node("Main")
	var b: Array = shot["basis"]; var o: Array = shot["origin"]
	var cam := Camera3D.new()
	cam.transform = Transform3D(Basis(Vector3(b[0][0], b[0][1], b[0][2]),
		Vector3(b[1][0], b[1][1], b[1][2]), Vector3(b[2][0], b[2][1], b[2][2])),
		Vector3(o[0], o[1], o[2]))
	cam.fov = shot["fov"]; cam.near = 0.05; cam.far = 900.0
	main.add_child(cam); cam.make_current()
	for i in 45:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	print("CAPTURE fov=%.2f err=%d %dx%d" % [cam.fov, img.save_png(OS.get_environment("RH_SHOT")),
		img.get_width(), img.get_height()])
	get_tree().quit()
