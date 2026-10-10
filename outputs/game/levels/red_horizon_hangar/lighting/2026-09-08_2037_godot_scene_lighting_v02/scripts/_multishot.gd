extends Node

func _ready() -> void:
	var src: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string(OS.get_environment("RH_CAMS")))
	var outdir := OS.get_environment("RH_OUTDIR")
	var main := get_node("Main")
	for shot in src["shots"]:
		var cam := Camera3D.new()
		var b: Array = shot["basis"]
		var o: Array = shot["origin"]
		cam.transform = Transform3D(
			Basis(Vector3(b[0][0], b[0][1], b[0][2]),
				  Vector3(b[1][0], b[1][1], b[1][2]),
				  Vector3(b[2][0], b[2][1], b[2][2])),
			Vector3(o[0], o[1], o[2]))
		cam.fov = shot["fov"]
		cam.near = 0.05
		cam.far = 900.0
		main.add_child(cam)
		cam.make_current()
		for i in 30:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		var path := "%s/%s.png" % [outdir, shot["file"]]
		print("SHOT %s err=%d" % [path, img.save_png(path)])
	get_tree().quit()
