extends Node3D
## 07 号机库外观（Red Horizon 3D）。在 v11 机库外壳外面生成：拱形屋顶、波纹墙板、带警示条的门框、
## 东侧车间、西侧人员气闸、门前停机坪（画线、蓝色边灯、泛光灯杆、风向袋）、07 和 RED HORIZON 大字，
## 以及西侧风暴破口的临时修补（补板、篷布、绑带、沙袋、脚手架）。v11 模型、室内和正式灯光都不改。
##
## 运行时生成，约 0.1–0.2 秒。改参数：停止游戏，在检查器里改，再按 F5。
##
## 室内保持原样：镜头在机库室内范围时，只保留从大门看得到的门口部分（门框、门头、泛光灯、停机坪、
## 灯杆、风向袋），其余外观隐藏且不投影。旧屋顶板之间 6 cm、墙顶 3 cm 的缝和风暴破口会让室内看到
## 新外壳；这条规则来自计划批次 2026-09-13_0020 的逐像素实测。

const METAL_SHADER := preload("res://场景/机库外观/exterior_metal.gdshader")
const ART := "res://场景/机库开场3D/art/Red_Horizon_ARES07_v11_gameplay_"

# v11 外壳实测（data/v11_reference.json，Blender Y 取反为 Godot Z）。
const WALL_X := 18.44      # 侧墙外表面
const FRONT_Z := 30.55     # 正面墙墩和门楣外表面
const REAR_Z := -30.44     # 后墙外表面
const DOOR_X := 10.0       # 门洞半宽
const DOOR_TOP := 10.2     # 门楣底面
const GROUND := -0.2       # 地形平地高度
const SKIN := 0.06         # 新墙板离旧外表面的距离（避免闪烁）
const EAVE_Y := 15.32      # 拱脚，略高于旧屋顶模块顶面 15.24
const PLINTH_TOP := 1.2
const WALL_TOP := 14.9
const JAMB_X := 11.4
const HEADER_TOP := 13.0
const APRON_TOP := 0.03    # 新停机坪面层盖住旧门前坪（旧画线顶面 0.02）
# v11 风暴破口：西墙 z −24…−18 缺中上两排墙板（y 5–15），屋顶模块 0_8（x −17.97…−12.03）缺失。
const BREACH_Z0 := -24.0
const BREACH_Z1 := -18.0
const BREACH_WALL_Y := 5.0
const ROOF_HOLE := Rect2(-19.6, -25.2, 9.0, 8.4) # 新屋顶在破口处的开口（x, z），每边比旧洞大 ≥ 0.6 m
# 屋顶篷布覆盖范围（修补时用）。
const TARP_X0 := -19.2
const TARP_X1 := -12.4
const TARP_Z0 := -24.75
const TARP_Z1 := -17.25
# 镜头在这个范围里就算“在机库里”。
const INTERIOR_BOX := AABB(Vector3(-18.44, -1.0, -30.44), Vector3(36.88, 16.24, 60.99))

@export_group("屋顶")
## 拱顶比旧平顶高出多少米（屋脊约为 15.3 米加上这个值）
@export_range(3.0, 9.0, 0.1) var arch_rise := 6.0
## 两侧屋檐伸出墙外的距离（米）
@export_range(0.0, 2.0, 0.05) var overhang_side := 0.8
## 正面屋檐伸出距离（米）
@export_range(0.0, 2.0, 0.05) var overhang_front := 1.0
## 背面屋檐伸出距离（米）
@export_range(0.0, 2.0, 0.05) var overhang_rear := 0.6

@export_group("颜色")
@export var cladding_color := Color(0.63, 0.61, 0.57)
@export var roof_color := Color(0.56, 0.54, 0.51)
## 拱框、腰线和西墙大字
@export var accent_color := Color(0.58, 0.18, 0.08)
@export var steel_color := Color(0.21, 0.215, 0.225)
## 07 数字（写在深色底板上）
@export var number_color := Color(0.90, 0.84, 0.72)
## 临时修补的篷布
@export var tarp_color := Color(0.20, 0.34, 0.50)

@export_group("开关")
## 东侧车间（一排亮灯的窗）
@export var build_annex := true
## 西侧人员气闸
@export var build_airlock := true
## 门前停机坪、画线、蓝色边灯、泛光灯杆、风向袋
@export var build_apron := true
## 风暴破口的临时修补（补板、篷布、绑带、沙袋、脚手架）；关掉则破口保持撕裂敞开
@export var build_repair := true
## 07 和 RED HORIZON 大字
@export var show_lettering := true
## 室内也看得到修补（打开后，室内抬头看破口看到的是篷布而不是天空）
@export var repair_visible_inside := false
## 镜头进机库时隐藏看不到的外观。关掉会让室内透过屋顶缝和破口看到新外壳
@export var hide_from_inside := true
@export var collision_enabled := true

@export_group("灯")
@export var lights_enabled := true
@export_range(0.0, 20.0, 0.1) var flood_energy := 4.5
## 红色航空障碍灯每秒闪几次
@export_range(0.1, 3.0, 0.05) var beacon_flashes_per_second := 0.67
## 大字字体；不设就用系统字体：数字用 DIN Condensed，文字用 Avenir Next Condensed
## （DIN Condensed 的 N 在 TextMesh 里三角化失败，文字不能用它）
@export var sign_font: Font

var skin_x := 0.0
var front_skin_z := 0.0
var rear_skin_z := 0.0
var half_span := 0.0
var radius := 0.0
var center_y := 0.0
var z_front := 0.0
var z_rear := 0.0
var soffit_y := 0.0
var shell_t := 0.35
var segments := 48

var _builders := {}
var _mats := {}
var _zone := "out"
var _collide := false
var _col := Builder.new()
var _font_digits: Font
var _font_words: Font
var _outside_root: Node3D
var _repair_node: MeshInstance3D
var _beacon_mat: StandardMaterial3D
var _beacon_time := 0.0
var _build_ms := 0.0
var _lights := 0


class Builder:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	var mirror: Builder # receives collision triangles (positions only) while set

	func quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, na: Vector3, nb: Vector3, nc: Vector3, nd: Vector3,
			ua: Vector2, ub: Vector2, uc: Vector2, ud: Vector2, tangent: Vector3) -> void:
		var base := v.size()
		v.append_array(PackedVector3Array([a, b, c, d]))
		n.append_array(PackedVector3Array([na, nb, nc, nd]))
		uv.append_array(PackedVector2Array([ua, ub, uc, ud]))
		for i in 4:
			t.append_array(PackedFloat32Array([tangent.x, tangent.y, tangent.z, 1.0]))
		# Godot treats clockwise triangles as front faces; flip counter-clockwise input.
		if (b - a).cross(c - a).dot(na + nb + nc + nd) > 0.0:
			idx.append_array(PackedInt32Array([base, base + 2, base + 1, base, base + 3, base + 2]))
		else:
			idx.append_array(PackedInt32Array([base, base + 1, base + 2, base, base + 2, base + 3]))
		if mirror != null:
			mirror.v.append_array(PackedVector3Array([a, b, c, a, c, d]))

	func flat_quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, nn: Vector3,
			ua: Vector2, ub: Vector2, uc: Vector2, ud: Vector2, tangent: Vector3) -> void:
		quad(a, b, c, d, nn, nn, nn, nn, ua, ub, uc, ud, tangent)

	## Merges PrimitiveMesh / TextMesh arrays, transformed into place.
	func add_arrays(arrays: Array, xform: Transform3D) -> void:
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var norms: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var uvs := PackedVector2Array()
		if arrays[Mesh.ARRAY_TEX_UV] != null:
			uvs = arrays[Mesh.ARRAY_TEX_UV]
		var index := PackedInt32Array()
		if arrays[Mesh.ARRAY_INDEX] != null:
			index = arrays[Mesh.ARRAY_INDEX]
		if index.is_empty():
			index = PackedInt32Array(range(verts.size()))
		var base := v.size()
		var nbasis := xform.basis.inverse().transposed()
		for i in verts.size():
			v.append(xform * verts[i])
			var nn := (nbasis * norms[i]).normalized()
			n.append(nn)
			var tg := nn.cross(Vector3.UP)
			if tg.length_squared() < 0.0001:
				tg = nn.cross(Vector3.RIGHT)
			tg = tg.normalized()
			t.append_array(PackedFloat32Array([tg.x, tg.y, tg.z, 1.0]))
			uv.append(uvs[i] if i < uvs.size() else Vector2.ZERO)
		for k in index:
			idx.append(base + k)
		if mirror != null:
			for k in index:
				mirror.v.append(xform * verts[k])


func _ready() -> void:
	var t0 := Time.get_ticks_usec()
	_derive()
	_make_materials()
	_font_digits = sign_font if sign_font != null else _system_font(["DIN Condensed", "Avenir Next Condensed", "Arial Narrow"])
	_font_words = sign_font if sign_font != null else _system_font(["Avenir Next Condensed", "Arial Narrow", "Helvetica Neue"])
	# Parts only seen from outside: hidden while the camera is inside the hangar.
	_zone = "out"
	_collide = true
	_build_roof()
	_build_walls()
	if build_airlock:
		_build_airlock()
	if build_annex:
		_build_annex()
	_build_roof_equipment()
	_collide = false
	_build_beacons()
	if show_lettering:
		_build_outside_lettering()
	if build_repair:
		_zone = "repair"
		_build_repair()
	# Parts seen through the open door: always visible.
	_zone = "door"
	_collide = true
	_build_door_frame()
	_collide = false
	if build_apron:
		_build_apron()
	if show_lettering:
		_build_door_lettering()
	_commit()
	if lights_enabled:
		_build_lights()
	if collision_enabled:
		_build_collision()
	_build_ms = (Time.get_ticks_usec() - t0) / 1000.0


func _process(delta: float) -> void:
	_beacon_time += delta
	if _beacon_mat != null:
		var phase := fposmod(_beacon_time * beacon_flashes_per_second, 1.0)
		_beacon_mat.emission_energy_multiplier = 0.6 + 9.0 * exp(-phase * 7.0)
	var outside := true
	if hide_from_inside:
		var cam := get_viewport().get_camera_3d()
		if cam != null:
			outside = not INTERIOR_BOX.has_point(to_local(cam.global_position))
	if _outside_root != null:
		_outside_root.visible = outside
	if _repair_node != null:
		_repair_node.visible = outside or repair_visible_inside


## Build report for tests and the README numbers.
func stats() -> Dictionary:
	var zones := {}
	for key in _builders:
		var b: Builder = _builders[key]
		var name_key: String = key
		var zone := name_key.get_slice("@", 1)
		zones[zone] = int(zones.get(zone, 0)) + int(b.idx.size() / 3.0)
	return {"build_ms": _build_ms, "triangles_by_zone": zones, "surfaces": _builders.size(),
		"collision_triangles": int(_col.v.size() / 3.0), "lights": _lights,
		"crown_top_y": top_y(0.0), "half_span": half_span, "radius": radius}


# ------------------------------------------------------------------ shape of the arch

func _derive() -> void:
	skin_x = WALL_X + SKIN
	front_skin_z = FRONT_Z + SKIN
	rear_skin_z = REAR_Z - SKIN
	half_span = skin_x + overhang_side
	radius = (half_span * half_span + arch_rise * arch_rise) / (2.0 * arch_rise)
	center_y = EAVE_Y + arch_rise - radius
	z_front = front_skin_z + overhang_front
	z_rear = rear_skin_z - overhang_rear
	soffit_y = arch_y(skin_x)


func arch_y(x: float) -> float:
	return center_y + sqrt(maxf(radius * radius - x * x, 0.0))


func top_y(x: float) -> float:
	return arch_y(x) + shell_t


func arch_n(x: float) -> Vector3:
	return Vector3(x, arch_y(x) - center_y, 0.0).normalized()


# ------------------------------------------------------------------ geometry helpers

func _builder(mat: String) -> Builder:
	var key := mat + "@" + _zone
	if not _builders.has(key):
		_builders[key] = Builder.new()
	var b: Builder = _builders[key]
	b.mirror = _col if _collide else null
	return b


func _box_into(b: Builder, lo: Vector3, hi: Vector3) -> void:
	for side in 2:
		var x := hi.x if side == 0 else lo.x
		var nx := Vector3.RIGHT if side == 0 else Vector3.LEFT
		b.flat_quad(Vector3(x, lo.y, lo.z), Vector3(x, lo.y, hi.z), Vector3(x, hi.y, hi.z), Vector3(x, hi.y, lo.z), nx,
			Vector2(lo.z, lo.y), Vector2(hi.z, lo.y), Vector2(hi.z, hi.y), Vector2(lo.z, hi.y), Vector3.BACK)
	for side in 2:
		var y := hi.y if side == 0 else lo.y
		var ny := Vector3.UP if side == 0 else Vector3.DOWN
		b.flat_quad(Vector3(lo.x, y, lo.z), Vector3(hi.x, y, lo.z), Vector3(hi.x, y, hi.z), Vector3(lo.x, y, hi.z), ny,
			Vector2(lo.x, lo.z), Vector2(hi.x, lo.z), Vector2(hi.x, hi.z), Vector2(lo.x, hi.z), Vector3.RIGHT)
	for side in 2:
		var z := hi.z if side == 0 else lo.z
		var nz := Vector3.BACK if side == 0 else Vector3.FORWARD
		b.flat_quad(Vector3(lo.x, lo.y, z), Vector3(hi.x, lo.y, z), Vector3(hi.x, hi.y, z), Vector3(lo.x, hi.y, z), nz,
			Vector2(lo.x, lo.y), Vector2(hi.x, lo.y), Vector2(hi.x, hi.y), Vector2(lo.x, hi.y), Vector3.RIGHT)


func _xbox(mat: String, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> void:
	_box_into(_builder(mat), Vector3(minf(x0, x1), minf(y0, y1), minf(z0, z1)), Vector3(maxf(x0, x1), maxf(y0, y1), maxf(z0, z1)))


## Invisible collision volume.
func _col_box(lo: Vector3, hi: Vector3) -> void:
	var tmp := Builder.new()
	tmp.mirror = _col
	_box_into(tmp, lo, hi)


func _prim(mat: String, mesh: PrimitiveMesh, xform: Transform3D) -> void:
	_builder(mat).add_arrays(mesh.get_mesh_arrays(), xform)


func _cyl(r_top: float, r_bottom: float, height: float, sides := 12) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = r_top
	c.bottom_radius = r_bottom
	c.height = height
	c.radial_segments = sides
	c.rings = 1
	return c


func _sphere(r: float) -> SphereMesh:
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2.0
	s.radial_segments = 12
	s.rings = 6
	return s


func _boxmesh(size: Vector3) -> BoxMesh:
	var b := BoxMesh.new()
	b.size = size
	return b


## A round tube from a to b (scaffold, poles).
func _tube(mat: String, a: Vector3, b: Vector3, r: float, sides := 6) -> void:
	var axis := b - a
	var length_m := axis.length()
	var y := axis / length_m
	var x := y.cross(Vector3.FORWARD) if absf(y.dot(Vector3.FORWARD)) < 0.9 else y.cross(Vector3.RIGHT)
	x = x.normalized()
	_prim(mat, _cyl(r, r, length_m, sides), Transform3D(Basis(x, y, x.cross(y)), (a + b) * 0.5))


## Basis whose Y is `up`, turned by `yaw` around it.
func _basis_up(up: Vector3, yaw: float) -> Basis:
	var fwd := Vector3.BACK.rotated(up, yaw)
	var x := up.cross(fwd).normalized()
	return Basis(x, up, x.cross(up).normalized())


## Deterministic noise in [-0.5, 0.5) for torn edges.
func _jag(i: int, salt: float) -> float:
	return fposmod(sin(i * 12.9898 + salt) * 43758.5453, 1.0) - 0.5


## Parts of [z0, z1] outside the cut interval (empty when the cut covers the whole band).
func _keep_outside(z0: float, z1: float, cut: Vector2) -> Array[Vector2]:
	var out: Array[Vector2] = []
	if cut.x > z0 + 0.01:
		out.append(Vector2(z0, minf(cut.x, z1)))
	if cut.y < z1 - 0.01:
		out.append(Vector2(maxf(cut.y, z0), z1))
	return out


## A rectangle swept over the arch between z0 and z1, from arch_y+inner to arch_y+outer.
## The outer face carries UV.x along z, so corrugation follows the curve like real arched sheeting.
## `hole` (x, z) is cut out with a jagged z edge per segment and closed with edge faces.
func _arch_band(mat: String, z0: float, z1: float, inner: float, outer: float, hole := Rect2()) -> void:
	var b := _builder(mat)
	var s := 0.0
	var prev_in := false
	var prev_h := Vector2.ZERO
	var cut := Vector2.ZERO
	for i in segments:
		var x0 := -half_span + 2.0 * half_span * i / segments
		var x1 := -half_span + 2.0 * half_span * (i + 1) / segments
		var n0 := arch_n(x0)
		var n1 := arch_n(x1)
		var o0 := arch_y(x0) + outer
		var o1 := arch_y(x1) + outer
		var i0 := arch_y(x0) + inner
		var i1 := arch_y(x1) + inner
		var ds := Vector2(x1 - x0, o1 - o0).length()
		var xc := (x0 + x1) * 0.5
		var in_hole := hole.size.x > 0.0 and xc > hole.position.x and xc < hole.end.x
		var spans: Array[Vector2] = [Vector2(z0, z1)]
		if in_hole:
			cut = Vector2(hole.position.y + _jag(i, 1.7) * 1.2, hole.end.y + _jag(i, 5.3) * 1.2)
			spans = _keep_outside(z0, z1, cut)
		for sp in spans:
			b.quad(Vector3(x0, o0, sp.x), Vector3(x1, o1, sp.x), Vector3(x1, o1, sp.y), Vector3(x0, o0, sp.y), n0, n1, n1, n0,
				Vector2(sp.x, s), Vector2(sp.x, s + ds), Vector2(sp.y, s + ds), Vector2(sp.y, s), Vector3.BACK)
			b.quad(Vector3(x0, i0, sp.x), Vector3(x1, i1, sp.x), Vector3(x1, i1, sp.y), Vector3(x0, i0, sp.y), -n0, -n1, -n1, -n0,
				Vector2(sp.x, s), Vector2(sp.x, s + ds), Vector2(sp.y, s + ds), Vector2(sp.y, s), Vector3.BACK)
		for side in 2:
			var z := z1 if side == 0 else z0
			if in_hole and z > cut.x and z < cut.y:
				continue
			var nz := Vector3.BACK if side == 0 else Vector3.FORWARD
			b.flat_quad(Vector3(x0, i0, z), Vector3(x1, i1, z), Vector3(x1, o1, z), Vector3(x0, o0, z), nz,
				Vector2(x0, i0), Vector2(x1, i1), Vector2(x1, o1), Vector2(x0, o0), Vector3.RIGHT)
		if in_hole:
			if cut.x > z0 and cut.x < z1:
				b.flat_quad(Vector3(x0, i0, cut.x), Vector3(x1, i1, cut.x), Vector3(x1, o1, cut.x), Vector3(x0, o0, cut.x), Vector3.BACK,
					Vector2(x0, i0), Vector2(x1, i1), Vector2(x1, o1), Vector2(x0, o0), Vector3.RIGHT)
			if cut.y > z0 and cut.y < z1:
				b.flat_quad(Vector3(x0, i0, cut.y), Vector3(x1, i1, cut.y), Vector3(x1, o1, cut.y), Vector3(x0, o0, cut.y), Vector3.FORWARD,
					Vector2(x0, i0), Vector2(x1, i1), Vector2(x1, o1), Vector2(x0, o0), Vector3.RIGHT)
		if i > 0 and in_hole != prev_in:
			var h := cut if in_hole else prev_h
			h = Vector2(maxf(h.x, z0), minf(h.y, z1))
			if h.y > h.x:
				var nx := Vector3.RIGHT if in_hole else Vector3.LEFT
				b.flat_quad(Vector3(x0, i0, h.x), Vector3(x0, i0, h.y), Vector3(x0, o0, h.y), Vector3(x0, o0, h.x), nx,
					Vector2(h.x, i0), Vector2(h.y, i0), Vector2(h.y, o0), Vector2(h.x, o0), Vector3.BACK)
		prev_in = in_hole
		prev_h = cut if in_hole else prev_h
		s += ds
	for side in 2:
		var x := -half_span if side == 0 else half_span
		var nx := Vector3.LEFT if side == 0 else Vector3.RIGHT
		var yi := arch_y(x) + inner
		var yo := arch_y(x) + outer
		var caps: Array[Vector2] = [Vector2(z0, z1)]
		if hole.size.x > 0.0 and x > hole.position.x - 0.01 and x < hole.end.x:
			caps = _keep_outside(z0, z1, Vector2(hole.position.y, hole.end.y))
		for c in caps:
			b.flat_quad(Vector3(x, yi, c.x), Vector3(x, yi, c.y), Vector3(x, yo, c.y), Vector3(x, yo, c.x), nx,
				Vector2(c.x, yi), Vector2(c.y, yi), Vector2(c.y, yo), Vector2(c.x, yo), Vector3.BACK)


## A thin sheet lying on the arch between x0..x1 and z0..z1 (repair patches).
func _arch_patch(mat: String, x0: float, x1: float, z0: float, z1: float, lift: float) -> void:
	var b := _builder(mat)
	var steps := maxi(2, int((x1 - x0) / 0.8))
	var thick := 0.03
	var s := 0.0
	for i in steps:
		var xa := x0 + (x1 - x0) * i / steps
		var xb := x0 + (x1 - x0) * (i + 1) / steps
		var na := arch_n(xa)
		var nb := arch_n(xb)
		var ya := top_y(xa) + lift
		var yb := top_y(xb) + lift
		var ds := Vector2(xb - xa, yb - ya).length()
		b.quad(Vector3(xa, ya + thick, z0), Vector3(xb, yb + thick, z0), Vector3(xb, yb + thick, z1), Vector3(xa, ya + thick, z1), na, nb, nb, na,
			Vector2(z0, s), Vector2(z0, s + ds), Vector2(z1, s + ds), Vector2(z1, s), Vector3.BACK)
		b.quad(Vector3(xa, ya, z0), Vector3(xb, yb, z0), Vector3(xb, yb, z1), Vector3(xa, ya, z1), -na, -nb, -nb, -na,
			Vector2(z0, s), Vector2(z0, s + ds), Vector2(z1, s + ds), Vector2(z1, s), Vector3.BACK)
		b.flat_quad(Vector3(xa, ya, z1), Vector3(xb, yb, z1), Vector3(xb, yb + thick, z1), Vector3(xa, ya + thick, z1), Vector3.BACK,
			Vector2(xa, 0), Vector2(xb, 0), Vector2(xb, thick), Vector2(xa, thick), Vector3.RIGHT)
		b.flat_quad(Vector3(xa, ya, z0), Vector3(xb, yb, z0), Vector3(xb, yb + thick, z0), Vector3(xa, ya + thick, z0), Vector3.FORWARD,
			Vector2(xa, 0), Vector2(xb, 0), Vector2(xb, thick), Vector2(xa, thick), Vector3.RIGHT)
		s += ds
	for side in 2:
		var x := x0 if side == 0 else x1
		var y := top_y(x) + lift
		b.flat_quad(Vector3(x, y, z0), Vector3(x, y, z1), Vector3(x, y + thick, z1), Vector3(x, y + thick, z0), Vector3.LEFT if side == 0 else Vector3.RIGHT,
			Vector2(z0, 0), Vector2(z1, 0), Vector2(z1, thick), Vector2(z0, thick), Vector3.BACK)


func _gable(z: float, normal: Vector3) -> void:
	var b := _builder("clad")
	for i in segments:
		var x0 := -skin_x + 2.0 * skin_x * i / segments
		var x1 := -skin_x + 2.0 * skin_x * (i + 1) / segments
		var y0 := arch_y(x0)
		var y1 := arch_y(x1)
		b.flat_quad(Vector3(x0, WALL_TOP, z), Vector3(x1, WALL_TOP, z), Vector3(x1, y1, z), Vector3(x0, y0, z), normal,
			Vector2(x0, WALL_TOP), Vector2(x1, WALL_TOP), Vector2(x1, y1), Vector2(x0, y0), Vector3.RIGHT)
		# Back face closes the void between the old flat roof and the arch (seen through the breach).
		b.flat_quad(Vector3(x0, WALL_TOP, z), Vector3(x1, WALL_TOP, z), Vector3(x1, y1, z), Vector3(x0, y0, z), -normal,
			Vector2(x0, WALL_TOP), Vector2(x1, WALL_TOP), Vector2(x1, y1), Vector2(x0, y0), Vector3.RIGHT)


func _wall_x(x: float, normal: Vector3, z0: float, z1: float, y0: float, y1: float) -> void:
	_builder("clad").flat_quad(Vector3(x, y0, z0), Vector3(x, y0, z1), Vector3(x, y1, z1), Vector3(x, y1, z0), normal,
		Vector2(z0, y0), Vector2(z1, y0), Vector2(z1, y1), Vector2(z0, y1), Vector3.BACK)


func _wall_z(z: float, normal: Vector3, x0: float, x1: float, y0: float, y1: float) -> void:
	_builder("clad").flat_quad(Vector3(x0, y0, z), Vector3(x1, y0, z), Vector3(x1, y1, z), Vector3(x0, y1, z), normal,
		Vector2(x0, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(x0, y1), Vector3.RIGHT)


# ------------------------------------------------------------------ building (outside only)

func _build_roof() -> void:
	_arch_band("roof", z_rear, z_front, 0.0, shell_t, ROOF_HOLE)
	for k in range(-4, 5):
		var z := 6.0 * k
		_arch_band("steel", z - 0.2, z + 0.2, shell_t - 0.02, shell_t + 0.45, ROOF_HOLE)
	_arch_band("accent", z_front - 0.7, z_front + 0.06, -0.7, shell_t + 0.3)
	_arch_band("accent", z_rear - 0.06, z_rear + 0.48, -0.7, shell_t + 0.3)
	_xbox("steel", half_span - 0.05, half_span + 0.3, EAVE_Y - 0.3, EAVE_Y + 0.12, z_rear, z_front)
	_xbox("steel", -half_span + 0.05, -half_span - 0.3, EAVE_Y - 0.3, EAVE_Y + 0.12, z_rear, ROOF_HOLE.position.y)
	_xbox("steel", -half_span + 0.05, -half_span - 0.3, EAVE_Y - 0.3, EAVE_Y + 0.12, ROOF_HOLE.end.y, z_front)
	_gable(front_skin_z, Vector3.BACK)
	_gable(rear_skin_z, Vector3.FORWARD)


func _build_walls() -> void:
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		var x := sx * skin_x
		if side == 0:
			_wall_x(x, Vector3(sx, 0, 0), rear_skin_z, front_skin_z, PLINTH_TOP, soffit_y)
		else:
			# West wall keeps the storm breach open.
			_wall_x(x, Vector3(sx, 0, 0), rear_skin_z, BREACH_Z0, PLINTH_TOP, soffit_y)
			_wall_x(x, Vector3(sx, 0, 0), BREACH_Z1, front_skin_z, PLINTH_TOP, soffit_y)
			_wall_x(x, Vector3(sx, 0, 0), BREACH_Z0, BREACH_Z1, PLINTH_TOP, BREACH_WALL_Y)
		_xbox("accent", x, x + sx * 0.03, 4.4, 5.0, rear_skin_z, front_skin_z)
		_xbox("concrete", sx * WALL_X, sx * (skin_x + 0.3), GROUND - 0.1, PLINTH_TOP, rear_skin_z - 0.3, front_skin_z + 0.3)
		for k in range(-4, 5):
			var z := 6.0 * k
			if side == 1 and is_equal_approx(z, BREACH_Z0):
				z = BREACH_Z0 - 0.25 # pilasters flanking the breach stay out of its opening
			elif side == 1 and is_equal_approx(z, BREACH_Z1):
				z = BREACH_Z1 + 0.25
			_xbox("steel", x, x + sx * 0.42, PLINTH_TOP, soffit_y, z - 0.2, z + 0.2)
		_xbox("steel", x - sx * 0.05, x + sx * 0.31, PLINTH_TOP, soffit_y, front_skin_z - 0.05, front_skin_z + 0.31)
		_xbox("steel", x - sx * 0.05, x + sx * 0.31, PLINTH_TOP, soffit_y, rear_skin_z + 0.05, rear_skin_z - 0.31)
		_wall_z(front_skin_z, Vector3.BACK, sx * JAMB_X, x, PLINTH_TOP, WALL_TOP)
		_xbox("accent", sx * JAMB_X, x, 4.4, 5.0, front_skin_z, front_skin_z + 0.03)
		_xbox("concrete", sx * JAMB_X, sx * (skin_x + 0.3), GROUND - 0.1, PLINTH_TOP, FRONT_Z, front_skin_z + 0.3)
	_wall_z(front_skin_z, Vector3.BACK, -JAMB_X, JAMB_X, HEADER_TOP, WALL_TOP)
	_wall_z(rear_skin_z, Vector3.FORWARD, -skin_x, skin_x, PLINTH_TOP, WALL_TOP)
	_xbox("accent", -skin_x, skin_x, 4.4, 5.0, rear_skin_z - 0.03, rear_skin_z)
	_xbox("concrete", -skin_x - 0.3, skin_x + 0.3, GROUND - 0.1, PLINTH_TOP, rear_skin_z - 0.3, REAR_Z)
	for k in range(-2, 3):
		var px := 6.0 * k
		_xbox("steel", px - 0.2, px + 0.2, PLINTH_TOP, WALL_TOP, rear_skin_z - 0.42, rear_skin_z)


func _build_annex() -> void:
	# East workshop: the shaded side gets a row of lit windows.
	var x0 := 18.8
	var x1 := 26.5
	var z0 := -22.0
	var z1 := 4.0
	var top := 7.0
	_builder("clad").flat_quad(Vector3(x1, GROUND, z0), Vector3(x1, GROUND, z1), Vector3(x1, top, z1), Vector3(x1, top, z0), Vector3.RIGHT,
		Vector2(z0, GROUND), Vector2(z1, GROUND), Vector2(z1, top), Vector2(z0, top), Vector3.BACK)
	_wall_z(z1, Vector3.BACK, x0, x1, GROUND, top)
	_wall_z(z0, Vector3.FORWARD, x0, x1, GROUND, top)
	_xbox("roof", x0 - 0.2, x1 + 0.4, top, top + 0.45, z0 - 0.4, z1 + 0.4)
	_xbox("accent", x1, x1 + 0.03, 5.6, 6.0, z0, z1)
	_xbox("concrete", x0, x1 + 0.25, GROUND - 0.1, 0.6, z0 - 0.25, z1 + 0.25)
	for k in 6:
		var z := z0 + 2.2 + 4.3 * k
		_xbox("window", x1, x1 + 0.05, 3.4, 4.8, z - 1.1, z + 1.1)
		_xbox("steel", x1, x1 + 0.12, 3.3, 3.4, z - 1.2, z + 1.2)
		_xbox("steel", x1, x1 + 0.12, 4.8, 4.9, z - 1.2, z + 1.2)
	for wxi in [21.0, 24.4]:
		var wx: float = wxi
		_xbox("window", wx - 1.0, wx + 1.0, 3.4, 4.8, z1, z1 + 0.05)
	_xbox("dark", 22.2, 23.6, 0.0, 2.4, z1, z1 + 0.06)
	_xbox("steel", 21.9, 23.9, 2.6, 2.75, z1, z1 + 0.9)
	# Rooftop air unit.
	_xbox("steel", 21.0, 23.4, top + 0.45, top + 1.55, -12.0, -9.6)
	_xbox("dark", 21.6, 22.8, top + 1.55, top + 1.6, -11.4, -10.2)


func _build_airlock() -> void:
	# West personnel airlock on the sunlit side.
	_xbox("clad", -22.2, -18.8, GROUND, 3.8, 13.0, 17.5)
	_xbox("roof", -22.45, -18.8, 3.8, 4.1, 12.75, 17.75)
	_xbox("hazard", -22.25, -22.2, 0.0, 3.2, 13.9, 16.6)
	_prim("dark", _cyl(1.05, 1.05, 0.2, 24), Transform3D(Basis(Vector3.FORWARD, PI / 2.0), Vector3(-22.3, 1.6, 15.25)))
	_prim("amber", _sphere(0.18), Transform3D(Basis.IDENTITY, Vector3(-22.35, 3.4, 15.25)))


func _build_roof_equipment() -> void:
	_xbox("steel", -0.7, 0.7, top_y(0.7) - 0.05, top_y(0.0) + 0.55, -27.0, 3.0)
	for p in [Vector2(7.5, -20.0), Vector2(-7.5, -20.0), Vector2(7.5, -9.0), Vector2(-7.5, -9.0)]:
		var at: Vector2 = p
		var base := top_y(absf(at.x) + 1.5) - 0.05
		_xbox("steel", at.x - 1.5, at.x + 1.5, base, base + 1.9, at.y - 1.1, at.y + 1.1)
		_prim("dark", _cyl(0.6, 0.6, 0.08, 16), Transform3D(Basis.IDENTITY, Vector3(at.x, base + 1.94, at.y)))
	# Comms mast with a dish at the rear of the roof.
	var mast := Vector3(-8.0, top_y(8.0) - 0.1, -25.0)
	_prim("steel", _cyl(0.16, 0.22, 9.0, 10), Transform3D(Basis.IDENTITY, mast + Vector3(0, 4.5, 0)))
	var dish := Basis(Vector3.RIGHT, deg_to_rad(-35.0)) * Basis(Vector3.FORWARD, deg_to_rad(20.0))
	_prim("paint", _cyl(1.3, 0.25, 0.45, 18), Transform3D(dish, mast + Vector3(0.9, 6.0, 0)))
	_prim("steel", _cyl(0.03, 0.03, 2.5, 6), Transform3D(Basis.IDENTITY, mast + Vector3(0.35, 8.6, 0.2)))


func _build_beacons() -> void:
	# Red aviation obstruction lights: eave corners, both crown ends and the mast top.
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		_prim("beacon", _sphere(0.2), Transform3D(Basis.IDENTITY, Vector3(sx * half_span, EAVE_Y + 0.55, z_front - 0.3)))
		_prim("beacon", _sphere(0.2), Transform3D(Basis.IDENTITY, Vector3(sx * half_span, EAVE_Y + 0.55, z_rear + 0.3)))
	_prim("beacon", _sphere(0.22), Transform3D(Basis.IDENTITY, Vector3(0, top_y(0.0) + 0.6, z_front - 0.3)))
	_prim("beacon", _sphere(0.22), Transform3D(Basis.IDENTITY, Vector3(0, top_y(0.0) + 0.6, z_rear + 0.3)))
	_prim("beacon", _sphere(0.28), Transform3D(Basis.IDENTITY, Vector3(-8.0, top_y(8.0) + 9.1, -25.0)))


# ------------------------------------------------------------------ lettering

func _text_arrays(txt: String, height_m: float, depth: float) -> Array:
	var digits := txt.is_valid_int()
	var tm := TextMesh.new()
	tm.font = _font_digits if digits else _font_words
	tm.text = txt
	tm.font_size = 64
	tm.pixel_size = height_m / (64.0 * 0.72) # digit height ≈ 0.72 em
	tm.depth = depth
	tm.curve_step = 0.5 if digits else 0.75 # glyph pixels per curve step; finer only multiplies triangles
	tm.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tm.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return tm.get_mesh_arrays()


func _arrays_aabb(arrays: Array) -> AABB:
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var box := AABB(verts[0], Vector3.ZERO)
	for p in verts:
		box = box.expand(p)
	return box


## Cream digits on a dark painted board, on a gable facing +Z (facing = 1) or -Z (facing = -1).
func _number_board(txt: String, height_m: float, center: Vector3, facing: float) -> void:
	var arrays := _text_arrays(txt, height_m, 0.06)
	var box := _arrays_aabb(arrays)
	var margin := height_m * 0.22
	var half_w := maxf(absf(box.position.x), absf(box.end.x)) + margin
	var half_h := maxf(absf(box.position.y), absf(box.end.y)) + margin
	_xbox("paint_dark", center.x - half_w, center.x + half_w, center.y - half_h, center.y + half_h, center.z, center.z + facing * 0.04)
	var turn := Basis.IDENTITY if facing > 0.0 else Basis(Vector3.UP, PI)
	_builder("paint").add_arrays(arrays, Transform3D(turn, center + Vector3(0, 0, facing * 0.07)))


## Text painted flat, readable when flying toward the hangar (-Z). On the roof it is dropped onto the arch.
func _flat_text(mat: String, txt: String, height_m: float, z_center: float, on_roof: bool) -> void:
	var arrays := _text_arrays(txt, height_m, 0.02)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var norms: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var lay := Basis(Vector3.RIGHT, -PI / 2.0)
	for i in verts.size():
		var p := lay * verts[i]
		p.z += z_center
		p.y += (top_y(p.x) + 0.03) if on_roof else (APRON_TOP + 0.013)
		verts[i] = p
		norms[i] = lay * norms[i]
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	_builder(mat).add_arrays(arrays, Transform3D.IDENTITY)


func _build_outside_lettering() -> void:
	_number_board("07", 3.6, Vector3(0, 18.0, front_skin_z + 0.01), 1.0)
	_number_board("07", 3.0, Vector3(0, 17.7, rear_skin_z - 0.01), -1.0)
	_builder("accent").add_arrays(_text_arrays("RED HORIZON", 1.8, 0.05),
		Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(-skin_x - 0.05, 9.6, 3.0)))
	_flat_text("paint", "07", 9.0, 15.0, true)


func _build_door_lettering() -> void:
	_builder("paint").add_arrays(_text_arrays("RED HORIZON  ·  ARES FLIGHT OPS", 0.7, 0.03),
		Transform3D(Basis.IDENTITY, Vector3(0, 11.75, FRONT_Z + 1.215)))
	if build_apron:
		_flat_text("paint_white", "07", 7.0, 88.0, false)


# ------------------------------------------------------------------ temporary repair of the breach

func _tarp_y(x: float, z: float) -> float:
	var u := clampf((x - TARP_X0) / (TARP_X1 - TARP_X0), 0.0, 1.0)
	var w := clampf((z - TARP_Z0) / (TARP_Z1 - TARP_Z0), 0.0, 1.0)
	var sag := 0.5 * pow(sin(PI * u), 0.7) * pow(sin(PI * w), 0.7)
	var wrinkle := 0.035 * sin(x * 3.1 + z * 1.7) * sin(z * 2.3 - x * 0.9)
	return top_y(x) + 0.07 - sag + wrinkle * (1.0 - 0.6 * sag)


func _tarp_normal(x: float, z: float) -> Vector3:
	var e := 0.05
	var dx := (_tarp_y(x + e, z) - _tarp_y(x - e, z)) / (2.0 * e)
	var dz := (_tarp_y(x, z + e) - _tarp_y(x, z - e)) / (2.0 * e)
	return Vector3(-dx, 1.0, -dz).normalized()


func _wall_tarp_x(y: float, z: float) -> float:
	var u := clampf((z + 24.3) / 6.6, 0.0, 1.0)
	var w := clampf((y - 9.0) / 6.95, 0.0, 1.0)
	var billow := 0.28 * pow(sin(PI * u), 0.8) * pow(sin(PI * w), 0.9)
	return -18.64 - billow + 0.03 * sin(y * 2.7 + z * 1.3) * sin(z * 2.1 - y * 0.7)


func _wall_tarp_normal(y: float, z: float) -> Vector3:
	var e := 0.05
	var dy := (_wall_tarp_x(y + e, z) - _wall_tarp_x(y - e, z)) / (2.0 * e)
	var dz := (_wall_tarp_x(y, z + e) - _wall_tarp_x(y, z - e)) / (2.0 * e)
	return Vector3(-1.0, dy, dz).normalized()


func _build_repair() -> void:
	# Roof: galvanized sheets bolted over three torn edges, a strapped tarp over the rest.
	_collide = true
	_arch_patch("patch", -12.9, -10.2, -25.9, -16.2, 0.03)
	_arch_patch("patch", -19.25, -12.7, -25.9, -24.45, 0.035)
	_arch_patch("patch", -19.25, -12.7, -17.55, -16.1, 0.035)
	_roof_tarp()
	_collide = false
	for z in [-23.2, -21.0, -18.8]:
		_strap_x(z, TARP_X0 - 0.05, TARP_X1 + 0.6)
	for x in [-16.4, -14.0]:
		_strap_z(x, TARP_Z0 - 0.5, TARP_Z1 + 0.5)
	var bags := [Vector2(-18.4, -24.9), Vector2(-16.2, -25.0), Vector2(-14.0, -24.9), Vector2(-18.2, -17.1),
		Vector2(-15.8, -17.0), Vector2(-13.6, -17.1), Vector2(-12.2, -23.0), Vector2(-12.2, -20.6), Vector2(-12.3, -18.4)]
	for i in bags.size():
		var at: Vector2 = bags[i]
		var basis := _basis_up(arch_n(at.x), _jag(i, 3.3) * 1.2)
		_prim("sandbag", _boxmesh(Vector3(0.62, 0.22, 0.4)), Transform3D(basis, Vector3(at.x, top_y(at.x) + 0.18, at.y)))
	# Spare sheets stacked on the roof behind the hole.
	for k in 3:
		var basis := _basis_up(arch_n(-13.0), deg_to_rad(4.0 * k - 3.0))
		_prim("patch", _boxmesh(Vector3(2.2, 0.03, 1.1)), Transform3D(basis, Vector3(-13.0, top_y(-13.0) + 0.03 + 0.035 * k, -27.1)))
	# West wall: two mismatched sheets over the lower part of the hole, a billowing tarp above.
	_collide = true
	_xbox("patch", -18.56, -18.60, 4.95, 9.7, -24.05, -21.0)
	_xbox("patch", -18.57, -18.61, 4.95, 9.2, -21.1, -17.95)
	_collide = false
	_wall_tarp()
	# Scaffold in front of the wall breach.
	_scaffold()
	_col_box(Vector3(-21.05, GROUND, -25.1), Vector3(-19.45, 16.8, -16.9))


func _roof_tarp() -> void:
	var b := _builder("tarp")
	var nx := 24
	var nz := 24
	for i in nx:
		for j in nz:
			var xa := lerpf(TARP_X0, TARP_X1, float(i) / nx)
			var xb := lerpf(TARP_X0, TARP_X1, float(i + 1) / nx)
			var za := lerpf(TARP_Z0, TARP_Z1, float(j) / nz)
			var zb := lerpf(TARP_Z0, TARP_Z1, float(j + 1) / nz)
			b.quad(Vector3(xa, _tarp_y(xa, za), za), Vector3(xb, _tarp_y(xb, za), za), Vector3(xb, _tarp_y(xb, zb), zb), Vector3(xa, _tarp_y(xa, zb), zb),
				_tarp_normal(xa, za), _tarp_normal(xb, za), _tarp_normal(xb, zb), _tarp_normal(xa, zb),
				Vector2(xa, za), Vector2(xb, za), Vector2(xb, zb), Vector2(xa, zb), Vector3.RIGHT)


func _strap_x(z: float, x0: float, x1: float) -> void:
	var b := _builder("strap")
	var steps := 18
	for i in steps:
		var xa := lerpf(x0, x1, float(i) / steps)
		var xb := lerpf(x0, x1, float(i + 1) / steps)
		var ya := _tarp_y(xa, z) + 0.02
		var yb := _tarp_y(xb, z) + 0.02
		var na := _tarp_normal(xa, z)
		var nb := _tarp_normal(xb, z)
		b.quad(Vector3(xa, ya, z - 0.05), Vector3(xb, yb, z - 0.05), Vector3(xb, yb, z + 0.05), Vector3(xa, ya, z + 0.05), na, nb, nb, na,
			Vector2(xa, 0), Vector2(xb, 0), Vector2(xb, 0.1), Vector2(xa, 0.1), Vector3.RIGHT)


func _strap_z(x: float, z0: float, z1: float) -> void:
	var b := _builder("strap")
	var steps := 18
	for i in steps:
		var za := lerpf(z0, z1, float(i) / steps)
		var zb := lerpf(z0, z1, float(i + 1) / steps)
		var ya := _tarp_y(x, za) + 0.02
		var yb := _tarp_y(x, zb) + 0.02
		var na := _tarp_normal(x, za)
		var nb := _tarp_normal(x, zb)
		b.quad(Vector3(x - 0.05, ya, za), Vector3(x + 0.05, ya, za), Vector3(x + 0.05, yb, zb), Vector3(x - 0.05, yb, zb), na, na, nb, nb,
			Vector2(0, za), Vector2(0.1, za), Vector2(0.1, zb), Vector2(0, zb), Vector3.RIGHT)


func _wall_tarp() -> void:
	var b := _builder("tarp")
	var ny := 14
	var nz := 14
	for i in ny:
		for j in nz:
			var ya := lerpf(9.0, 15.95, float(i) / ny)
			var yb := lerpf(9.0, 15.95, float(i + 1) / ny)
			var za := lerpf(-24.3, -17.7, float(j) / nz)
			var zb := lerpf(-24.3, -17.7, float(j + 1) / nz)
			b.quad(Vector3(_wall_tarp_x(ya, za), ya, za), Vector3(_wall_tarp_x(ya, zb), ya, zb), Vector3(_wall_tarp_x(yb, zb), yb, zb), Vector3(_wall_tarp_x(yb, za), yb, za),
				_wall_tarp_normal(ya, za), _wall_tarp_normal(ya, zb), _wall_tarp_normal(yb, zb), _wall_tarp_normal(yb, za),
				Vector2(za, ya), Vector2(zb, ya), Vector2(zb, yb), Vector2(za, yb), Vector3.BACK)
	var s := _builder("strap")
	for zi in [-22.6, -19.4]:
		var z: float = zi
		for i in 12:
			var ya := lerpf(9.1, 15.9, float(i) / 12.0)
			var yb := lerpf(9.1, 15.9, float(i + 1) / 12.0)
			var xa := _wall_tarp_x(ya, z) - 0.02
			var xb := _wall_tarp_x(yb, z) - 0.02
			s.flat_quad(Vector3(xa, ya, z - 0.05), Vector3(xa, ya, z + 0.05), Vector3(xb, yb, z + 0.05), Vector3(xb, yb, z - 0.05), Vector3.LEFT,
				Vector2(0, ya), Vector2(0.1, ya), Vector2(0.1, yb), Vector2(0, yb), Vector3.BACK)


func _scaffold() -> void:
	var xs: Array[float] = [-19.55, -20.95]
	var zs: Array[float] = [-24.9, -22.3, -19.7, -17.1]
	var top := 16.8
	for x in xs:
		for z in zs:
			_tube("scaffold", Vector3(x, GROUND, z), Vector3(x, top, z), 0.045)
			_xbox("scaffold", x - 0.12, x + 0.12, GROUND, GROUND + 0.02, z - 0.12, z + 0.12)
	for k in 8:
		var y := 1.0 + 2.0 * k
		for x in xs:
			_tube("scaffold", Vector3(x, y, zs[0] - 0.15), Vector3(x, y, zs[3] + 0.15), 0.04)
		for z in zs:
			_tube("scaffold", Vector3(xs[1] - 0.1, y, z), Vector3(xs[0] + 0.1, y, z), 0.035)
	for k in 4:
		var y0 := 1.0 + 4.0 * k
		_tube("scaffold", Vector3(xs[1] - 0.06, y0, zs[k % 3]), Vector3(xs[1] - 0.06, minf(y0 + 4.0, top), zs[k % 3 + 1]), 0.03)
	for yb in [5.0, 9.0, 13.0]:
		var y: float = yb
		_xbox("plank", xs[1] + 0.05, xs[0] - 0.05, y + 0.04, y + 0.09, zs[0] - 0.1, zs[3] + 0.1)
	# Warning sign on the outer face and an amber lamp on top.
	_xbox("sign", -21.06, -21.02, 2.4, 3.3, -21.8, -20.2)
	_builder("ink").add_arrays(_text_arrays("REPAIR", 0.45, 0.02), Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(-21.08, 2.85, -21.0)))
	_prim("amber", _sphere(0.15), Transform3D(Basis.IDENTITY, Vector3(xs[1], top + 0.15, zs[0])))


# ------------------------------------------------------------------ door zone (always visible)

func _build_door_frame() -> void:
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		_xbox("steel", sx * DOOR_X, sx * JAMB_X, 0.0, DOOR_TOP, FRONT_Z, FRONT_Z + 0.95)
		_xbox("hazard", sx * (DOOR_X - 0.03), sx * (JAMB_X + 0.03), 0.0, 2.4, FRONT_Z, FRONT_Z + 0.98)
	_xbox("steel", -JAMB_X, JAMB_X, DOOR_TOP, HEADER_TOP, FRONT_Z, FRONT_Z + 1.2)
	_xbox("hazard", -DOOR_X, DOOR_X, DOOR_TOP, DOOR_TOP + 0.55, FRONT_Z + 1.2, FRONT_Z + 1.23)
	for fx in [-6.5, 0.0, 6.5]:
		var x: float = fx
		_xbox("steel", x - 0.7, x + 0.7, 9.85, DOOR_TOP, FRONT_Z + 0.5, FRONT_Z + 1.15)
		_xbox("flood", x - 0.6, x + 0.6, 9.8, 9.85, FRONT_Z + 0.55, FRONT_Z + 1.1)


func _build_apron() -> void:
	# One slab resurfaces the old launch apron (x ±14) and widens/extends it; its walkable top stays at 0.
	_xbox("apron", -21.0, 21.0, -0.25, APRON_TOP, FRONT_Z + 0.01, 118.0)
	_col_box(Vector3(-21.0, -0.25, FRONT_Z + 0.01), Vector3(21.0, 0.0, 118.0))
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		_xbox("paint_white", sx * 19.4, sx * 19.6, APRON_TOP, APRON_TOP + 0.012, 31.5, 118.0)
	_xbox("paint_yellow", -0.15, 0.15, APRON_TOP, APRON_TOP + 0.012, FRONT_Z + 0.2, 118.0)
	_xbox("paint_yellow", -19.0, 19.0, APRON_TOP, APRON_TOP + 0.012, 58.0, 58.3)
	_xbox("paint_yellow", -19.0, 19.0, APRON_TOP, APRON_TOP + 0.012, 58.7, 59.0)
	# Blue edge lights.
	for k in 8:
		var z := 34.0 + 12.0 * k
		for side in 2:
			var sx := 1.0 if side == 0 else -1.0
			_prim("steel", _cyl(0.08, 0.08, 0.5, 8), Transform3D(Basis.IDENTITY, Vector3(sx * 21.35, 0.25, z)))
			_prim("edge_blue", _sphere(0.13), Transform3D(Basis.IDENTITY, Vector3(sx * 21.35, 0.58, z)))
	# Flood-light masts beside the front corners, clear of the take-off turn; they collide.
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		var foot := Vector3(sx * 27.0, GROUND, 27.0)
		_collide = true
		_prim("steel", _cyl(0.14, 0.24, 14.2, 10), Transform3D(Basis.IDENTITY, foot + Vector3(0, 7.1, 0)))
		_collide = false
		var head := foot + Vector3(0, 14.0, 0)
		var head_basis := Basis.looking_at(Vector3(sx * 8.0, 0, 52.0) - head, Vector3.UP)
		_prim("steel", _boxmesh(Vector3(2.0, 0.9, 0.45)), Transform3D(head_basis, head))
		_prim("flood", _boxmesh(Vector3(1.8, 0.75, 0.05)), Transform3D(head_basis, head + head_basis * Vector3(0, 0, -0.25)))
	# Windsock downwind of the terrain's prevailing wind (35°).
	var pole := Vector3(-33.0, GROUND, 62.0)
	_collide = true
	_prim("steel", _cyl(0.07, 0.09, 6.6, 8), Transform3D(Basis.IDENTITY, pole + Vector3(0, 3.3, 0)))
	_collide = false
	var wind := Vector3(sin(deg_to_rad(35.0)), -0.12, cos(deg_to_rad(35.0))).normalized()
	var xb := Vector3.UP.cross(wind).normalized()
	_prim("windsock", _cyl(0.16, 0.42, 2.6, 12), Transform3D(Basis(xb, wind, xb.cross(wind)), pole + Vector3(0, 6.5, 0) + wind * 1.3))


func _build_lights() -> void:
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		_spot(Vector3(sx * 6.5, 9.7, FRONT_Z + 0.85), Vector3(sx * 8.5, 0, 46.0), 40.0, 40.0)
		if build_apron:
			var head := Vector3(sx * 27.0, GROUND + 14.0, 27.0)
			var head_basis := Basis.looking_at(Vector3(sx * 8.0, 0, 52.0) - head, Vector3.UP)
			_spot(head + head_basis * Vector3(0, 0, -0.4), Vector3(sx * 8.0, 0, 52.0), 60.0, 34.0)


func _spot(pos: Vector3, target: Vector3, reach: float, angle: float) -> void:
	var l := SpotLight3D.new()
	l.name = "ExteriorFlood%d" % _lights
	l.light_color = Color(1.0, 0.86, 0.68)
	l.light_energy = flood_energy
	l.spot_range = reach
	l.spot_angle = angle
	l.shadow_enabled = false
	add_child(l)
	l.look_at_from_position(pos, target, Vector3.UP)
	_lights += 1


# ------------------------------------------------------------------ meshes, materials, collision

func _commit() -> void:
	_outside_root = Node3D.new()
	_outside_root.name = "OutsideOnly"
	add_child(_outside_root)
	var meshes := {"door": ArrayMesh.new(), "out": ArrayMesh.new(), "repair": ArrayMesh.new()}
	for key in _builders:
		var b: Builder = _builders[key]
		if b.v.is_empty():
			continue
		var name_key: String = key
		var mesh: ArrayMesh = meshes[name_key.get_slice("@", 1)]
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = b.v
		arrays[Mesh.ARRAY_NORMAL] = b.n
		arrays[Mesh.ARRAY_TANGENT] = b.t
		arrays[Mesh.ARRAY_TEX_UV] = b.uv
		arrays[Mesh.ARRAY_INDEX] = b.idx
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.surface_set_material(mesh.get_surface_count() - 1, _mats[name_key.get_slice("@", 0)])
	_mesh_node("DoorZone", meshes["door"], self)
	_mesh_node("Shell", meshes["out"], _outside_root)
	var repair: ArrayMesh = meshes["repair"]
	if repair.get_surface_count() > 0:
		_repair_node = _mesh_node("TemporaryRepair", repair, self)


func _mesh_node(node_name: String, mesh: ArrayMesh, parent: Node) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	mi.mesh = mesh
	parent.add_child(mi)
	return mi


func _build_collision() -> void:
	if _col.v.is_empty():
		return
	var shape := ConcavePolygonShape3D.new()
	shape.backface_collision = true
	shape.set_faces(_col.v)
	var body := StaticBody3D.new()
	body.name = "ExteriorCollision"
	body.collision_layer = 1 # same layer as the v11 hangar: player, launch sweep, flight and chase camera all see it
	body.collision_mask = 0
	var cs := CollisionShape3D.new()
	cs.shape = shape
	body.add_child(cs)
	add_child(body)


func _system_font(names: PackedStringArray) -> Font:
	var f := SystemFont.new()
	f.font_names = names
	f.font_weight = 700
	return f


func _make_materials() -> void:
	var grime := load(ART + "paintedmetal_albedo.png") as Texture2D
	var wall_grime := load(ART + "wallpanel_albedo.png") as Texture2D
	var rust := load(ART + "rustymetal_albedo.png") as Texture2D
	var concrete := load(ART + "concrete_albedo.png") as Texture2D
	_mats["clad"] = _metal(wall_grime, cladding_color, 0.22, 0.85, 0.5, 0.3, 0.0, 1.0)
	_mats["roof"] = _metal(grime, roof_color, 0.32, 0.9, 0.5, 0.35, 0.35, 1.2)
	_mats["patch"] = _metal(rust, Color(0.62, 0.63, 0.64), 0.18, 0.8, 0.42, 0.65, 0.1, 0.0)
	_mats["steel"] = _std(steel_color, grime, 0.18, 0.55, 0.5)
	_mats["dark"] = _std(Color(0.08, 0.085, 0.09), grime, 0.2, 0.4, 0.6)
	_mats["accent"] = _std(accent_color, grime, 0.2, 0.15, 0.6)
	_mats["concrete"] = _std(Color(0.60, 0.56, 0.52), concrete, 0.12, 0.0, 0.85)
	_mats["apron"] = _std(Color(0.52, 0.49, 0.46), concrete, 0.08, 0.0, 0.9)
	_mats["hazard"] = _std(Color(1, 1, 1), _stripes(), 1.0 / 0.9, 0.1, 0.6)
	_mats["paint"] = _std(number_color, grime, 0.3, 0.0, 0.7)
	_mats["paint_dark"] = _std(Color(0.09, 0.09, 0.10), grime, 0.2, 0.1, 0.7)
	_mats["paint_white"] = _std(Color(0.84, 0.83, 0.80), concrete, 0.1, 0.0, 0.8)
	_mats["paint_yellow"] = _std(Color(0.86, 0.63, 0.12), concrete, 0.1, 0.0, 0.75)
	_mats["windsock"] = _std(Color(0.9, 0.33, 0.08), grime, 1.0, 0.0, 0.8)
	_mats["scaffold"] = _std(Color(0.62, 0.63, 0.64), grime, 1.0, 0.8, 0.4)
	_mats["plank"] = _std(Color(0.48, 0.49, 0.50), rust, 0.5, 0.6, 0.55)
	_mats["strap"] = _std(Color(0.85, 0.42, 0.08), grime, 1.0, 0.0, 0.7)
	_mats["sandbag"] = _std(Color(0.62, 0.52, 0.38), concrete, 0.5, 0.0, 0.95)
	_mats["sign"] = _std(Color(0.86, 0.66, 0.10), grime, 0.5, 0.0, 0.6)
	_mats["ink"] = _std(Color(0.05, 0.05, 0.05), grime, 0.5, 0.0, 0.6)
	var tarp := _std(tarp_color, wall_grime, 0.25, 0.0, 0.85)
	tarp.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mats["tarp"] = tarp
	_mats["flood"] = _glow(Color(1.0, 0.86, 0.66), 6.0)
	_mats["window"] = _glow(Color(0.55, 0.85, 0.95), 2.2)
	_mats["amber"] = _glow(Color(1.0, 0.55, 0.10), 6.0)
	_mats["edge_blue"] = _glow(Color(0.25, 0.45, 1.0), 6.0)
	_beacon_mat = _glow(Color(1.0, 0.08, 0.04), 8.0)
	_mats["beacon"] = _beacon_mat


func _metal(grime: Texture2D, color: Color, pitch: float, slope: float, rough: float, metal_amount: float, roof_dust: float, seam_every: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = METAL_SHADER
	m.set_shader_parameter("base_color", color)
	m.set_shader_parameter("grime_tex", grime)
	m.set_shader_parameter("rib_pitch", pitch)
	m.set_shader_parameter("rib_slope", slope)
	m.set_shader_parameter("roughness", rough)
	m.set_shader_parameter("metallic", metal_amount)
	m.set_shader_parameter("roof_dust", roof_dust)
	m.set_shader_parameter("seam_every", seam_every)
	return m


func _std(color: Color, tex: Texture2D, tile: float, metal_amount: float, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.albedo_texture = tex
	m.uv1_scale = Vector3(tile, tile, 1.0)
	m.metallic = metal_amount
	m.roughness = rough
	return m


func _glow(color: Color, energy: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(color.r * 0.3, color.g * 0.3, color.b * 0.3)
	m.emission_enabled = true
	m.emission = color
	m.emission_energy_multiplier = energy
	return m


func _stripes() -> ImageTexture:
	var img := Image.create_empty(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var band := int((x + y) / 16.0) % 2
			img.set_pixel(x, y, Color(0.86, 0.66, 0.10) if band == 0 else Color(0.06, 0.06, 0.06))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)
