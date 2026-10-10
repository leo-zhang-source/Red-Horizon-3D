extends SceneTree
## Plan batch, headless: 1 km height maps (512 × 512, every 2 m) for the 2-D repetition analysis.
## v01 and the prototype at v01's sandiest spot (the dune field), plus prototype badland and slickrock spots.
## Writes <out>/<name>.f32 (little-endian float32, row = z) and <out>/heightmaps.json.
## Usage: godot --headless --path <plan copy> --script res://_plan/export_heightmaps.gd -- <out dir> [tag]

const Settings := preload("res://场景/火星地表/mars_terrain_settings.gd")
const OldGen := preload("res://场景/火星地表/mars_terrain_generator.gd")
const NewGen := preload("res://_plan/zion_generator.gd")
const N := 512
const STEP := 2.0


func grid(gen, x0: float, z0: float, path: String) -> Dictionary:
	var empty: Array[Vector4] = []
	var buf := PackedFloat32Array()
	buf.resize(N * N)
	var craters: Array[Vector4] = gen.craters_near(x0, z0, x0 + N * STEP, z0 + N * STEP)
	var t0 := Time.get_ticks_msec()
	for j in N:
		for i in N:
			buf[j * N + i] = gen.sample(x0 + i * STEP, z0 + j * STEP, craters).x
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_buffer(buf.to_byte_array())
	return {"x0": x0, "z0": z0, "n": N, "step": STEP, "ms": Time.get_ticks_msec() - t0}


func _initialize() -> void:
	create_timer(600.0).timeout.connect(func():
		push_error("WATCHDOG: heightmap export did not finish")
		quit(3))
	var args := OS.get_cmdline_user_args()
	var out: String = args[0]
	var tag: String = args[1] if args.size() > 1 else "r1"
	DirAccess.make_dir_recursive_absolute(out)
	var s: Settings = load("res://场景/火星地表/default_mars_terrain.tres")
	var old = OldGen.new(s)
	var new = NewGen.new(s)
	var empty: Array[Vector4] = []
	# v01's sandiest spot on the 400 m probe grid (probe.json dune_line.at).
	var dune := Vector2(-14400.0, -16000.0)
	var spots := {"badland": Vector2.ZERO, "slickrock": Vector2.ZERO}
	var best := {"badland": -INF, "slickrock": -INF}
	for j in range(-20, 21):
		for i in range(-20, 21):
			var x := 6000.0 + i * 450.0
			var z := 5000.0 + j * 450.0
			var w: Vector4 = new.landform_weights(x, z)
			var sb := w.x - w.z - w.w
			var ss := w.y - w.z - w.w
			if sb > best.badland:
				best.badland = sb
				spots.badland = Vector2(x, z)
			if ss > best.slickrock:
				best.slickrock = ss
				spots.slickrock = Vector2(x, z)
	var half := N * STEP * 0.5
	var meta := {"tag": tag}
	meta["old_dune_site"] = grid(old, dune.x - half, dune.y - half, out.path_join("old_dune_site.f32"))
	meta["new_dune_site_%s" % tag] = grid(new, dune.x - half, dune.y - half, out.path_join("new_dune_site_%s.f32" % tag))
	meta["new_badland_%s" % tag] = grid(new, spots.badland.x - half, spots.badland.y - half, out.path_join("new_badland_%s.f32" % tag))
	meta["new_slickrock_%s" % tag] = grid(new, spots.slickrock.x - half, spots.slickrock.y - half, out.path_join("new_slickrock_%s.f32" % tag))
	meta["old_badland_site"] = grid(old, spots.badland.x - half, spots.badland.y - half, out.path_join("old_badland_site.f32"))
	FileAccess.open(out.path_join("heightmaps_%s.json" % tag), FileAccess.WRITE).store_string(JSON.stringify(meta, "  "))
	print("EXPORT_DONE")
	quit(0)
