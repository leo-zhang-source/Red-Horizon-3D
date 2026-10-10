extends Node

# SDFGI had to voxelise the whole 260 m Mars terrain and was unusable here. VoxelGI
# can be bounded to the hangar interior, which is the only volume that needs bounce.
func _ready() -> void:
	var main := get_node("Main")
	var vgi := VoxelGI.new()
	vgi.subdiv = VoxelGI.SUBDIV_256
	vgi.size = Vector3(38.0, 17.0, 60.0)
	vgi.position = Vector3(0.0, 7.0, 4.0)
	main.add_child(vgi)
	vgi.owner = main
	for i in 5: await get_tree().process_frame
	var t0 := Time.get_ticks_msec()
	print("BAKE_START size=", vgi.size, " subdiv=", vgi.subdiv)
	vgi.bake(main, false)
	print("BAKE_DONE ms=", Time.get_ticks_msec() - t0, " data=", vgi.data != null)
	if vgi.data == null:
		get_tree().quit(); return
	var err := ResourceSaver.save(vgi.data, "res://hangar_voxelgi.res")
	print("SAVE err=", err)

	var src: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("RH_CAMS")))
	var outdir := OS.get_environment("RH_OUTDIR")
	for shot in src["shots"]:
		var b: Array = shot["basis"]; var o: Array = shot["origin"]
		var cam := Camera3D.new()
		cam.transform = Transform3D(Basis(Vector3(b[0][0],b[0][1],b[0][2]),
			Vector3(b[1][0],b[1][1],b[1][2]), Vector3(b[2][0],b[2][1],b[2][2])),
			Vector3(o[0],o[1],o[2]))
		cam.fov = shot["fov"]; cam.near = 0.05; cam.far = 900.0
		main.add_child(cam); cam.make_current()
		for i in 30: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		print("SHOT %s/%s.png err=%d" % [outdir, shot["file"], img.save_png("%s/%s.png" % [outdir, shot["file"]])])
	get_tree().quit()
