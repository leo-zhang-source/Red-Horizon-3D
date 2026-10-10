extends SceneTree
## Plan batch, headless: v01 generator vs the Zion prototype.
## Chunk build time per LOD, height_at cost (free flight calls it every physics substep), repetition along
## lines (autocorrelation), landform coverage, slope and height spread, curvature percentiles (for the baked
## cavity), crater counts, flat zones, determinism and worker-thread equality.
## Usage: godot --headless --path <plan copy> --script res://_plan/probe_generators.gd -- <out.json>

const Settings := preload("res://场景/火星地表/mars_terrain_settings.gd")
const OldGen := preload("res://场景/火星地表/mars_terrain_generator.gd")
const NewGen := preload("res://_plan/zion_generator.gd")

var report := {}
var failures: Array[String] = []


class ChunkTask:
	extends RefCounted
	var gen
	var coord: Vector2i
	var result: Dictionary
	func run() -> void:
		result = gen.build_chunk(coord.x, coord.y, 0, true)


func check(ok: bool, message: String) -> void:
	if not ok:
		failures.append(message)
		push_error("CHECK FAILED: " + message)


func coords() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for k in 16:
		out.append(Vector2i(k * 7 - 40, 13 - k * 5))
	return out


func time_chunks(gen, lod: int) -> Dictionary:
	var ms: Array[float] = []
	for c in coords():
		var d: Dictionary = gen.build_chunk(c.x, c.y, lod, lod <= 1)
		ms.append(float(d.ms))
	ms.sort()
	var total := 0.0
	for m in ms:
		total += m
	return {"mean_ms": snappedf(total / ms.size(), 0.01), "median_ms": snappedf(ms[ms.size() / 2], 0.01), "max_ms": snappedf(ms[-1], 0.01)}


func time_height_at(gen) -> float:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var pts: Array[Vector2] = []
	for k in 4000:
		pts.append(Vector2(rng.randf_range(-20000.0, 20000.0), rng.randf_range(-20000.0, 20000.0)))
	var t0 := Time.get_ticks_usec()
	var acc := 0.0
	for p in pts:
		acc += gen.height_at(p.x, p.y)
	return snappedf(float(Time.get_ticks_usec() - t0) / pts.size(), 0.01)


## Height profile along a line, detrended with a 400 m moving average; returns the residual.
func profile(gen, x0: float, z0: float, angle: float) -> PackedFloat32Array:
	var empty: Array[Vector4] = []
	var n := 2049
	var raw := PackedFloat32Array()
	raw.resize(n)
	for k in n:
		var t := (k - 1024) * 2.0
		raw[k] = gen.sample(x0 + cos(angle) * t, z0 + sin(angle) * t, empty).x
	var half := 100
	var res := PackedFloat32Array()
	for k in range(half, n - half):
		var s := 0.0
		for q in range(k - half, k + half + 1):
			s += raw[q]
		res.append(raw[k] - s / (2 * half + 1))
	return res


## Highest autocorrelation after the first zero crossing (lags 20-300 m): near 1 = strongly periodic.
func repetition(res: PackedFloat32Array) -> Dictionary:
	var n := res.size()
	var mean := 0.0
	for v in res:
		mean += v
	mean /= n
	var var0 := 0.0
	for v in res:
		var0 += (v - mean) * (v - mean)
	if var0 <= 1e-9:
		return {"peak": 0.0, "lag_m": 0.0, "rms_m": 0.0}
	var crossed := false
	var best := -1.0
	var best_lag := 0
	for lag in range(1, 151):
		var s := 0.0
		for k in n - lag:
			s += (res[k] - mean) * (res[k + lag] - mean)
		var r := s / var0 * n / (n - lag)
		if r < 0.0:
			crossed = true
		if crossed and lag >= 10 and r > best:
			best = r
			best_lag = lag
	return {"peak": snappedf(best, 0.001), "lag_m": best_lag * 2.0, "rms_m": snappedf(sqrt(var0 / n), 0.01)}


func _initialize() -> void:
	create_timer(900.0).timeout.connect(func():
		push_error("WATCHDOG: probe did not finish")
		quit(3))
	var out_path := "user://probe.json"
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_path = args[0]
	var s: Settings = load("res://场景/火星地表/default_mars_terrain.tres")
	var old = OldGen.new(s)
	var new = NewGen.new(s)
	var empty: Array[Vector4] = []

	# 1. Cost.
	report["chunk_ms"] = {"old": {}, "new": {}}
	for lod in 4:
		report.chunk_ms.old["lod%d" % lod] = time_chunks(old, lod)
		report.chunk_ms.new["lod%d" % lod] = time_chunks(new, lod)
	report["height_at_us"] = {"old": time_height_at(old), "new": time_height_at(new)}

	# 2. Repetition: the line through v01's sandiest spot along the wind, then random lines.
	var best := Vector2.ZERO
	var best_sand := -1.0
	for j in range(-40, 41):
		for i in range(-40, 41):
			var v: Vector4 = old.sample(i * 400.0, j * 400.0, empty)
			if v.y > best_sand:
				best_sand = v.y
				best = Vector2(i * 400.0, j * 400.0)
	var wind := deg_to_rad(s.wind_direction_deg)
	var old_res := profile(old, best.x, best.y, wind)
	var new_res := profile(new, best.x, best.y, wind)
	report["dune_line"] = {"at": [best.x, best.y], "angle_deg": s.wind_direction_deg, "old": repetition(old_res), "new": repetition(new_res)}
	# Save 1 km of each residual (every 2 m) for the explainer chart.
	var keep_old := []
	var keep_new := []
	for k in range(0, 500):
		keep_old.append(snappedf(old_res[k + 400], 0.01))
		keep_new.append(snappedf(new_res[k + 400], 0.01))
	report["dune_line_profile_2m"] = {"old": keep_old, "new": keep_new}
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var lines := {"old": [], "new": []}
	for k in 12:
		var x0 := rng.randf_range(-30000.0, 30000.0)
		var z0 := rng.randf_range(-30000.0, 30000.0)
		var a := rng.randf() * PI
		lines.old.append(repetition(profile(old, x0, z0, a)).peak)
		lines.new.append(repetition(profile(new, x0, z0, a)).peak)
	report["random_lines_peak"] = lines

	# 3. Landform coverage, heights, slopes (400 m grid over 60 km).
	var counts := {"badland": 0, "slickrock": 0, "mesa": 0, "canyon": 0}
	var hs := {"old": [], "new": []}
	var steep := {"old": 0, "new": 0}
	var cliff := {"old": 0, "new": 0}
	var total := 0
	for j in range(-75, 75):
		for i in range(-75, 75):
			var x := i * 400.0 + 13.0
			var z := j * 400.0 - 7.0
			var w: Vector4 = new.landform_weights(x, z)
			counts.badland += 1 if w.x > 0.5 else 0
			counts.slickrock += 1 if w.y > 0.5 else 0
			counts.mesa += 1 if w.z > 0.3 else 0
			counts.canyon += 1 if w.w > 0.3 else 0
			for key in ["old", "new"]:
				var g = old if key == "old" else new
				var h0: float = g.sample(x, z, empty).x
				var hx: float = g.sample(x + 2.0, z, empty).x
				var hz: float = g.sample(x, z + 2.0, empty).x
				var slope := Vector2(hx - h0, hz - h0).length() / 2.0
				hs[key].append(h0)
				steep[key] += 1 if slope > 0.35 else 0
				cliff[key] += 1 if slope > 1.0 else 0
			total += 1
	var cover := {}
	for key in counts:
		cover[key] = snappedf(float(counts[key]) / total, 0.001)
	report["new_landform_share"] = cover
	var spread := {}
	for key in ["old", "new"]:
		var arr: Array = hs[key]
		arr.sort()
		spread[key] = {"p1": snappedf(arr[int(arr.size() * 0.01)], 0.1), "p50": snappedf(arr[arr.size() / 2], 0.1), "p99": snappedf(arr[int(arr.size() * 0.99)], 0.1),
			"steep_share": snappedf(float(steep[key]) / total, 0.001), "cliff_share": snappedf(float(cliff[key]) / total, 0.001)}
	report["height_slope"] = spread

	# 4. Curvature percentiles of the prototype per LOD (calibrates CAVITY_REF).
	var curv := {}
	for lod in 4:
		var vals: Array[float] = []
		for c in coords():
			var d: Dictionary = new.build_chunk(c.x + 60, c.y - 30, lod, false)
			var hts: PackedFloat32Array = d.heights
			var n: int = new.resolutions[lod]
			var side := n + 1
			var step: float = new.lod_step(lod)
			for jj in range(1, n):
				for ii in range(1, n):
					var k := jj * side + ii
					vals.append((hts[k - 1] + hts[k + 1] + hts[k - side] + hts[k + side] - 4.0 * hts[k]) / (step * step))
		vals.sort()
		curv["lod%d" % lod] = {"p1": snappedf(vals[int(vals.size() * 0.01)], 0.0001), "p10": snappedf(vals[int(vals.size() * 0.1)], 0.0001), "p50": snappedf(vals[vals.size() / 2], 0.0001),
			"p90": snappedf(vals[int(vals.size() * 0.9)], 0.0001), "p99": snappedf(vals[int(vals.size() * 0.99)], 0.0001)}
	report["new_curvature"] = curv

	# 5. Craters per 100 km² (40 × 40 km box).
	report["craters_per_100km2"] = {"old": snappedf(old.craters_near(-20000, -20000, 20000, 20000).size() / 16.0, 0.1), "new": snappedf(new.craters_near(-20000, -20000, 20000, 20000).size() / 16.0, 0.1)}

	# 6. Flat zones unchanged, determinism, threads.
	var flat_ok := true
	for p in [Vector2(0, 0), Vector2(0, 100), Vector2(-30, 200), Vector2(20, -40)]:
		flat_ok = flat_ok and absf(new.height_at(p.x, p.y) - s.flat_height) < 1e-4 and absf(old.height_at(p.x, p.y) - s.flat_height) < 1e-4
	check(flat_ok, "flat zones stay at flat_height in both generators")
	var new2 = NewGen.new(s)
	var same := true
	for c in [Vector2i(0, 0), Vector2i(-7, 5), Vector2i(7800, -7800)]:
		for lod in [0, 3]:
			var da: Dictionary = new.build_chunk(c.x, c.y, lod, lod == 0)
			var db: Dictionary = new2.build_chunk(c.x, c.y, lod, lod == 0)
			same = same and da.vertices == db.vertices and da.colors == db.colors
	check(same, "prototype: same seed -> identical chunks")
	var tasks := []
	for k in 8:
		var t := ChunkTask.new()
		t.gen = new
		t.coord = Vector2i(k * 3 - 11, 4 - k)
		t.set_meta("id", WorkerThreadPool.add_task(t.run))
		tasks.append(t)
	var thread_same := true
	for t in tasks:
		WorkerThreadPool.wait_for_task_completion(t.get_meta("id"))
		var ref: Dictionary = new2.build_chunk(t.coord.x, t.coord.y, 0, true)
		thread_same = thread_same and t.result.vertices == ref.vertices and t.result.colors == ref.colors
	check(thread_same, "prototype: worker threads == main thread")
	# Chunk seams: shared edges identical between neighbours at LOD0.
	var a0: Dictionary = new.build_chunk(3, 4, 0, false)
	var a1: Dictionary = new.build_chunk(4, 4, 0, false)
	var n0: int = new.resolutions[0]
	var seam := 0.0
	for k in n0 + 1:
		var va: Vector3 = a0.vertices[k * (n0 + 1) + n0]
		var vb: Vector3 = a1.vertices[k * (n0 + 1)]
		seam = maxf(seam, absf(va.y - vb.y))
	check(seam < 1e-4, "prototype: LOD0 seam height difference < 0.1 mm")
	report["seam_max_m"] = seam
	report["failures"] = failures
	FileAccess.open(out_path, FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
	print("PROBE_DONE failures=", failures.size())
	quit(0 if failures.is_empty() else 1)
