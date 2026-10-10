extends Node

# Godot's AgX crushes the dark, saturated world colour that Blender uses, so the
# sky cannot be matched by scaling energy alone (red clips first). Probe a small
# grid of desaturated warm colours, pick the closest to the Cycles sky, then shoot.
const TARGET := Vector3(200, 175, 160)

func _ready() -> void:
	var src: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("RH_CAMS")))
	var main := get_node("Main")
	var env: Environment = (main.get_node("WorldEnvironment") as WorldEnvironment).environment
	var cams: Array = []
	for shot in src["shots"]:
		var b: Array = shot["basis"]; var o: Array = shot["origin"]
		var c := Camera3D.new()
		c.transform = Transform3D(Basis(Vector3(b[0][0],b[0][1],b[0][2]),
			Vector3(b[1][0],b[1][1],b[1][2]), Vector3(b[2][0],b[2][1],b[2][2])),
			Vector3(o[0],o[1],o[2]))
		c.fov = shot["fov"]; c.near = 0.05; c.far = 900.0
		main.add_child(c); cams.append(c)

	var best := {"err": 1e9}
	cams[3].make_current()
	for base in [Vector3(0.50,0.42,0.38), Vector3(0.62,0.52,0.46),
				 Vector3(0.75,0.63,0.56), Vector3(0.90,0.76,0.68)]:
		for e in [1.0, 1.4, 1.9]:
			env.background_color = Color(base.x, base.y, base.z)
			env.background_energy_multiplier = e
			for i in 10: await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var p := get_viewport().get_texture().get_image().get_pixel(750, 330) * 255.0
			var got := Vector3(p.r, p.g, p.b)
			var err: float = (got - TARGET).length()
			print("probe color=%s e=%-4s -> (%d,%d,%d) err=%.1f" % [base, e, got.x, got.y, got.z, err])
			if err < best["err"]:
				best = {"err": err, "color": base, "e": e, "got": got}
	print("SKY_BEST color=%s energy=%s got=%s err=%.1f" % [best["color"], best["e"], best["got"], best["err"]])

	env.background_color = Color(best["color"].x, best["color"].y, best["color"].z)
	env.background_energy_multiplier = best["e"]
	var outdir := OS.get_environment("RH_OUTDIR")
	for i in src["shots"].size():
		cams[i].make_current()
		for f in 30: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		print("SHOT %s/%s.png err=%d" % [outdir, src["shots"][i]["file"], img.save_png("%s/%s.png" % [outdir, src["shots"][i]["file"]])])
	get_tree().quit()
