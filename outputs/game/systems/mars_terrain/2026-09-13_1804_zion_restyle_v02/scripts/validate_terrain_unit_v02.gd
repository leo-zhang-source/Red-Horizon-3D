extends SceneTree
## v02 (Zion) headless checks for MarsTerrainGenerator, adapted from the v01 batch (section 6 rewritten): determinism, threads, seeds, seams, skirts,
## non-repetition, landform coverage, flat zones, height_at, MultiMesh layout, timing.
## Usage: godot --headless --path <validation copy> --script <this> -- <out.json>

const Settings := preload("res://场景/火星地表/mars_terrain_settings.gd")
const Generator := preload("res://场景/火星地表/mars_terrain_generator.gd")

var checks := 0
var failures: Array[String] = []
var report := {}


class ChunkTask:
	extends RefCounted
	var gen
	var coord: Vector2i
	var result: Dictionary
	func run() -> void:
		result = gen.build_chunk(coord.x, coord.y, 0, true)


func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures.append(message)
		push_error("CHECK FAILED: " + message)


func edge(data: Dictionary, n: int, side: String) -> PackedFloat32Array:
	var v: PackedVector3Array = data.vertices
	var out := PackedFloat32Array()
	for k in n + 1:
		var idx: int = {"east": k * (n + 1) + n, "west": k * (n + 1), "south": n * (n + 1) + k, "north": k}[side]
		out.append(v[idx].y)
	return out


func _initialize() -> void:
	# A script error aborts _initialize without quitting; never hang until the wrapper timeout.
	create_timer(240.0).timeout.connect(func():
		push_error("WATCHDOG: unit checks did not finish")
		quit(3))
	var s: Settings = load("res://场景/火星地表/default_mars_terrain.tres")
	check(s.world_seed == 20260912 and s.replace_hangar_patch, "default settings: seed 20260912, replace old patch")
	var a := Generator.new(s)
	var b := Generator.new(s)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7

	# 1. Determinism across instances.
	var same := true
	for c in [Vector2i(0, 0), Vector2i(3, -2), Vector2i(-7, 5), Vector2i(40, 12), Vector2i(-1500, 800), Vector2i(7800, -7800)]:
		for lod in [0, 3]:
			var da: Dictionary = a.build_chunk(c.x, c.y, lod, lod == 0)
			var db: Dictionary = b.build_chunk(c.x, c.y, lod, lod == 0)
			same = same and da.vertices == db.vertices and da.normals == db.normals and da.colors == db.colors
			if lod == 0:
				same = same and da.rocks.buffers == db.rocks.buffers and da.rocks.variants == db.rocks.variants
	check(same, "same seed -> bit-identical chunks, colours and rocks")

	# 2. Threads give the same result as the main thread.
	var tasks := []
	for k in 16:
		var t := ChunkTask.new()
		t.gen = a
		t.coord = Vector2i(k * 3 - 20, 11 - k)
		t.set_meta("id", WorkerThreadPool.add_task(t.run))
		tasks.append(t)
	var thread_same := true
	for t in tasks:
		WorkerThreadPool.wait_for_task_completion(t.get_meta("id"))
		var ref: Dictionary = b.build_chunk(t.coord.x, t.coord.y, 0, true)
		thread_same = thread_same and t.result.vertices == ref.vertices and t.result.colors == ref.colors
	check(thread_same, "WorkerThreadPool results identical to single-thread")

	# 3. Another seed is a different world.
	var c2 := Generator.new(s, 20260913)
	var diff := 0.0
	for k in 1500:
		var x := rng.randf_range(-50000.0, 50000.0)
		var z := rng.randf_range(-50000.0, 50000.0)
		diff += absf(a.height_at(x, z) - c2.height_at(x, z))
	report["seed_mean_abs_diff_m"] = diff / 1500.0
	check(diff / 1500.0 > 5.0, "seed 20260913 differs from 20260912 (mean |dh| > 5 m)")

	# 4. Seams: same-LOD edges identical; cross-LOD gaps covered by skirts.
	var seams_ok := true
	var worst_gap := {}
	for base in [Vector2i(50, 50), Vector2i(-300, 120), Vector2i(900, -40), Vector2i(12, -9)]:
		for lod in 4:
			var n: int = a.resolutions[lod]
			var here: Dictionary = a.build_chunk(base.x, base.y, lod, false)
			var east: Dictionary = a.build_chunk(base.x + 1, base.y, lod, false)
			var south: Dictionary = a.build_chunk(base.x, base.y + 1, lod, false)
			seams_ok = seams_ok and edge(here, n, "east") == edge(east, n, "west") and edge(here, n, "south") == edge(south, n, "north")
		for lod in 3:
			var fine_n: int = a.resolutions[lod]
			var fine := edge(a.build_chunk(base.x, base.y, lod, false), fine_n, "east")
			var coarse := edge(a.build_chunk(base.x + 1, base.y, lod + 1, false), fine_n / 2, "west")
			var gap := 0.0
			for k in fine_n / 2:
				seams_ok = seams_ok and fine[2 * k] == coarse[k]
				gap = maxf(gap, absf(fine[2 * k + 1] - (coarse[k] + coarse[k + 1]) * 0.5))
			var key := "lod%d_%d" % [lod, lod + 1]
			worst_gap[key] = maxf(worst_gap.get(key, 0.0), gap)
	report["worst_cross_lod_gap_m"] = worst_gap
	check(seams_ok, "neighbouring chunk edges match exactly (same LOD and shared cross-LOD points)")
	for lod in 3:
		check(worst_gap["lod%d_%d" % [lod, lod + 1]] < a.skirt_depth(lod), "skirt of LOD%d deeper than worst LOD%d/%d gap" % [lod, lod, lod + 1])

	# 5. No repeats: far-apart patches never match; no strong periodicity along a 262 km transect.
	var patches := []
	for k in 240:
		var d: Dictionary = a.build_chunk(rng.randi_range(-7800, 7800), rng.randi_range(-7800, 7800), 3, false)
		var v: PackedVector3Array = d.vertices
		var hs := PackedFloat32Array()
		var mean := 0.0
		for q in 81:
			hs.append(v[q].y)
			mean += v[q].y / 81.0
		for q in 81:
			hs[q] -= mean
		patches.append(hs)
	var min_rms := INF
	for i in patches.size():
		for j in range(i + 1, patches.size()):
			var acc := 0.0
			var p: PackedFloat32Array = patches[i]
			var q2: PackedFloat32Array = patches[j]
			for k in 81:
				acc += (p[k] - q2[k]) * (p[k] - q2[k])
			min_rms = minf(min_rms, sqrt(acc / 81.0))
	report["min_pairwise_rms_m_of_240_patches"] = min_rms
	check(min_rms > 0.3, "240 far-apart chunks are all different (min RMS > 0.3 m)")
	var line := PackedFloat32Array()
	var lmean := 0.0
	for k in 4096:
		var h := a.height_at(k * 64.0 + 20000.0, 12345.0)
		line.append(h)
		lmean += h / 4096.0
	var var0 := 0.0
	for k in 4096:
		line[k] -= lmean
		var0 += line[k] * line[k]
	var max_corr := -1.0
	for lag in range(32, 2048, 16):
		var acc := 0.0
		for k in 4096 - lag:
			acc += line[k] * line[k + lag]
		max_corr = maxf(max_corr, acc / var0 * 4096.0 / (4096 - lag))
	report["transect_max_autocorr_lag_2_to_131km"] = max_corr
	check(max_corr < 0.9, "no periodic repeat along a 262 km transect (autocorrelation < 0.9)")

	# 6. Landform coverage over a 400 km square (v02 Zion landforms; v01 checked dune seas and mountains).
	var badland := 0
	var slickrock := 0
	var mesa := 0
	var high := 0
	var hmin := INF
	var hmax := -INF
	var empty: Array[Vector4] = []
	for k in 12000:
		var x := rng.randf_range(-200000.0, 200000.0)
		var z := rng.randf_range(-200000.0, 200000.0)
		var v := a.sample(x, z, empty)
		var w: Vector4 = a.landform_weights(x, z)
		hmin = minf(hmin, v.x)
		hmax = maxf(hmax, v.x)
		badland += 1 if w.x > 0.5 else 0
		slickrock += 1 if w.y > 0.5 else 0
		mesa += 1 if w.z > 0.3 else 0
		high += 1 if v.x > 60.0 else 0
	var craters := a.craters_near(-10000.0, -10000.0, 10000.0, 10000.0)
	report["coverage"] = {"badland": badland / 12000.0, "slickrock": slickrock / 12000.0, "mesa": mesa / 12000.0,
		"above_60m": high / 12000.0, "height_range_m": [hmin, hmax], "craters_per_100km2": craters.size() / 4.0}
	check(badland > 1800 and slickrock > 1800, "badland and slickrock regions each cover >= 15% of the map")
	check(mesa > 600, "mesas exist on >= 5% of the map")
	check(high > 60, "high ground exists (> 0.5% above 60 m)")
	check(hmin > -300.0 and hmax < 500.0, "height range stays within -300..500 m")
	check(craters.size() > 150 and craters.size() < 1500, "a few faint craters: 0.4-3.8 per km2 (%d in 400 km2)" % craters.size())
	var deepest := 0.0
	for c in craters:
		deepest = maxf(deepest, c.w)
	check(deepest <= 0.12 + 1e-6, "crater depth factor <= 0.12 (v01 used 0.3)")

	# 7. Flat zones around the hangar and in front of the door.
	var worst_flat := 0.0
	for zone in s.flat_zones:
		var x := zone.position.x
		while x <= zone.end.x:
			var z := zone.position.y
			while z <= zone.end.y:
				worst_flat = maxf(worst_flat, absf(a.height_at(x, z) - s.flat_height))
				z += 2.0
			x += 2.0
	report["flat_zone_max_dev_m"] = worst_flat
	check(worst_flat < 0.001, "flat zones are exactly flat_height (-0.2 m)")
	var near_max := 0.0
	for k in 600:
		var ang := rng.randf() * TAU
		var r := rng.randf_range(150.0, 400.0)
		near_max = maxf(near_max, absf(a.height_at(cos(ang) * r, sin(ang) * r)))
	report["max_abs_height_150_400m_from_hangar"] = near_max
	check(near_max < 60.0, "hangar sits in a calm basin (|h| < 60 m within 400 m)")

	# 8. height_at equals chunk vertices.
	var lod0: Dictionary = a.build_chunk(5, -3, 0, false)
	var worst_api := 0.0
	for k in 60:
		var idx := rng.randi_range(0, 65 * 65 - 1)
		var vtx: Vector3 = lod0.vertices[idx]
		worst_api = maxf(worst_api, absf(a.height_at(5 * 128.0 + vtx.x, -3 * 128.0 + vtx.z) - vtx.y))
	report["height_at_vs_vertex_max_m"] = worst_api
	check(worst_api < 0.001, "height_at() matches generated vertices")

	# 9. MultiMesh buffer layout used for rocks.
	if DisplayServer.get_name() == "headless":
		# The dummy renderer keeps no MultiMesh buffer; the capture run checks the layout instead.
		report["multimesh_layout"] = "skipped in headless; verified in the windowed capture run"
	else:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.instance_count = 1
		var basis := Basis.from_euler(Vector3(0.2, 1.1, -0.1)) * Basis.from_scale(Vector3(1.2, 0.5, 0.9))
		var origin := Vector3(3, 4, 5)
		mm.set_instance_transform(0, Transform3D(basis, origin))
		var expect := PackedFloat32Array([basis.x.x, basis.y.x, basis.z.x, origin.x, basis.x.y, basis.y.y, basis.z.y, origin.y, basis.x.z, basis.y.z, basis.z.z, origin.z])
		var got := mm.buffer
		var layout_ok := got.size() >= 12
		for k in mini(12, got.size()):
			layout_ok = layout_ok and absf(got[k] - expect[k]) < 1e-5
		check(layout_ok, "rock MultiMesh buffer layout matches Godot's transform packing")
	var rock_total := 0
	for k in 30:
		var r: Dictionary = a.build_chunk(rng.randi_range(-500, 500), rng.randi_range(-500, 500), 0, true).rocks
		rock_total += (r.buffers[0].size() + r.buffers[1].size()) / 16
	report["rocks_per_lod0_chunk_mean"] = rock_total / 30.0
	check(rock_total / 30.0 > 5.0 and rock_total / 30.0 < 80.0, "rocks per chunk within 5..80")

	# 10. Old-patch mode sinks terrain under the kept slab.
	var keep := s.duplicate() as Settings
	keep.replace_hangar_patch = false
	var g2 := Generator.new(keep)
	check(absf(g2.height_at(60.0, 150.0) - (keep.old_patch_top - 0.4)) < 0.01, "keep mode: terrain hidden 0.4 m under the old slab")
	check(absf(g2.height_at(-130.0, 100.0) - (keep.old_patch_top - 0.03)) < 0.01, "keep mode: 3 cm below the slab at its edge")

	# 11. Single-thread timing per LOD.
	var timing := {}
	for lod in 4:
		var ts := []
		for k in 5:
			ts.append(a.build_chunk(20 + k, 31, lod, lod <= 1).ms)
		ts.sort()
		timing["lod%d_ms" % lod] = ts[2]
	report["build_ms_median"] = timing
	var t_h := Time.get_ticks_usec()
	for k in 4000:
		a.height_at(rng.randf_range(-20000.0, 20000.0), rng.randf_range(-20000.0, 20000.0))
	report["height_at_us"] = (Time.get_ticks_usec() - t_h) / 4000.0

	report["checks"] = checks
	report["failures"] = failures
	var out_path: String = OS.get_cmdline_user_args()[0]
	FileAccess.open(out_path, FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
	print("UNIT_RESULT=", JSON.stringify({"checks": checks, "failures": failures}))
	quit(0 if failures.is_empty() else 1)
