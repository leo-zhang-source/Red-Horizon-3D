extends SceneTree
## Feasibility benchmark for the infinite Mars terrain plan. Not game code.
## Measures GDScript height sampling, chunk building per LOD, WorkerThreadPool
## throughput and determinism, and main-thread ArrayMesh / HeightMapShape3D cost.

const CHUNK_SIZE := 128.0
var out_path := ""


class TerrainProto:
	extends RefCounted
	var base: FastNoiseLite
	var warp_x: FastNoiseLite
	var warp_z: FastNoiseLite
	var mountain: FastNoiseLite
	var mountain_mask: FastNoiseLite
	var dune_warp: FastNoiseLite
	var dune_amp: FastNoiseLite
	var mesa: FastNoiseLite
	var canyon: FastNoiseLite
	var sand_field: FastNoiseLite
	var rug_field: FastNoiseLite
	var detail: FastNoiseLite
	var craters: Array = []

	func _init(s: int) -> void:
		base = _n(s + 1, 1.0 / 2500.0, 5)
		warp_x = _n(s + 2, 1.0 / 4000.0, 2)
		warp_z = _n(s + 3, 1.0 / 4000.0, 2)
		mountain = _n(s + 4, 1.0 / 1800.0, 5)
		mountain_mask = _n(s + 5, 1.0 / 9000.0, 2)
		dune_warp = _n(s + 6, 1.0 / 700.0, 2)
		dune_amp = _n(s + 7, 1.0 / 1200.0, 2)
		mesa = _n(s + 8, 1.0 / 900.0, 3)
		canyon = _n(s + 9, 1.0 / 3000.0, 2)
		sand_field = _n(s + 10, 1.0 / 6000.0, 2)
		rug_field = _n(s + 11, 1.0 / 7000.0, 2)
		detail = _n(s + 12, 1.0 / 40.0, 3)
		# Three nearby craters approximate the per-vertex crater loop cost.
		craters = [Vector3(40.0, 30.0, 25.0), Vector3(-200.0, 90.0, 60.0), Vector3(300.0, -50.0, 12.0)]

	static func _n(s: int, f: float, octaves: int) -> FastNoiseLite:
		var n := FastNoiseLite.new()
		n.seed = s
		n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		n.frequency = f
		n.fractal_type = FastNoiseLite.FRACTAL_FBM
		n.fractal_octaves = octaves
		return n

	func height(x: float, z: float) -> float:
		var wx: float = x + warp_x.get_noise_2d(x, z) * 300.0
		var wz: float = z + warp_z.get_noise_2d(x, z) * 300.0
		var h: float = base.get_noise_2d(wx, wz) * 60.0
		var mm: float = smoothstep(0.55, 0.8, mountain_mask.get_noise_2d(x, z) * 0.5 + 0.5)
		if mm > 0.0:
			var r: float = 1.0 - absf(mountain.get_noise_2d(wx, wz))
			h += r * r * 180.0 * mm
		var sand: float = smoothstep(0.35, 0.65, sand_field.get_noise_2d(x, z) * 0.5 + 0.5)
		var rug: float = smoothstep(0.45, 0.75, rug_field.get_noise_2d(x, z) * 0.5 + 0.5)
		# Force both optional branches on so the benchmark measures the worst case.
		sand = maxf(sand, 0.3)
		rug = maxf(rug, 0.3)
		var u: float = x * 0.819 + z * 0.574
		var phase: float = u / 90.0 + dune_warp.get_noise_2d(x, z) * 2.0
		var f: float = phase - floorf(phase)
		var prof: float = smoothstep(0.0, 0.75, f) if f < 0.75 else 1.0 - smoothstep(0.75, 1.0, f)
		h += prof * 12.0 * sand * (0.55 + 0.45 * dune_amp.get_noise_2d(x, z))
		var m: float = (mesa.get_noise_2d(x, z) * 0.5 + 0.5) * 4.0
		var level: float = floorf(m)
		h += (level + smoothstep(0.8, 1.0, m - level)) * 18.0 * rug
		var c: float = absf(canyon.get_noise_2d(x, z))
		h -= (1.0 - smoothstep(0.02, 0.06, c)) * 45.0
		for crater in craters:
			var d: float = Vector2(x - crater.x, z - crater.y).length() / crater.z
			if d < 1.6:
				h += (d * d - 1.0) * crater.z * 0.2
		h += detail.get_noise_2d(x, z) * 1.5
		return h

	func build_chunk(cx: int, cz: int, n: int) -> Dictionary:
		var step: float = CHUNK_SIZE / n
		var w: int = n + 3
		var heights := PackedFloat32Array()
		heights.resize(w * w)
		var ox: float = cx * CHUNK_SIZE - step
		var oz: float = cz * CHUNK_SIZE - step
		for j in w:
			var z: float = oz + j * step
			for i in w:
				heights[j * w + i] = height(ox + i * step, z)
		var count: int = (n + 1) * (n + 1)
		var verts := PackedVector3Array()
		verts.resize(count)
		var normals := PackedVector3Array()
		normals.resize(count)
		var colors := PackedColorArray()
		colors.resize(count)
		var k := 0
		for j in range(1, n + 2):
			for i in range(1, n + 2):
				var idx: int = j * w + i
				var h: float = heights[idx]
				var dx: float = heights[idx + 1] - heights[idx - 1]
				var dz: float = heights[idx + w] - heights[idx - w]
				verts[k] = Vector3((i - 1) * step, h, (j - 1) * step)
				normals[k] = Vector3(-dx, 2.0 * step, -dz).normalized()
				colors[k] = Color(0.5, 0.3, 0.2)
				k += 1
		return {"verts": verts, "normals": normals, "colors": colors, "heights": heights}


class Job:
	extends RefCounted
	var shared: TerrainProto
	var seed_value := 0
	var cx := 0
	var cz := 0
	var n := 64
	var result: Dictionary

	func run() -> void:
		var gen: TerrainProto = shared if shared != null else TerrainProto.new(seed_value)
		result = gen.build_chunk(cx, cz, n)


func indices(n: int) -> PackedInt32Array:
	var idx := PackedInt32Array()
	idx.resize(n * n * 6)
	var k := 0
	for j in n:
		for i in n:
			var a: int = j * (n + 1) + i
			var c: int = a + n + 1
			idx[k] = a
			idx[k + 1] = a + 1
			idx[k + 2] = c
			idx[k + 3] = a + 1
			idx[k + 4] = c + 1
			idx[k + 5] = c
			k += 6
	return idx


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out_path = arg.substr(6)
	var report := {"processor_count": OS.get_processor_count(), "godot": Engine.get_version_info().string}
	var gen := TerrainProto.new(20260912)

	# 1. Raw height sampling on the main thread.
	var samples := 40000
	var t0 := Time.get_ticks_usec()
	var acc := 0.0
	for s in samples:
		acc += gen.height(float(s % 200) * 2.0 + 5000.0, float(s / 200) * 2.0 - 3000.0)
	report["height_sample_us"] = float(Time.get_ticks_usec() - t0) / samples
	report["checksum"] = acc

	# 2. Single-threaded chunk build per LOD (median of 3).
	var lod_ms := {}
	for n in [64, 32, 16, 8]:
		var times := []
		for r in 3:
			var t := Time.get_ticks_usec()
			gen.build_chunk(r + 3, -r, n)
			times.append(float(Time.get_ticks_usec() - t) / 1000.0)
		times.sort()
		lod_ms[str(n)] = times[1]
	report["chunk_build_ms_single_thread"] = lod_ms

	# 3. WorkerThreadPool throughput and determinism (shared vs per-job generators).
	var reference := {}
	for c in 6:
		reference[c] = gen.build_chunk(c, c * 2 - 5, 64)["heights"]
	for mode in ["shared", "per_job"]:
		var jobs := []
		for c in 48:
			var job := Job.new()
			job.shared = gen if mode == "shared" else null
			job.seed_value = 20260912
			job.cx = c % 6
			job.cz = (c % 6) * 2 - 5
			job.n = 64
			jobs.append(job)
		var start := Time.get_ticks_usec()
		var ids := []
		for job in jobs:
			ids.append(WorkerThreadPool.add_task(job.run))
		for id in ids:
			WorkerThreadPool.wait_for_task_completion(id)
		var wall := float(Time.get_ticks_usec() - start) / 1000.0
		var mismatches := 0
		for job in jobs:
			if job.result["heights"] != reference[job.cx]:
				mismatches += 1
		report["pool_" + mode] = {"jobs": 48, "wall_ms": wall, "lod0_chunks_per_second": 48.0 / (wall / 1000.0), "height_mismatches": mismatches}

	# 4. Main-thread ArrayMesh creation (headless uses the dummy renderer; lower bound only).
	var data: Dictionary = gen.build_chunk(0, 0, 64)
	var idx := indices(64)
	var mesh_times := []
	for r in 10:
		var t := Time.get_ticks_usec()
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = data["verts"]
		arrays[Mesh.ARRAY_NORMAL] = data["normals"]
		arrays[Mesh.ARRAY_COLOR] = data["colors"]
		arrays[Mesh.ARRAY_INDEX] = idx
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh_times.append(float(Time.get_ticks_usec() - t) / 1000.0)
	mesh_times.sort()
	report["array_mesh_ms_median_dummy_renderer"] = mesh_times[5]

	# 5. HeightMapShape3D creation for a 65x65 collision patch.
	var heights: PackedFloat32Array = data["heights"]
	var t5 := Time.get_ticks_usec()
	var patch := PackedFloat32Array()
	patch.resize(65 * 65)
	for j in 65:
		for i in 65:
			patch[j * 65 + i] = heights[(j + 1) * 67 + i + 1] * 0.5
	var shape := HeightMapShape3D.new()
	shape.map_width = 65
	shape.map_depth = 65
	shape.map_data = patch
	report["heightmap_shape_ms"] = float(Time.get_ticks_usec() - t5) / 1000.0

	var text := JSON.stringify(report, "  ")
	print(text)
	if out_path != "":
		var f := FileAccess.open(out_path, FileAccess.WRITE)
		f.store_string(text + "\n")
	quit(0)
