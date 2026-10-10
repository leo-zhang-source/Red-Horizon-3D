class_name MarsTerrainStreamer
extends Node3D
## 火星无限地表：跟随当前镜头（或 focus_path 指定的节点）按需生成 128 米地块。
## 近处细、远处粗，网格在后台线程计算，主线程每帧限量装入。放在场景根下、保持原点位置。

signal origin_shifted(delta: Vector3)

const SHADER := preload("res://场景/火星地表/mars_terrain.gdshader")
const ROCK_SHADER := preload("res://场景/火星地表/mars_rock.gdshader")
const Settings := preload("res://场景/火星地表/mars_terrain_settings.gd")
const Generator := preload("res://场景/火星地表/mars_terrain_generator.gd")
const RockMeshes := preload("res://场景/火星地表/mars_rock_meshes.gd")

## 参数资源（MarsTerrainSettings，默认 default_mars_terrain.tres）。
@export var settings: Resource
## 跟随目标；留空则跟随当前视口的相机（步行、登机镜头、将来的飞行镜头都自动适配）。
@export var focus_path: NodePath
@export var enabled := true

var generator: Generator
var _s: Settings
## 原点平移累计量（米，双精度）。地形噪声用“场景坐标 + 平移量”取样。
var origin_x := 0.0
var origin_z := 0.0
var stats := {"applied": 0, "last_apply_ms": 0.0, "max_apply_ms": 0.0, "job_ms_total": 0.0, "jobs_done": 0, "patch_replaced": false, "patch_faces_removed": 0, "max_plan_ms": 0.0, "max_process_ms": 0.0, "slow_frames": 0, "patch_apply_ms": 0.0}

var _material: ShaderMaterial
var _rock_material: ShaderMaterial
var _rock_meshes: Array[ArrayMesh] = []
var _chunks := {}
var _queue: Array = []
var _jobs: Array = []
var _ready_jobs: Array = []
var _generation := 0
var _view := 1100.0
var _focus := Vector3.ZERO
var _last_plan_focus := Vector3(INF, INF, INF)
var _velocity := Vector3.ZERO
var _plan_dirty := true
var _plan_age := 0.0
var _env_check := 0
var _patch_task := -1
var _patch_job: Dictionary = {}


class Chunk:
	var coord: Vector2i
	var node: Node3D
	var mesh_instance: MeshInstance3D
	var lod := -1
	var wanted := -1
	var pending := -1
	var heights := PackedFloat32Array()
	var collision: StaticBody3D
	var rocks: Array[MultiMeshInstance3D] = []


class Job:
	extends RefCounted
	var generator
	var coord: Vector2i
	var lod := 0
	var rocks := false
	var generation := 0
	var task := -1
	var result: Dictionary

	func run() -> void:
		result = generator.build_chunk(coord.x, coord.y, lod, rocks)


func _ready() -> void:
	_s = settings as Settings
	if _s == null:
		_s = Settings.new()
		settings = _s
	var seed_value := _s.world_seed
	if _s.random_seed_each_run:
		seed_value = randi() & 0x7FFFFFFF
	_material = ShaderMaterial.new()
	_material.shader = SHADER
	_material.set_shader_parameter("stripe_strength", _s.stripe_strength)
	# Rocks use the terrain's clearer fog, so a rock never looks hazier than the ground it sits on.
	_rock_material = ShaderMaterial.new()
	_rock_material.shader = ROCK_SHADER
	_rock_material.set_shader_parameter("albedo_color", _s.rock_color)
	for m in [_material, _rock_material]:
		m.set_shader_parameter("haze_scale", _s.haze_scale)
		m.set_shader_parameter("haze_sky_mix", _s.haze_sky_mix)
	_start(seed_value)
	if _s.replace_hangar_patch:
		_replace_hangar_patch.call_deferred()


func _start(seed_value: int) -> void:
	generator = Generator.new(_s, seed_value)
	_rock_meshes = RockMeshes.build(seed_value, _rock_material)
	_generation += 1
	_plan_dirty = true


## 换一个种子，整个世界重新生成。
func regenerate(seed_value: int) -> void:
	_wait_all_jobs()
	for chunk in _chunks.values():
		if chunk.node:
			chunk.node.queue_free()
	_chunks.clear()
	_queue.clear()
	_ready_jobs.clear()
	_start(seed_value)


## 场景坐标 (x, z) 处的地表高度（米）。
func height_at(x: float, z: float) -> float:
	var p := to_local(Vector3(x, 0.0, z))
	return generator.height_at(p.x + origin_x, p.z + origin_z)


## 原点平移：把已生成的地块整体移动 -delta，并让之后的取样加上 delta。给将来的长距离飞行用。
func shift_origin(delta: Vector3) -> void:
	origin_x += delta.x
	origin_z += delta.z
	var move := Vector3(delta.x, 0.0, delta.z)
	for chunk in _chunks.values():
		if chunk.node:
			chunk.node.position -= move
	_material.set_shader_parameter("origin_wrap", Vector2(fposmod(origin_x, 4096.0), fposmod(origin_z, 4096.0)))
	_last_plan_focus -= move
	_focus -= move
	_plan_dirty = true
	origin_shifted.emit(delta)


func get_stats() -> Dictionary:
	var by_lod := [0, 0, 0, 0, 0, 0, 0, 0]
	var collisions := 0
	for chunk in _chunks.values():
		if chunk.lod >= 0:
			by_lod[chunk.lod] += 1
		if chunk.collision:
			collisions += 1
	var out := stats.duplicate()
	out["chunks"] = _chunks.size()
	out["by_lod"] = by_lod.slice(0, generator.lod_count())
	out["collision_chunks"] = collisions
	out["queued"] = _queue.size()
	out["in_flight"] = _jobs.size()
	out["ready"] = _ready_jobs.size()
	out["view_distance"] = _view
	out["seed"] = generator.seed_value
	return out


func _exit_tree() -> void:
	_wait_all_jobs()
	if _patch_task >= 0:
		WorkerThreadPool.wait_for_task_completion(_patch_task)
		_patch_task = -1


func _wait_all_jobs() -> void:
	for job in _jobs:
		WorkerThreadPool.wait_for_task_completion(job.task)
	_jobs.clear()


func _process(delta: float) -> void:
	if not enabled or generator == null:
		return
	var t0 := Time.get_ticks_usec()
	var focus := to_local(_focus_position())
	if delta > 0.0:
		_velocity = _velocity.lerp((focus - _focus) / delta, clampf(delta * 4.0, 0.0, 1.0))
	_focus = focus
	_env_check -= 1
	if _env_check <= 0:
		_env_check = 60
		_sync_view_and_horizon()
	_plan_age += delta
	var drift := focus.distance_to(_last_plan_focus)
	# Re-plan every 8 m of travel, and once more after the focus settles so LODs match where it stopped.
	if _plan_dirty or drift > 8.0 or (drift > 0.25 and _plan_age > 0.5):
		var tp := Time.get_ticks_usec()
		_plan(focus)
		stats.max_plan_ms = maxf(stats.max_plan_ms, (Time.get_ticks_usec() - tp) / 1000.0)
	_collect()
	_apply()
	_dispatch()
	_poll_patch()
	var ms := (Time.get_ticks_usec() - t0) / 1000.0
	stats.max_process_ms = maxf(stats.max_process_ms, ms)
	if ms > 8.0:
		stats.slow_frames += 1


func _focus_position() -> Vector3:
	if not focus_path.is_empty():
		var target := get_node_or_null(focus_path) as Node3D
		if target:
			return target.global_position
	var cam := get_viewport().get_camera_3d()
	return cam.global_position if cam else global_position


func _sync_view_and_horizon() -> void:
	_view = _s.view_distance
	var cam := get_viewport().get_camera_3d()
	if _s.match_camera_far and cam:
		_view = minf(_view, cam.far + _s.chunk_size * 0.5)
	var fade_end := _view - 10.0
	if cam:
		fade_end = minf(fade_end, cam.far - 5.0)
	_material.set_shader_parameter("fade_end", fade_end)
	_material.set_shader_parameter("fade_start", fade_end * 0.8)
	var world := get_world_3d()
	var env: Environment = world.environment if world else null
	if env:
		_material.set_shader_parameter("horizon_color", env.background_color)
		_material.set_shader_parameter("horizon_energy", env.background_energy_multiplier)
		_material.set_shader_parameter("haze_color", env.fog_light_color)
		_material.set_shader_parameter("haze_energy", env.fog_light_energy)
		_material.set_shader_parameter("haze_density", env.fog_density if env.fog_enabled else 0.0)
	for p in ["fade_end", "fade_start", "horizon_color", "horizon_energy", "haze_color", "haze_energy", "haze_density"]:
		_rock_material.set_shader_parameter(p, _material.get_shader_parameter(p))


func _lod_for(distance: float, current: int) -> int:
	var d := _s.lod_distances
	var raw := d.size()
	for k in d.size():
		if distance < d[k]:
			raw = k
			break
	raw = mini(raw, generator.lod_count() - 1)
	if current >= 0 and absi(raw - current) == 1:
		var boundary: float = d[mini(raw, current)]
		if absf(distance - boundary) < _s.lod_hysteresis:
			return current
	return raw


func _plan(focus: Vector3) -> void:
	_plan_dirty = false
	_plan_age = 0.0
	_last_plan_focus = focus
	var size := _s.chunk_size
	var fx := focus.x + origin_x
	var fz := focus.z + origin_z
	var ahead_x := fx + _velocity.x * 1.5
	var ahead_z := fz + _velocity.z * 1.5
	var reach := int(ceil(_view / size)) + 1
	var ccx := floori(fx / size)
	var ccz := floori(fz / size)
	var wanted := {}
	for j in range(ccz - reach, ccz + reach + 1):
		for i in range(ccx - reach, ccx + reach + 1):
			var dx := maxf(maxf(i * size - fx, 0.0), fx - (i + 1) * size)
			var dz := maxf(maxf(j * size - fz, 0.0), fz - (j + 1) * size)
			var dist := sqrt(dx * dx + dz * dz)
			if dist <= _view:
				wanted[Vector2i(i, j)] = dist
	for coord in _chunks.keys():
		if not wanted.has(coord):
			var c: Chunk = _chunks[coord]
			var dx := maxf(maxf(coord.x * size - fx, 0.0), fx - (coord.x + 1) * size)
			var dz := maxf(maxf(coord.y * size - fz, 0.0), fz - (coord.y + 1) * size)
			if sqrt(dx * dx + dz * dz) > _view + size:
				_unload(c)
	_queue.clear()
	for coord in wanted:
		var dist: float = wanted[coord]
		var chunk: Chunk = _chunks.get(coord)
		if chunk == null:
			chunk = Chunk.new()
			chunk.coord = coord
			_chunks[coord] = chunk
		chunk.wanted = _lod_for(dist, chunk.lod)
		_update_collision(chunk, dist)
		if chunk.lod != chunk.wanted and chunk.pending != chunk.wanted:
			var cx: float = (coord.x + 0.5) * size - ahead_x
			var cz: float = (coord.y + 0.5) * size - ahead_z
			var priority := sqrt(cx * cx + cz * cz) * (0.5 if chunk.lod < 0 else 1.0)
			_queue.append([priority, coord])
	_queue.sort_custom(func(a, b): return a[0] < b[0])


func _dispatch() -> void:
	var limit := _s.max_parallel_jobs
	if limit <= 0:
		limit = maxi(2, OS.get_processor_count() - 2)
	while _jobs.size() < limit and not _queue.is_empty():
		var coord: Vector2i = _queue.pop_front()[1]
		var chunk: Chunk = _chunks.get(coord)
		if chunk == null or chunk.lod == chunk.wanted or chunk.pending == chunk.wanted:
			continue
		var job := Job.new()
		job.generator = generator
		job.coord = coord
		job.lod = chunk.wanted
		job.rocks = chunk.wanted <= 1 and chunk.rocks.is_empty()
		job.generation = _generation
		job.task = WorkerThreadPool.add_task(job.run, false, "MarsTerrain chunk")
		chunk.pending = chunk.wanted
		_jobs.append(job)


func _collect() -> void:
	var i := 0
	while i < _jobs.size():
		var job: Job = _jobs[i]
		if WorkerThreadPool.is_task_completed(job.task):
			WorkerThreadPool.wait_for_task_completion(job.task)
			_jobs.remove_at(i)
			if job.generation == _generation:
				_ready_jobs.append(job)
				stats.job_ms_total += job.result.get("ms", 0.0)
				stats.jobs_done += 1
		else:
			i += 1


func _apply() -> void:
	var t0 := Time.get_ticks_usec()
	var budget := _s.frame_budget_ms * 1000.0
	var count := 0
	while not _ready_jobs.is_empty() and count < _s.max_chunk_applies_per_frame and Time.get_ticks_usec() - t0 < budget:
		var job: Job = _ready_jobs.pop_front()
		var chunk: Chunk = _chunks.get(job.coord)
		if chunk == null:
			continue
		if chunk.pending == job.lod:
			chunk.pending = -1
		if chunk.lod >= 0 and chunk.wanted != job.lod:
			_plan_dirty = true
			continue
		_apply_chunk(chunk, job.result)
		count += 1
	if count > 0:
		var ms := (Time.get_ticks_usec() - t0) / 1000.0
		stats.last_apply_ms = ms
		stats.max_apply_ms = maxf(stats.max_apply_ms, ms)
		stats.applied += count


func _apply_chunk(chunk: Chunk, data: Dictionary) -> void:
	var size := _s.chunk_size
	var lod: int = data.lod
	if chunk.node == null:
		chunk.node = Node3D.new()
		chunk.node.name = "Chunk_%d_%d" % [chunk.coord.x, chunk.coord.y]
		chunk.node.position = Vector3(chunk.coord.x * size - origin_x, 0.0, chunk.coord.y * size - origin_z)
		add_child(chunk.node)
		chunk.mesh_instance = MeshInstance3D.new()
		chunk.mesh_instance.material_override = _material
		chunk.node.add_child(chunk.mesh_instance)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = data.vertices
	arrays[Mesh.ARRAY_NORMAL] = data.normals
	arrays[Mesh.ARRAY_COLOR] = data.colors
	arrays[Mesh.ARRAY_INDEX] = generator.get_indices(lod)
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	chunk.mesh_instance.mesh = mesh
	chunk.mesh_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if _s.terrain_casts_shadows and lod <= 1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	chunk.mesh_instance.set_instance_shader_parameter("lod_level", float(lod))
	chunk.lod = lod
	chunk.heights = data.heights if lod == 0 else PackedFloat32Array()
	if data.has("rocks"):
		_set_rocks(chunk, data.rocks)
	elif lod > 1:
		_clear_rocks(chunk)
	for mmi in chunk.rocks:
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if lod == 0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_update_collision(chunk, _chunk_distance(chunk.coord))


func _set_rocks(chunk: Chunk, rocks: Dictionary) -> void:
	_clear_rocks(chunk)
	for k in 2:
		var buffer: PackedFloat32Array = rocks.buffers[k]
		if buffer.is_empty():
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = _rock_meshes[rocks.variants[k]]
		mm.instance_count = int(buffer.size() / 16.0)
		mm.buffer = buffer
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if chunk.lod == 0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmi.visibility_range_end = _s.lod_distances[1] + _s.chunk_size
		chunk.node.add_child(mmi)
		chunk.rocks.append(mmi)


func _clear_rocks(chunk: Chunk) -> void:
	for mmi in chunk.rocks:
		mmi.queue_free()
	chunk.rocks.clear()


func _update_collision(chunk: Chunk, distance: float) -> void:
	var want := chunk.lod == 0 and distance < _s.collision_distance and not chunk.heights.is_empty()
	if want and chunk.collision == null:
		var step := generator.lod_step(0)
		var side := generator.resolutions[0] + 1
		var data := PackedFloat32Array()
		data.resize(chunk.heights.size())
		for k in data.size():
			data[k] = chunk.heights[k] / step
		var shape := HeightMapShape3D.new()
		shape.map_width = side
		shape.map_depth = side
		shape.map_data = data
		var body := StaticBody3D.new()
		body.name = "TerrainCollision"
		body.collision_layer = 1
		body.collision_mask = 0
		var col := CollisionShape3D.new()
		col.shape = shape
		col.position = Vector3(_s.chunk_size * 0.5, 0.0, _s.chunk_size * 0.5)
		col.scale = Vector3(step, step, step)
		body.add_child(col)
		chunk.node.add_child(body)
		chunk.collision = body
	elif not want and chunk.collision != null:
		chunk.collision.queue_free()
		chunk.collision = null


func _unload(chunk: Chunk) -> void:
	if chunk.node:
		chunk.node.queue_free()
	_chunks.erase(chunk.coord)


func _chunk_distance(coord: Vector2i) -> float:
	var size := _s.chunk_size
	var fx := _focus.x + origin_x
	var fz := _focus.z + origin_z
	var dx := maxf(maxf(coord.x * size - fx, 0.0), fx - (coord.x + 1) * size)
	var dz := maxf(maxf(coord.y * size - fz, 0.0), fz - (coord.y + 1) * size)
	return sqrt(dx * dx + dz * dz)


## 替换门外旧沙地：隐藏平板和尖山，并在后台线程里从机库碰撞中去掉它们的三角面。
func _replace_hangar_patch() -> void:
	var scene := get_parent()
	if scene == null:
		return
	var boxes: Array[AABB] = []
	for node in scene.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		var nm := String(mi.name)
		if _s.patch_node_names.has(nm) or (not _s.patch_node_prefix.is_empty() and nm.begins_with(_s.patch_node_prefix)):
			mi.visible = false
			boxes.append(mi.global_transform * mi.get_aabb().grow(0.05))
	stats.patch_meshes_hidden = boxes.size()
	if boxes.is_empty():
		push_warning("MarsTerrain: 没找到要替换的旧沙地节点，保留原样")
		return
	var union := boxes[0]
	for b in boxes:
		union = union.merge(b)
	var targets := []
	for node in scene.find_children("*", "CollisionShape3D", true, false):
		var cs := node as CollisionShape3D
		if cs.shape is ConcavePolygonShape3D and not is_ancestor_of(cs):
			targets.append({"node": cs, "faces": (cs.shape as ConcavePolygonShape3D).get_faces(), "xf": cs.global_transform})
	_patch_job = {"targets": targets, "boxes": boxes, "union": union, "removed": 0}
	_patch_task = WorkerThreadPool.add_task(_filter_patch_faces.bind(_patch_job), false, "MarsTerrain patch collision")
	stats.patch_replaced = true


static func _filter_patch_faces(job: Dictionary) -> void:
	var boxes: Array[AABB] = job.boxes
	var union: AABB = job.union
	for target in job.targets:
		var faces: PackedVector3Array = target.faces
		var xf: Transform3D = target.xf
		var identity := xf.is_equal_approx(Transform3D.IDENTITY)
		var kept := PackedVector3Array()
		kept.resize(faces.size())
		var n := 0
		for t in range(0, faces.size(), 3):
			var a := faces[t]
			var b := faces[t + 1]
			var c := faces[t + 2]
			if not identity:
				a = xf * a
				b = xf * b
				c = xf * c
			var drop := false
			if union.has_point(a) and union.has_point(b) and union.has_point(c):
				for box in boxes:
					if box.has_point(a) and box.has_point(b) and box.has_point(c):
						drop = true
						break
			if not drop:
				kept[n] = faces[t]
				kept[n + 1] = faces[t + 1]
				kept[n + 2] = faces[t + 2]
				n += 3
		kept.resize(n)
		target.kept = kept
		job.removed += int((faces.size() - n) / 3.0)


func _poll_patch() -> void:
	if _patch_task < 0 or not WorkerThreadPool.is_task_completed(_patch_task):
		return
	WorkerThreadPool.wait_for_task_completion(_patch_task)
	_patch_task = -1
	var t0 := Time.get_ticks_usec()
	for target in _patch_job.targets:
		var cs: CollisionShape3D = target.node
		if not is_instance_valid(cs) or target.kept.size() == target.faces.size():
			continue
		var shape := ConcavePolygonShape3D.new()
		shape.backface_collision = (cs.shape as ConcavePolygonShape3D).backface_collision
		shape.set_faces(target.kept)
		cs.shape = shape
	stats.patch_apply_ms = (Time.get_ticks_usec() - t0) / 1000.0
	stats.patch_faces_removed = _patch_job.removed
	_patch_job = {}
