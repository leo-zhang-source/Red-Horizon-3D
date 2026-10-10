class_name MarsTerrainGenerator
extends RefCounted
## 纯函数地形（v02：Zion / Bryce 风格）：同一种子 + 同一组参数 → 同一个世界，与生成顺序无关。
## 地貌：圆顶侵蚀土丘与冲沟、光滑砂岩穹丘、带色带的台地、U 形干河床、平底峡谷、少量淡化的陨石坑。
## 所有形状都是域扭曲噪声，没有任何固定周期的剖面（v01 的 90 米锯齿沙丘已删除）。

const Settings := preload("res://场景/火星地表/mars_terrain_settings.gd")
## 创建后只读，可被多个后台线程同时调用（FastNoiseLite 并发读取已实测逐位一致）。
## 坐标单位：米，世界绝对坐标（不含原点平移）。

const WARP_BIG := 350.0
const WARP_MID := 55.0
# Badland mound layers relative to badland_height (83 m and 29 m scales ride on the 260 m mounds).
const BAD_MID := 0.325
const BAD_SMALL := 0.08
# Crater layers: [cell size, min radius, max radius, chance per cell, hash salt] before crater_density.
# Only large and medium craters; about 1.7 per km² at density 1.0.
const CRATER_BIG_CHANCE := 0.105
const CRATER_MID_CHANCE := 0.04725
# Laplacian (1/m) that reads as a full-strength hollow, per LOD. The grid is coarser far away and measures the
# same gully flatter; these follow each LOD's p90 so distant rings do not turn lighter.
const CAVITY_REF := [0.15, 0.11, 0.075, 0.055]

var seed_value: int
var chunk_size: float
var resolutions: PackedInt32Array
var _indices: Array[PackedInt32Array] = []

var _warp_x: FastNoiseLite
var _warp_z: FastNoiseLite
var _warp2_x: FastNoiseLite
var _warp2_z: FastNoiseLite
var _hills: FastNoiseLite
var _region: FastNoiseLite
var _relief: FastNoiseLite
var _bad0: FastNoiseLite
var _bad1: FastNoiseLite
var _bad2: FastNoiseLite
var _dome: FastNoiseLite
var _mesa_mask: FastNoiseLite
var _mesa: FastNoiseLite
var _mesa_step: FastNoiseLite
var _canyon_mask: FastNoiseLite
var _canyon: FastNoiseLite
var _wash: FastNoiseLite
var _wash_width: FastNoiseLite
var _wash_on: FastNoiseLite
var _detail: FastNoiseLite
var _strata_warp: FastNoiseLite
var _band: FastNoiseLite
var _tint: FastNoiseLite

var _seed_mix: int
var _hill_h: float
var _relief_min: float
var _relief_max: float
var _bad_h: float
var _dome_h: float
var _mesa_lo: float
var _mesa_step_min: float
var _mesa_step_max: float
var _wash_depth: float
var _canyon_d: float
var _canyon_lo: float
var _detail_h: float
var _calm_inner: float
var _calm_outer: float
var _crater_layers: Array = []
var _crater_depth: float
var _zones: Array[Rect2] = []
var _flat_h: float
var _blend: float
var _keep_patch: bool
var _patch_rect: Rect2
var _patch_top: float
var _rock_density: float
var _rock_max: float
var _bands: PackedColorArray
var _band_edges: PackedFloat32Array
var _debris: Color
var _slick_low: Color
var _slick_high: Color
var _gully: Color
var _cavity: float
var _tint_amp: float


func _init(s: Settings, seed_override: int = -1) -> void:
	seed_value = s.world_seed if seed_override < 0 else seed_override
	chunk_size = s.chunk_size
	resolutions = s.lod_resolutions.duplicate()
	_seed_mix = _mix32(seed_value * 0x2545F491 + 0x9E3779B9)
	var landform := maxf(s.landform_region_size, 500.0)
	var region := maxf(s.region_size, 500.0)
	_warp_x = _noise(2, 1.0 / 3000.0, 2)
	_warp_z = _noise(3, 1.0 / 3000.0, 2)
	_warp2_x = _noise(21, 1.0 / 450.0, 2)
	_warp2_z = _noise(22, 1.0 / 450.0, 2)
	_hills = _noise(1, 1.0 / s.hill_wavelength, 5)
	_region = _noise(23, 1.0 / landform, 2)
	_relief = _noise(24, 1.0 / (landform * 0.6), 2)
	# Two octaves on the big mounds: a single octave makes every mound the same size (a "bubble wrap" repeat).
	_bad0 = _noise(25, 1.0 / 260.0, 2)
	_bad1 = _noise(26, 1.0 / 83.0, 1)
	_bad2 = _noise(27, 1.0 / 29.0, 1)
	_dome = _noise(28, 1.0 / 420.0, 3)
	_mesa_mask = _noise(6, 1.0 / (region * 1.3), 2)
	_mesa = _noise(8, 1.0 / 900.0, 3)
	_mesa_step = _noise(31, 1.0 / landform, 1)
	_canyon_mask = _noise(11, 1.0 / (region * 0.9), 2)
	_canyon = _noise(12, 1.0 / 3000.0, 2)
	_wash = _noise(32, 1.0 / 1600.0, 2)
	# Channel width varies along its length and washes fade in and out: constant-width channels read as roads.
	_wash_width = _noise(36, 1.0 / 700.0, 2)
	_wash_on = _noise(37, 1.0 / 2200.0, 2)
	_detail = _noise(13, 1.0 / 37.0, 3)
	_strata_warp = _noise(33, 1.0 / 260.0, 2)
	_band = _noise(34, 1.0 / maxf(s.band_thickness, 0.5), 2)
	_tint = _noise(35, 1.0 / 2600.0, 2)
	_hill_h = s.hill_height
	_relief_min = s.relief_min
	_relief_max = s.relief_max
	_bad_h = s.badland_height
	_dome_h = s.dome_height
	_mesa_lo = 0.70 - s.mesa_coverage * 0.5
	_mesa_step_min = s.mesa_step_min
	_mesa_step_max = s.mesa_step_max
	_wash_depth = s.wash_depth
	_canyon_d = s.canyon_depth
	_canyon_lo = 0.70 - s.canyon_coverage * 0.5
	_detail_h = s.detail_height
	_calm_outer = maxf(s.home_calm_radius, 1.0)
	_calm_inner = _calm_outer * 0.25
	var rmax := maxf(s.crater_max_radius, 40.0)
	var d := s.crater_density
	_crater_layers = [[640.0, 40.0, rmax, CRATER_BIG_CHANCE * d, 100], [180.0, 8.0, 36.0, CRATER_MID_CHANCE * d, 200]]
	_crater_depth = s.crater_depth
	_keep_patch = not s.replace_hangar_patch
	_patch_rect = s.old_patch_zone
	_patch_top = s.old_patch_top
	_flat_h = s.flat_height if s.replace_hangar_patch else s.old_patch_top - 0.03
	_blend = maxf(s.blend_distance, 1.0)
	_zones.assign(s.flat_zones)
	if _keep_patch:
		_zones.append(_patch_rect)
	_rock_density = s.rock_density
	_rock_max = s.rock_max_size
	_bands = s.band_colors.duplicate()
	while _bands.size() < s.band_edges.size() + 1:
		_bands.append(s.debris_color)
	_band_edges = s.band_edges.duplicate()
	_debris = s.debris_color
	_slick_low = s.slick_low_color
	_slick_high = s.slick_high_color
	_gully = s.gully_color
	_cavity = s.cavity_strength
	_tint_amp = s.region_tint
	for n in resolutions:
		_indices.append(_build_indices(n))


func _noise(salt: int, frequency: float, octaves: int) -> FastNoiseLite:
	var n := FastNoiseLite.new()
	n.seed = _mix32(seed_value + salt * 0x51ED27) & 0x7FFFFFFF
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = frequency
	n.fractal_type = FastNoiseLite.FRACTAL_FBM
	n.fractal_octaves = octaves
	return n


static func _mix32(v: int) -> int:
	v &= 0xFFFFFFFF
	v ^= v >> 16
	v = (v * 0x7FEB352D) & 0xFFFFFFFF
	v ^= v >> 15
	v = (v * 0x846CA68B) & 0xFFFFFFFF
	v ^= v >> 16
	return v


## 0..1 的确定性哈希，只由种子和整数坐标决定。
func hash01(i: int, j: int, salt: int) -> float:
	var h := _mix32(i * 0x27D4EB2D + _seed_mix)
	h = _mix32(h ^ (j * 0x165667B1 + salt * 0x9E3779B9))
	return float(h) / 4294967296.0


static func _smin(a: float, b: float, k: float) -> float:
	var h := clampf(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
	return b + (a - b) * h - k * h * (1.0 - h)


## Smooth |v| with a rounded bottom of half-width ~e, rescaled so _sabs(±1) = 1. A V crease narrower than
## the 2 m grid samples as a chain of dark beads.
static func _sabs(v: float, e: float) -> float:
	return (sqrt(v * v + e * e) - e) / (sqrt(1.0 + e * e) - e)


func lod_count() -> int:
	return resolutions.size()


func lod_step(lod: int) -> float:
	return chunk_size / resolutions[lod]


func skirt_depth(lod: int) -> float:
	return 2.0 + lod_step(lod) * 1.5


func get_indices(lod: int) -> PackedInt32Array:
	return _indices[lod]


## 地块内的陨石坑列表：Vector4(中心 x, 中心 z, 半径, 深度系数)。
func craters_near(x0: float, z0: float, x1: float, z1: float) -> Array[Vector4]:
	var out: Array[Vector4] = []
	for layer in _crater_layers:
		var cell: float = layer[0]
		var rmin: float = layer[1]
		var rmax: float = layer[2]
		var chance: float = layer[3]
		var salt: int = layer[4]
		var reach := rmax * 1.7
		for j in range(floori((z0 - reach) / cell), floori((z1 + reach) / cell) + 1):
			for i in range(floori((x0 - reach) / cell), floori((x1 + reach) / cell) + 1):
				if hash01(i, j, salt) > chance:
					continue
				var r := rmin + (rmax - rmin) * pow(hash01(i, j, salt + 1), 3.0)
				var cx := (i + 0.15 + 0.7 * hash01(i, j, salt + 2)) * cell
				var cz := (j + 0.15 + 0.7 * hash01(i, j, salt + 3)) * cell
				var gap_x := maxf(maxf(x0 - cx, 0.0), cx - x1)
				var gap_z := maxf(maxf(z0 - cz, 0.0), cz - z1)
				if gap_x * gap_x + gap_z * gap_z > r * r * 2.89:
					continue
				out.append(Vector4(cx, cz, r, _crater_depth))
	return out


## 地貌权重 Vector4(土丘, 砂岩, 台地, 峡谷)，给测试和截图选点用。
func landform_weights(x: float, z: float) -> Vector4:
	var calm := 1.0 - smoothstep(_calm_inner, _calm_outer, sqrt(x * x + z * z))
	var wx := x + _warp_x.get_noise_2d(x, z) * WARP_BIG
	var wz := z + _warp_z.get_noise_2d(x, z) * WARP_BIG
	var slick := smoothstep(0.47, 0.60, _region.get_noise_2d(wx, wz) * 0.5 + 0.5)
	var mesa := smoothstep(_mesa_lo, _mesa_lo + 0.1, _mesa_mask.get_noise_2d(x, z) * 0.5 + 0.5) * (1.0 - 0.95 * calm)
	var canyon := smoothstep(_canyon_lo, _canyon_lo + 0.12, _canyon_mask.get_noise_2d(x, z) * 0.5 + 0.5) * (1.0 - calm)
	return Vector4(1.0 - slick, slick, mesa, canyon)


## 单点完整采样：Vector4(高度, 碎屑度, 砂岩度, 穹丘相对高度 0..1)。
func sample(x: float, z: float, craters: Array[Vector4]) -> Vector4:
	var calm := 1.0 - smoothstep(_calm_inner, _calm_outer, sqrt(x * x + z * z))
	var wx := x + _warp_x.get_noise_2d(x, z) * WARP_BIG
	var wz := z + _warp_z.get_noise_2d(x, z) * WARP_BIG
	var mx := wx + _warp2_x.get_noise_2d(wx, wz) * WARP_MID
	var mz := wz + _warp2_z.get_noise_2d(wx, wz) * WARP_MID
	var base := _hills.get_noise_2d(wx, wz) * _hill_h * (1.0 - 0.5 * calm)
	var h := base
	var slick := smoothstep(0.47, 0.60, _region.get_noise_2d(wx, wz) * 0.5 + 0.5)
	var bad := 1.0 - slick
	# Local relief varies by area, so neighbouring patches of the same landform differ in height.
	var relief := lerpf(_relief_min, _relief_max, smoothstep(0.25, 0.75, _relief.get_noise_2d(x, z) * 0.5 + 0.5)) * (1.0 - 0.45 * calm)
	var debris := 0.0
	var dome_t := 0.0
	if bad > 0.0:
		# Smoothed |noise|: rounded crests with gullies along the zero lines.
		var m0 := pow(_sabs(_bad0.get_noise_2d(mx, mz), 0.05), 0.8)
		var m1 := _sabs(_bad1.get_noise_2d(mx, mz), 0.10)
		var m2 := _sabs(_bad2.get_noise_2d(mx, mz), 0.18)
		h += (m0 + m1 * BAD_MID * (0.45 + 0.55 * m0) + m2 * BAD_SMALL * (0.5 + 0.5 * m0)) * _bad_h * bad * relief
		debris = (1.0 - smoothstep(0.0, 0.3, m0)) * 0.5 * bad
	if slick > 0.0:
		var u := smoothstep(0.30, 0.85, _dome.get_noise_2d(mx, mz) * 0.5 + 0.5)
		dome_t = 1.0 - (1.0 - u) * (1.0 - u)
		h += dome_t * _dome_h * relief * slick
	var mesa_w := smoothstep(_mesa_lo, _mesa_lo + 0.1, _mesa_mask.get_noise_2d(x, z) * 0.5 + 0.5) * (1.0 - 0.95 * calm)
	if mesa_w > 0.0:
		var m := (_mesa.get_noise_2d(mx, mz) * 0.5 + 0.5) * 4.0
		var level := floorf(m)
		var step_h := lerpf(_mesa_step_min, _mesa_step_max, _mesa_step.get_noise_2d(x, z) * 0.5 + 0.5)
		h += (level + smoothstep(0.82, 0.97, m - level)) * step_h * mesa_w
	# Washes: U-shaped channels with gradual banks, cut down to the regional base through mounds and domes.
	var width := _wash_width.get_noise_2d(x, z) * 0.5 + 0.5
	var ww := lerpf(0.02, 0.085, width)
	var wash := pow(1.0 - smoothstep(0.0, ww * 1.4, absf(_wash.get_noise_2d(wx, wz))), 1.6) * smoothstep(0.38, 0.58, _wash_on.get_noise_2d(x, z) * 0.5 + 0.5)
	if wash > 0.0:
		h = lerpf(h, minf(h, base - _wash_depth), wash * 0.85)
		debris = maxf(debris, smoothstep(0.45, 0.9, wash))
	var canyon_w := smoothstep(_canyon_lo, _canyon_lo + 0.12, _canyon_mask.get_noise_2d(x, z) * 0.5 + 0.5) * (1.0 - calm)
	if canyon_w > 0.0:
		var c_lo := lerpf(0.008, 0.03, width)
		var cut := 1.0 - smoothstep(c_lo, c_lo + 0.035, absf(_canyon.get_noise_2d(wx, wz)))
		h -= cut * _canyon_d * canyon_w
		debris = maxf(debris, cut * canyon_w)
	for cr in craters:
		var dx := x - cr.x
		var dz := z - cr.y
		var reach := cr.z * 1.7
		if absf(dx) > reach or absf(dz) > reach:
			continue
		var dd := sqrt(dx * dx + dz * dz) / cr.z
		if dd >= 1.7:
			continue
		var rim_x := minf(dd - 1.7, 0.0)
		var shape := _smin(dd * dd - 1.0, 0.35 * rim_x * rim_x, 0.4)
		shape = -_smin(-shape, 0.45, 0.4)
		h += shape * cr.z * cr.w
		if dd < 1.0:
			debris = maxf(debris, (1.0 - dd) * 0.8)
	h += _detail.get_noise_2d(mx, mz) * _detail_h * (1.0 - 0.7 * slick)
	var zone := zone_distance(x, z)
	if zone < _blend:
		var w := smoothstep(0.0, _blend, zone)
		h = lerpf(_flat_h, h, w)
		debris = lerpf(1.0, debris, w)
		slick *= w
	if _keep_patch:
		var inside := minf(minf(x - _patch_rect.position.x, _patch_rect.end.x - x), minf(z - _patch_rect.position.y, _patch_rect.end.y - z))
		if inside > 0.0:
			h = lerpf(_patch_top - 0.03, _patch_top - 0.4, smoothstep(0.0, 2.0, inside))
	return Vector4(h, debris, slick, dome_t)


## 到最近保护区（平地区）的水平距离，区内为 0。
func zone_distance(x: float, z: float) -> float:
	var best := INF
	for r in _zones:
		var dx := maxf(maxf(r.position.x - x, 0.0), x - r.end.x)
		var dz := maxf(maxf(r.position.y - z, 0.0), z - r.end.y)
		best = minf(best, sqrt(dx * dx + dz * dz))
	return best


## 任意一点的地表高度（米）。飞行防撞、贴地和测试都用它。
func height_at(x: float, z: float) -> float:
	return sample(x, z, craters_near(x - 1.0, z - 1.0, x + 1.0, z + 1.0)).x


func _band_color(t: float) -> Color:
	var k := 0
	while k < _band_edges.size() and t > _band_edges[k]:
		k += 1
	var col := _bands[k]
	# Soft 0.03-wide transition into the next band keeps layer edges crisp but not aliased.
	if k < _band_edges.size():
		col = col.lerp(_bands[k + 1], smoothstep(_band_edges[k] - 0.03, _band_edges[k], t))
	return col


## 顶点色：rgb = sRGB 反照率，a = 砂岩度（着色器只在砂岩上画层理细纹）。cavity = 按 LOD 归一的凹度。
func _color(x: float, z: float, v: Vector4, normal: Vector3, cavity: float) -> Color:
	var steep := smoothstep(0.06, 0.35, 1.0 - normal.y)
	# Strata: height plus a gentle regional dip, wobbled so layers are never perfectly level or evenly spaced.
	var s := v.x + x * 0.0035 - z * 0.0021 + _strata_warp.get_noise_2d(x, z) * 5.0
	var band := _band.get_noise_1d(s) * 0.5 + 0.5
	var col := _band_color(band)
	col = col.lerp(_debris, clampf(v.y * 0.85 + (1.0 - steep) * 0.35 * (1.0 - v.z), 0.0, 1.0))
	var slick_col := _slick_low.lerp(_slick_high, smoothstep(0.45, 0.85, v.w + band * 0.15 - 0.07))
	col = col.lerp(slick_col, v.z * 0.85)
	var drift := _tint.get_noise_2d(x, z) * _tint_amp
	col = Color(col.r * (1.0 + drift), col.g, col.b * (1.0 - drift))
	# Terrain casts no shadow, so relief shading is baked here. Valley floors lean toward the pale debris
	# (as in the Bryce photo); only steep concave walls take the darker gully colour.
	var cav := clampf(cavity, -1.0, 1.0) * _cavity
	if cav > 0.0:
		col = col.lerp(_debris, minf(cav * 0.35 * (1.0 - steep), 1.0))
		col = col.lerp(_gully, minf(cav * 0.25 * steep, 1.0))
		col = col.darkened(cav * 0.06)
	else:
		col = col.lightened(-cav * 0.05)
	col.a = v.z
	return col


## 生成一块地形的网格数据（后台线程调用）。顶点坐标相对地块原点。
func build_chunk(cx: int, cz: int, lod: int, want_rocks: bool) -> Dictionary:
	var t0 := Time.get_ticks_usec()
	var n: int = resolutions[lod]
	var step := chunk_size / n
	var w := n + 3
	var ox := cx * chunk_size
	var oz := cz * chunk_size
	var craters := craters_near(ox - step, oz - step, ox + chunk_size + step, oz + chunk_size + step)
	var total := w * w
	var heights := PackedFloat32Array()
	heights.resize(total)
	var attrs := PackedVector4Array()
	attrs.resize(total)
	for j in w:
		var z := oz + (j - 1) * step
		for i in w:
			var v := sample(ox + (i - 1) * step, z, craters)
			heights[j * w + i] = v.x
			attrs[j * w + i] = v
	var side := n + 1
	var ring := 4 * n
	var verts := PackedVector3Array()
	verts.resize(side * side + ring)
	var normals := PackedVector3Array()
	normals.resize(side * side + ring)
	var colors := PackedColorArray()
	colors.resize(side * side + ring)
	var inner := PackedFloat32Array()
	inner.resize(side * side)
	var cavity_ref: float = CAVITY_REF[mini(lod, CAVITY_REF.size() - 1)]
	var inv := 1.0 / (step * step * cavity_ref)
	var k := 0
	for j in range(1, n + 2):
		for i in range(1, n + 2):
			var idx := j * w + i
			var h := heights[idx]
			var nrm := Vector3(heights[idx - 1] - heights[idx + 1], 2.0 * step, heights[idx - w] - heights[idx + w]).normalized()
			var lap := (heights[idx - 1] + heights[idx + 1] + heights[idx - w] + heights[idx + w] - 4.0 * h) * inv
			verts[k] = Vector3((i - 1) * step, h, (j - 1) * step)
			normals[k] = nrm
			colors[k] = _color(ox + (i - 1) * step, oz + (j - 1) * step, attrs[idx], nrm, lap)
			inner[k] = h
			k += 1
	var depth := skirt_depth(lod)
	for p in ring:
		var g := perimeter_index(n, p)
		verts[k] = verts[g] - Vector3(0.0, depth, 0.0)
		normals[k] = normals[g]
		colors[k] = colors[g]
		k += 1
	var out := {"cx": cx, "cz": cz, "lod": lod, "vertices": verts, "normals": normals, "colors": colors, "heights": inner}
	if want_rocks and _rock_density > 0.0:
		out["rocks"] = _place_rocks(cx, cz, craters)
	out["ms"] = (Time.get_ticks_usec() - t0) / 1000.0
	return out


## 地块边框上第 p 个顶点在主网格中的下标。顺序：北边向东、东边向南、南边向西、西边向北。
static func perimeter_index(n: int, p: int) -> int:
	var side := n + 1
	if p < n:
		return p
	if p < 2 * n:
		return (p - n) * side + n
	if p < 3 * n:
		return n * side + (n - (p - 2 * n))
	return (n - (p - 3 * n)) * side


static func _build_indices(n: int) -> PackedInt32Array:
	var side := n + 1
	var ring := 4 * n
	var idx := PackedInt32Array()
	idx.resize(n * n * 6 + ring * 6)
	var k := 0
	# Godot front faces are clockwise as seen by the camera; (a, a+1, a+side) is clockwise from above.
	for j in n:
		for i in n:
			var a := j * side + i
			var c := a + side
			idx[k] = a
			idx[k + 1] = a + 1
			idx[k + 2] = c
			idx[k + 3] = a + 1
			idx[k + 4] = c + 1
			idx[k + 5] = c
			k += 6
	# Skirt: the perimeter loop keeps the outside on its left, so (top, bottom, next top) faces outward.
	var base := side * side
	for p in ring:
		var q := (p + 1) % ring
		var t0 := perimeter_index(n, p)
		var t1 := perimeter_index(n, q)
		idx[k] = t0
		idx[k + 1] = base + p
		idx[k + 2] = t1
		idx[k + 3] = t1
		idx[k + 4] = base + p
		idx[k + 5] = base + q
		k += 6
	return idx


## 碎石：多在土丘坡上，砂岩上很少，干河床和平地区附近没有。每块两种形状的 MultiMesh 缓冲
## （每个实例 12 个变换浮点 + 4 个颜色浮点）。
func _place_rocks(cx: int, cz: int, craters: Array[Vector4]) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = _mix32(cx * 0x632BE5AB) ^ (_mix32(cz * 0x85157AF5 + _seed_mix) << 20)
	var variants := [int(hash01(cx, cz, 900) * 4.0) % 4, int(hash01(cx, cz, 901) * 4.0) % 4]
	if variants[1] == variants[0]:
		variants[1] = (variants[0] + 1) % 4
	var buffers := [PackedFloat32Array(), PackedFloat32Array()]
	var candidates := int(90.0 * _rock_density)
	var ox := cx * chunk_size
	var oz := cz * chunk_size
	for r in candidates:
		var lx := rng.randf() * chunk_size
		var lz := rng.randf() * chunk_size
		var pick := rng.randi() % 2
		var size_t := rng.randf()
		var yaw := rng.randf() * TAU
		var tilt_x := rng.randf_range(-0.3, 0.3)
		var tilt_z := rng.randf_range(-0.3, 0.3)
		var stretch := Vector3(rng.randf_range(0.8, 1.4), rng.randf_range(0.4, 0.8), rng.randf_range(0.8, 1.4))
		var keep := rng.randf()
		var boulder := rng.randf() < 0.015
		var tint := rng.randf_range(0.85, 1.1)
		if zone_distance(ox + lx, oz + lz) < 30.0:
			continue
		var v := sample(ox + lx, oz + lz, craters)
		if keep > 0.55 * (1.0 - v.y) * (1.0 - 0.8 * v.z):
			continue
		var size := lerpf(0.15, _rock_max * 0.45, pow(size_t, 2.8)) * (3.0 if boulder else 1.0)
		var basis := Basis.from_euler(Vector3(tilt_x, yaw, tilt_z)) * Basis.from_scale(stretch * size)
		var origin := Vector3(lx, v.x - stretch.y * size * 0.25, lz)
		var b: PackedFloat32Array = buffers[pick]
		b.append_array(PackedFloat32Array([basis.x.x, basis.y.x, basis.z.x, origin.x, basis.x.y, basis.y.y, basis.z.y, origin.y, basis.x.z, basis.y.z, basis.z.z, origin.z, tint, tint * 0.97, tint * 0.95, 1.0]))
		buffers[pick] = b
	return {"variants": variants, "buffers": buffers}
