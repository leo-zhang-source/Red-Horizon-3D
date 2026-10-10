extends SceneTree
## v02 batch, headless: 1 km height maps (512 x 512, every 2 m) of the IMPLEMENTED generator at the plan
## batch's r4 origins. Used twice: the 2-D repetition check, and a bit-for-bit comparison with the approved
## prototype maps (new_*_r4.f32). v01 maps are copied from the plan batch by the runner.
## Usage: godot --headless --path <v02 copy> --script <this> -- <out dir>

const Settings := preload("res://场景/火星地表/mars_terrain_settings.gd")
const Generator := preload("res://场景/火星地表/mars_terrain_generator.gd")
const N := 512
const STEP := 2.0
const ORIGINS := {"new_badland_v02": Vector2(2338.0, -3612.0), "new_dune_site_v02": Vector2(-14912.0, -16512.0), "new_slickrock_v02": Vector2(6388.0, -4512.0)}
const OLD := {"old_badland_site": Vector2(2338.0, -3612.0), "old_dune_site": Vector2(-14912.0, -16512.0)}


func _initialize() -> void:
	create_timer(300.0).timeout.connect(func():
		push_error("WATCHDOG: heightmap export did not finish")
		quit(3))
	var out: String = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(out)
	var gen = Generator.new(load("res://场景/火星地表/default_mars_terrain.tres") as Settings)
	var meta := {"tag": "v02"}
	for name in ORIGINS:
		var o: Vector2 = ORIGINS[name]
		var craters: Array[Vector4] = gen.craters_near(o.x, o.y, o.x + N * STEP, o.y + N * STEP)
		var buf := PackedFloat32Array()
		buf.resize(N * N)
		var t0 := Time.get_ticks_msec()
		for j in N:
			for i in N:
				buf[j * N + i] = gen.sample(o.x + i * STEP, o.y + j * STEP, craters).x
		FileAccess.open(out.path_join("%s.f32" % name), FileAccess.WRITE).store_buffer(buf.to_byte_array())
		meta[name] = {"x0": o.x, "z0": o.y, "n": N, "step": STEP, "ms": Time.get_ticks_msec() - t0}
	for name in OLD:
		var o: Vector2 = OLD[name]
		meta[name] = {"x0": o.x, "z0": o.y, "n": N, "step": STEP, "source": "plan batch v01 map"}
	FileAccess.open(out.path_join("heightmaps_v02.json"), FileAccess.WRITE).store_string(JSON.stringify(meta, "  "))
	print("EXPORT_DONE")
	quit(0)
