extends Node3D
## Concept A blockout (plan batch only): an arched-roof exterior wrapped around the unchanged v11 shell.
## Built at runtime inside a throwaway project copy for screenshots and cost measurements. Not game code:
## no collision, no LOD, props are separate nodes. The implementation batch rebuilds this properly.

const METAL_SHADER := "res://_plan/exterior_metal.gdshader"
const ART := "res://场景/机库开场3D/art/Red_Horizon_ARES07_v11_gameplay_"
# Measured v11 shell (data/v11_reference.json, Blender Y flipped to Godot Z).
const WALL_X := 18.44      # outer face of the side wall panels
const FRONT_Z := 30.55     # outer face of the door piers and lintel
const REAR_Z := -30.44     # outer face of the rear wall modules
const DOOR_X := 10.0       # half width of the door opening
const DOOR_TOP := 10.2     # underside of the lintel
const GROUND := -0.2       # terrain flat-zone height
const SKIN := 0.06         # new cladding sits this far outside the old faces (no z-fighting)
const EAVE_Y := 15.32      # just above the old roof modules (15.24)
const PLINTH_TOP := 1.2
const WALL_TOP := 14.9
const JAMB_X := 11.4
const HEADER_TOP := 13.0
# v11 storm breach (missing west wall panels y 5-15 and roof module 0_8, z -24..-18).
# The new skin keeps it open, a little larger outside, so interior daylight and sight lines survive.
const BREACH_Z0 := -24.0
const BREACH_Z1 := -18.0
const BREACH_WALL_Y := 5.0
const ROOF_HOLE := Rect2(-19.6, -25.2, 9.0, 8.4) # x from the west eave to -10.6, z -25.2..-16.8
# Inside this box the camera is in the hangar. Then only what can be seen out through the door stays
# (door frame, header, floods, apron and ground props); everything else hides: roof level, wall cladding,
# pilasters, plinth, annex, airlock, wall lettering, breach debris. Measured on the concept: hiding only the
# undersides left 0.45% of the breach views changed, hiding the roof level still 0.3-0.4%: the 6 cm gaps
# between old roof modules, the 3 cm slits along the walls and the storm breach show the new walls too.
const INTERIOR_BOX := AABB(Vector3(-18.44, -1.0, -30.44), Vector3(36.88, 16.24, 60.99))

var rise := 6.0
var overhang_side := 0.8
var overhang_front := 1.0
var overhang_rear := 0.6
var shell_t := 0.35
var segments := 48
var with_lights := true

var skin_x := 0.0
var front_skin_z := 0.0
var rear_skin_z := 0.0
var half_span := 0.0
var radius := 0.0
var center_y := 0.0
var z_front := 0.0
var z_rear := 0.0
var soffit_y := 0.0

var builders := {}
var mats := {}
var extra_nodes := 0
var lights := 0
var roof_mesh: MeshInstance3D
var roof_props: Node3D


class Builder:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()

	func quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, na: Vector3, nb: Vector3, nc: Vector3, nd: Vector3,
			ua: Vector2, ub: Vector2, uc: Vector2, ud: Vector2, tangent: Vector3) -> void:
		var base := v.size()
		v.append_array(PackedVector3Array([a, b, c, d]))
		n.append_array(PackedVector3Array([na, nb, nc, nd]))
		uv.append_array(PackedVector2Array([ua, ub, uc, ud]))
		for i in 4:
			t.append_array(PackedFloat32Array([tangent.x, tangent.y, tangent.z, 1.0]))
		var avg := na + nb + nc + nd
		# Godot treats clockwise triangles as front faces; flip counter-clockwise input.
		if (b - a).cross(c - a).dot(avg) > 0.0:
			idx.append_array(PackedInt32Array([base, base + 2, base + 1, base, base + 3, base + 2]))
		else:
			idx.append_array(PackedInt32Array([base, base + 1, base + 2, base, base + 2, base + 3]))

	func flat_quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, nn: Vector3,
			ua: Vector2, ub: Vector2, uc: Vector2, ud: Vector2, tangent: Vector3) -> void:
		quad(a, b, c, d, nn, nn, nn, nn, ua, ub, uc, ud, tangent)


func _ready() -> void:
	skin_x = WALL_X + SKIN
	front_skin_z = FRONT_Z + SKIN
	rear_skin_z = REAR_Z - SKIN
	half_span = skin_x + overhang_side
	radius = (half_span * half_span + rise * rise) / (2.0 * rise)
	center_y = EAVE_Y + rise - radius
	z_front = front_skin_z + overhang_front
	z_rear = rear_skin_z - overhang_rear
	soffit_y = arch_y(skin_x)
	roof_props = Node3D.new()
	roof_props.name = "OutsideOnlyProps"
	add_child(roof_props)
	make_materials()
	build_roof()
	build_walls()
	build_door_frame()
	build_annex_and_airlock()
	build_roof_equipment()
	build_apron()
	build_breach()
	commit()
	build_props()
	build_signage()


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or roof_mesh == null:
		return
	var outside := not INTERIOR_BOX.has_point(cam.global_position)
	roof_mesh.visible = outside
	roof_props.visible = outside


func stats() -> Dictionary:
	var surfaces := {}
	var total := 0
	for key in builders:
		var b: Builder = builders[key]
		var tris := int(b.idx.size() / 3.0)
		surfaces[key] = {"vertices": b.v.size(), "triangles": tris}
		total += tris
	return {"surfaces": surfaces, "shell_triangles": total, "extra_nodes": extra_nodes, "lights": lights,
		"arch": {"half_span": half_span, "rise": rise, "radius": radius, "crown_top_y": top_y(0.0),
			"z_front": z_front, "z_rear": z_rear, "soffit_y": soffit_y}}


# ---------------------------------------------------------------- geometry helpers

func builder(key: String) -> Builder:
	if not builders.has(key):
		builders[key] = Builder.new()
	return builders[key]


func arch_y(x: float) -> float:
	return center_y + sqrt(maxf(radius * radius - x * x, 0.0))


func top_y(x: float) -> float:
	return arch_y(x) + shell_t


func arch_n(x: float) -> Vector3:
	return Vector3(x, arch_y(x) - center_y, 0.0).normalized()


func box(key: String, lo: Vector3, hi: Vector3) -> void:
	var b := builder(key)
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


func xbox(key: String, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> void:
	box(key, Vector3(minf(x0, x1), minf(y0, y1), minf(z0, z1)), Vector3(maxf(x0, x1), maxf(y0, y1), maxf(z0, z1)))


## Deterministic noise in [-0.5, 0.5) for torn edges.
func jag(i: int, salt: float) -> float:
	return fposmod(sin(i * 12.9898 + salt) * 43758.5453, 1.0) - 0.5


## A rectangle swept over the arch between z0 and z1, from arch_y+inner to arch_y+outer.
## Its outer face carries UV.x along z, so corrugation ribs follow the curve like real arched sheeting.
## hole (x, z rectangle) is cut out with a jagged z edge per segment and closed with edge faces.
func arch_band(key: String, z0: float, z1: float, inner: float, outer: float, hole := Rect2(), attic := "") -> void:
	var b := builder(key)
	# Underside above the old ceiling and torn edges go to the attic builder (hidden while the camera is inside).
	var ab := b if attic.is_empty() else builder(attic)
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
			cut = Vector2(hole.position.y + jag(i, 1.7) * 1.2, hole.end.y + jag(i, 5.3) * 1.2)
			spans = keep_outside(z0, z1, cut)
		var over_ceiling := absf(xc) < WALL_X
		for sp in spans:
			b.quad(Vector3(x0, o0, sp.x), Vector3(x1, o1, sp.x), Vector3(x1, o1, sp.y), Vector3(x0, o0, sp.y), n0, n1, n1, n0,
				Vector2(sp.x, s), Vector2(sp.x, s + ds), Vector2(sp.y, s + ds), Vector2(sp.y, s), Vector3.BACK)
			# Split the underside at the old end walls: overhangs stay visible, the part above the ceiling is attic.
			for piece in split_at_walls(sp):
				var ub := ab if over_ceiling and piece.z > 0.5 else b
				ub.quad(Vector3(x0, i0, piece.x), Vector3(x1, i1, piece.x), Vector3(x1, i1, piece.y), Vector3(x0, i0, piece.y), -n0, -n1, -n1, -n0,
					Vector2(piece.x, s), Vector2(piece.x, s + ds), Vector2(piece.y, s + ds), Vector2(piece.y, s), Vector3.BACK)
		for side in 2:
			var z := z1 if side == 0 else z0
			if in_hole and z > cut.x and z < cut.y:
				continue
			var nz := Vector3.BACK if side == 0 else Vector3.FORWARD
			b.flat_quad(Vector3(x0, i0, z), Vector3(x1, i1, z), Vector3(x1, o1, z), Vector3(x0, o0, z), nz,
				Vector2(x0, i0), Vector2(x1, i1), Vector2(x1, o1), Vector2(x0, o0), Vector3.RIGHT)
		if in_hole:
			# Torn sheet edges facing into the hole.
			if cut.x > z0 and cut.x < z1:
				ab.flat_quad(Vector3(x0, i0, cut.x), Vector3(x1, i1, cut.x), Vector3(x1, o1, cut.x), Vector3(x0, o0, cut.x), Vector3.BACK,
					Vector2(x0, i0), Vector2(x1, i1), Vector2(x1, o1), Vector2(x0, o0), Vector3.RIGHT)
			if cut.y > z0 and cut.y < z1:
				ab.flat_quad(Vector3(x0, i0, cut.y), Vector3(x1, i1, cut.y), Vector3(x1, o1, cut.y), Vector3(x0, o0, cut.y), Vector3.FORWARD,
					Vector2(x0, i0), Vector2(x1, i1), Vector2(x1, o1), Vector2(x0, o0), Vector3.RIGHT)
		if i > 0 and in_hole != prev_in:
			var h := cut if in_hole else prev_h
			h = Vector2(maxf(h.x, z0), minf(h.y, z1))
			if h.y > h.x:
				var nx := Vector3.RIGHT if in_hole else Vector3.LEFT
				ab.flat_quad(Vector3(x0, i0, h.x), Vector3(x0, i0, h.y), Vector3(x0, o0, h.y), Vector3(x0, o0, h.x), nx,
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
			caps = keep_outside(z0, z1, Vector2(hole.position.y, hole.end.y))
		for c in caps:
			b.flat_quad(Vector3(x, yi, c.x), Vector3(x, yi, c.y), Vector3(x, yo, c.y), Vector3(x, yo, c.x), nx,
				Vector2(c.x, yi), Vector2(c.y, yi), Vector2(c.y, yo), Vector2(c.x, yo), Vector3.BACK)


## Pieces of a z span split at the old end walls; z = 1.0 marks the piece above the old ceiling.
func split_at_walls(sp: Vector2) -> Array[Vector3]:
	var out: Array[Vector3] = []
	var cuts: Array[float] = [sp.x]
	for w in [REAR_Z, FRONT_Z]:
		var zw: float = w
		if zw > sp.x and zw < sp.y:
			cuts.append(zw)
	cuts.append(sp.y)
	for k in cuts.size() - 1:
		var mid := (cuts[k] + cuts[k + 1]) * 0.5
		out.append(Vector3(cuts[k], cuts[k + 1], 1.0 if mid > REAR_Z and mid < FRONT_Z else 0.0))
	return out


## Parts of [z0, z1] outside the cut interval (empty when the cut covers the whole band).
func keep_outside(z0: float, z1: float, cut: Vector2) -> Array[Vector2]:
	var out: Array[Vector2] = []
	if cut.x > z0 + 0.01:
		out.append(Vector2(z0, minf(cut.x, z1)))
	if cut.y < z1 - 0.01:
		out.append(Vector2(maxf(cut.y, z0), z1))
	return out


func gable(z: float, normal: Vector3) -> void:
	var b := builder("clad_R")
	for i in segments:
		var x0 := -skin_x + 2.0 * skin_x * i / segments
		var x1 := -skin_x + 2.0 * skin_x * (i + 1) / segments
		var y0 := arch_y(x0)
		var y1 := arch_y(x1)
		b.flat_quad(Vector3(x0, WALL_TOP, z), Vector3(x1, WALL_TOP, z), Vector3(x1, y1, z), Vector3(x0, y0, z), normal,
			Vector2(x0, WALL_TOP), Vector2(x1, WALL_TOP), Vector2(x1, y1), Vector2(x0, y0), Vector3.RIGHT)
		# Back face: closes the void between the old flat roof and the arch, seen through the storm breach.
		b.flat_quad(Vector3(x0, WALL_TOP, z), Vector3(x1, WALL_TOP, z), Vector3(x1, y1, z), Vector3(x0, y0, z), -normal,
			Vector2(x0, WALL_TOP), Vector2(x1, WALL_TOP), Vector2(x1, y1), Vector2(x0, y0), Vector3.RIGHT)


func wall_x(x: float, normal: Vector3, z0: float, z1: float, y0: float, y1: float) -> void:
	builder("clad_R").flat_quad(Vector3(x, y0, z0), Vector3(x, y0, z1), Vector3(x, y1, z1), Vector3(x, y1, z0), normal,
		Vector2(z0, y0), Vector2(z1, y0), Vector2(z1, y1), Vector2(z0, y1), Vector3.BACK)


func wall_z(z: float, normal: Vector3, x0: float, x1: float, y0: float, y1: float) -> void:
	builder("clad_R").flat_quad(Vector3(x0, y0, z), Vector3(x1, y0, z), Vector3(x1, y1, z), Vector3(x0, y1, z), normal,
		Vector2(x0, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(x0, y1), Vector3.RIGHT)


# ---------------------------------------------------------------- building parts

func build_roof() -> void:
	# Keys ending in _R go to the roof-level mesh (hidden while the camera is inside the hangar).
	arch_band("roof_R", z_rear, z_front, 0.0, shell_t, ROOF_HOLE)
	for k in range(-4, 5):
		var z := 6.0 * k
		arch_band("steel_R", z - 0.2, z + 0.2, shell_t - 0.02, shell_t + 0.45, ROOF_HOLE)
	arch_band("accent_R", z_front - 0.7, z_front + 0.06, -0.7, shell_t + 0.3)
	arch_band("accent_R", z_rear - 0.06, z_rear + 0.48, -0.7, shell_t + 0.3)
	xbox("steel_R", half_span - 0.05, half_span + 0.3, EAVE_Y - 0.3, EAVE_Y + 0.12, z_rear, z_front)
	xbox("steel_R", -half_span + 0.05, -half_span - 0.3, EAVE_Y - 0.3, EAVE_Y + 0.12, z_rear, ROOF_HOLE.position.y)
	xbox("steel_R", -half_span + 0.05, -half_span - 0.3, EAVE_Y - 0.3, EAVE_Y + 0.12, ROOF_HOLE.end.y, z_front)


func build_walls() -> void:
	gable(front_skin_z, Vector3.BACK)
	gable(rear_skin_z, Vector3.FORWARD)
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		var x := sx * skin_x
		if side == 0:
			wall_x(x, Vector3(sx, 0, 0), rear_skin_z, front_skin_z, PLINTH_TOP, soffit_y)
		else:
			wall_x(x, Vector3(sx, 0, 0), rear_skin_z, BREACH_Z0, PLINTH_TOP, soffit_y)
			wall_x(x, Vector3(sx, 0, 0), BREACH_Z1, front_skin_z, PLINTH_TOP, soffit_y)
			wall_x(x, Vector3(sx, 0, 0), BREACH_Z0, BREACH_Z1, PLINTH_TOP, BREACH_WALL_Y)
		xbox("accent_R", x, x + sx * 0.03, 4.4, 5.0, rear_skin_z, front_skin_z)
		xbox("concrete_R", sx * WALL_X, sx * (skin_x + 0.3), GROUND - 0.1, PLINTH_TOP, rear_skin_z - 0.3, front_skin_z + 0.3)
		for k in range(-4, 5):
			var z := 6.0 * k
			if side == 1 and is_equal_approx(z, BREACH_Z0):
				z = BREACH_Z0 - 0.25 # keep the pilasters flanking the wall breach out of its opening
			elif side == 1 and is_equal_approx(z, BREACH_Z1):
				z = BREACH_Z1 + 0.25
			xbox("steel_R", x, x + sx * 0.42, PLINTH_TOP, soffit_y, z - 0.2, z + 0.2)
		# corner trims
		xbox("steel_R", x - sx * 0.05, x + sx * 0.31, PLINTH_TOP, soffit_y, front_skin_z - 0.05, front_skin_z + 0.31)
		xbox("steel_R", x - sx * 0.05, x + sx * 0.31, PLINTH_TOP, soffit_y, rear_skin_z + 0.05, rear_skin_z - 0.31)
		# front piers beside the door
		wall_z(front_skin_z, Vector3.BACK, sx * JAMB_X, x, PLINTH_TOP, WALL_TOP)
		xbox("accent_R", sx * JAMB_X, x, 4.4, 5.0, front_skin_z, front_skin_z + 0.03)
		xbox("concrete_R", sx * JAMB_X, sx * (skin_x + 0.3), GROUND - 0.1, PLINTH_TOP, FRONT_Z, front_skin_z + 0.3)
	wall_z(front_skin_z, Vector3.BACK, -JAMB_X, JAMB_X, HEADER_TOP, WALL_TOP)
	wall_z(rear_skin_z, Vector3.FORWARD, -skin_x, skin_x, PLINTH_TOP, WALL_TOP)
	xbox("accent_R", -skin_x, skin_x, 4.4, 5.0, rear_skin_z - 0.03, rear_skin_z)
	xbox("concrete_R", -skin_x - 0.3, skin_x + 0.3, GROUND - 0.1, PLINTH_TOP, rear_skin_z - 0.3, REAR_Z)
	for k in range(-2, 3):
		var x := 6.0 * k
		xbox("steel_R", x - 0.2, x + 0.2, PLINTH_TOP, WALL_TOP, rear_skin_z - 0.42, rear_skin_z)


func build_door_frame() -> void:
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		xbox("steel", sx * DOOR_X, sx * JAMB_X, 0.0, DOOR_TOP, FRONT_Z, FRONT_Z + 0.95)
		xbox("hazard", sx * (DOOR_X - 0.03), sx * (JAMB_X + 0.03), 0.0, 2.4, FRONT_Z, FRONT_Z + 0.98)
	xbox("steel", -JAMB_X, JAMB_X, DOOR_TOP, HEADER_TOP, FRONT_Z, FRONT_Z + 1.2)
	xbox("hazard", -DOOR_X, DOOR_X, DOOR_TOP, DOOR_TOP + 0.55, FRONT_Z + 1.2, FRONT_Z + 1.23)
	for x in [-6.5, 0.0, 6.5]:
		var cx: float = x
		xbox("steel", cx - 0.7, cx + 0.7, 9.85, DOOR_TOP, FRONT_Z + 0.5, FRONT_Z + 1.15)
		xbox("flood", cx - 0.6, cx + 0.6, 9.8, 9.85, FRONT_Z + 0.55, FRONT_Z + 1.1)


func build_annex_and_airlock() -> void:
	# East workshop annex: the shaded side gets lit windows.
	var x0 := 18.8
	var x1 := 26.5
	var z0 := -22.0
	var z1 := 4.0
	var top := 7.0
	builder("clad_R").flat_quad(Vector3(x1, GROUND, z0), Vector3(x1, GROUND, z1), Vector3(x1, top, z1), Vector3(x1, top, z0), Vector3.RIGHT,
		Vector2(z0, GROUND), Vector2(z1, GROUND), Vector2(z1, top), Vector2(z0, top), Vector3.BACK)
	wall_z(z1, Vector3.BACK, x0, x1, GROUND, top)
	wall_z(z0, Vector3.FORWARD, x0, x1, GROUND, top)
	xbox("roof_R", x0 - 0.2, x1 + 0.4, top, top + 0.45, z0 - 0.4, z1 + 0.4)
	xbox("accent_R", x1, x1 + 0.03, 5.6, 6.0, z0, z1)
	xbox("concrete_R", x0, x1 + 0.25, GROUND - 0.1, 0.6, z0 - 0.25, z1 + 0.25)
	for k in 6:
		var z := z0 + 2.2 + 4.3 * k
		xbox("window_R", x1, x1 + 0.05, 3.4, 4.8, z - 1.1, z + 1.1)
		xbox("steel_R", x1, x1 + 0.12, 3.3, 3.4, z - 1.2, z + 1.2)
	for x in [21.0, 24.4]:
		var wx: float = x
		xbox("window_R", wx - 1.0, wx + 1.0, 3.4, 4.8, z1, z1 + 0.05)
	xbox("dark_R", 22.2, 23.6, 0.0, 2.4, z1, z1 + 0.06)
	xbox("steel_R", 21.9, 23.9, 2.6, 2.75, z1, z1 + 0.9)
	# West personnel airlock on the sunlit side.
	xbox("clad_R", -22.2, -18.8, GROUND, 3.8, 13.0, 17.5)
	xbox("roof_R", -22.45, -18.8, 3.8, 4.1, 12.75, 17.75)
	xbox("hazard_R", -22.25, -22.2, 0.0, 3.2, 13.9, 16.6)


func build_roof_equipment() -> void:
	xbox("steel_R", -0.7, 0.7, top_y(0.7) - 0.05, top_y(0.0) + 0.55, -27.0, 3.0)
	for p in [Vector2(7.5, -20.0), Vector2(-7.5, -20.0), Vector2(7.5, -9.0), Vector2(-7.5, -9.0)]:
		var at: Vector2 = p
		var base := top_y(absf(at.x) + 1.5) - 0.05
		xbox("steel_R", at.x - 1.5, at.x + 1.5, base, base + 1.9, at.y - 1.1, at.y + 1.1)
		xbox("dark_R", at.x - 0.7, at.x + 0.7, base + 1.9, base + 1.98, at.y - 0.7, at.y + 0.7)


func build_apron() -> void:
	xbox("apron", -21.0, 21.0, -0.25, 0.0, 46.0, 118.0)
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		xbox("apron", sx * 14.0, sx * 21.0, -0.25, 0.0, front_skin_z + 0.3, 46.0)
		xbox("paint_white", sx * 19.4, sx * 19.6, 0.0, 0.012, 31.5, 118.0)
	xbox("paint_yellow", -0.15, 0.15, 0.0, 0.012, 31.5, 118.0)
	xbox("paint_yellow", -19.0, 19.0, 0.0, 0.012, 58.0, 58.3)
	xbox("paint_yellow", -19.0, 19.0, 0.0, 0.012, 58.7, 59.0)


## Torn details around the storm breach. Everything stays outside the v11 hole footprint
## (x -17.97..-12.03, z -24..-18) so the sky seen from inside through the old hole is unchanged.
func build_breach() -> void:
	var snapped := BoxMesh.new()
	snapped.size = Vector3(0.18, 0.24, 5.2)
	prim(snapped, "steel", Vector3(-11.2, arch_y(-11.2) - 1.1, -20.4), Basis(Vector3.RIGHT, deg_to_rad(24.0)), false, roof_props)
	var sheet := BoxMesh.new()
	sheet.size = Vector3(1.5, 0.04, 1.9)
	# Wind-peeled sheets, hinged on the torn edges and lifted up (never below the old roof).
	var flaps := [
		[Vector3(-17.4, top_y(-17.4) + 0.55, -25.9), Vector3(-38.0, 8.0, 4.0)],
		[Vector3(-13.6, top_y(-13.6) + 0.6, -25.8), Vector3(-44.0, -12.0, -5.0)],
		[Vector3(-15.8, top_y(-15.8) + 0.55, -16.1), Vector3(40.0, 10.0, 6.0)],
		[Vector3(-11.4, top_y(-11.4) + 0.5, -16.3), Vector3(34.0, -15.0, -4.0)],
	]
	for f in flaps:
		var pos: Vector3 = f[0]
		var rot: Vector3 = f[1]
		prim(sheet, "roof", pos, Basis.from_euler(rot * PI / 180.0), false, roof_props)
	var wall_sheet := BoxMesh.new()
	wall_sheet.size = Vector3(0.04, 2.2, 1.3)
	var wall_flaps := [
		[Vector3(-19.0, 7.0, BREACH_Z0 - 0.5), Vector3(0.0, 38.0, 9.0)],
		[Vector3(-19.05, 11.5, BREACH_Z1 + 0.45), Vector3(0.0, -44.0, -6.0)],
		[Vector3(-19.5, BREACH_WALL_Y - 0.9, -20.6), Vector3(0.0, 12.0, 52.0)],
	]
	for f in wall_flaps:
		var pos: Vector3 = f[0]
		var rot: Vector3 = f[1]
		prim(wall_sheet, "clad", pos, Basis.from_euler(rot * PI / 180.0), false, roof_props)


func commit() -> void:
	var shell := ArrayMesh.new()
	var roof := ArrayMesh.new()
	for key in builders:
		var b: Builder = builders[key]
		if b.v.is_empty():
			continue
		var name_key: String = key
		var mesh := roof if name_key.ends_with("_R") else shell
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = b.v
		arrays[Mesh.ARRAY_NORMAL] = b.n
		arrays[Mesh.ARRAY_TANGENT] = b.t
		arrays[Mesh.ARRAY_TEX_UV] = b.uv
		arrays[Mesh.ARRAY_INDEX] = b.idx
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.surface_set_material(mesh.get_surface_count() - 1, mats[name_key.trim_suffix("_R")])
	var mi := MeshInstance3D.new()
	mi.name = "ExteriorShell"
	mi.mesh = shell
	add_child(mi)
	roof_mesh = MeshInstance3D.new()
	roof_mesh.name = "OutsideOnlyShell"
	roof_mesh.mesh = roof
	add_child(roof_mesh)


func build_props() -> void:
	# Comms mast with dish and beacon at the rear of the roof.
	var mast_base := Vector3(-8.0, top_y(8.0) - 0.1, -25.0)
	prim(cyl(0.16, 0.22, 9.0), "steel", mast_base + Vector3(0, 4.5, 0), Basis.IDENTITY, true, roof_props)
	var dish_basis := Basis(Vector3.RIGHT, deg_to_rad(-35.0)) * Basis(Vector3.FORWARD, deg_to_rad(20.0))
	prim(cyl(1.3, 0.25, 0.45), "paint_cream", mast_base + Vector3(0.9, 6.0, 0), dish_basis, true, roof_props)
	prim(sphere(0.28), "beacon_red", mast_base + Vector3(0, 9.2, 0), Basis.IDENTITY, false, roof_props)
	# Obstruction lights on the eave corners and the crown.
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		prim(sphere(0.2), "beacon_red", Vector3(sx * half_span, EAVE_Y + 0.55, z_front - 0.3), Basis.IDENTITY, false, roof_props)
		prim(sphere(0.2), "beacon_red", Vector3(sx * half_span, EAVE_Y + 0.55, z_rear + 0.3), Basis.IDENTITY, false, roof_props)
	prim(sphere(0.22), "beacon_red", Vector3(0, top_y(0.0) + 0.6, z_front - 0.3), Basis.IDENTITY, false, roof_props)
	prim(sphere(0.22), "beacon_red", Vector3(0, top_y(0.0) + 0.6, z_rear + 0.3), Basis.IDENTITY, false, roof_props)
	prim(sphere(0.18), "beacon_amber", Vector3(-22.35, 3.4, 15.25), Basis.IDENTITY, false, roof_props)
	prim(cyl(1.05, 1.05, 0.2, 24), "dark", Vector3(-22.3, 1.6, 15.25), Basis(Vector3.FORWARD, PI / 2.0), true, roof_props)
	# Apron edge lights.
	for k in 8:
		var z := 34.0 + 12.0 * k
		for side in 2:
			var sx := 1.0 if side == 0 else -1.0
			prim(cyl(0.08, 0.08, 0.5, 8), "steel", Vector3(sx * 21.35, 0.25, z), Basis.IDENTITY, false)
			prim(sphere(0.13), "edge_blue", Vector3(sx * 21.35, 0.58, z), Basis.IDENTITY, false)
	# Flood-light masts beside the front corners, clear of the take-off turn.
	for side in 2:
		var sx := 1.0 if side == 0 else -1.0
		var foot := Vector3(sx * 27.0, GROUND, 27.0)
		prim(cyl(0.14, 0.24, 14.2), "steel", foot + Vector3(0, 7.1, 0))
		var head := foot + Vector3(0, 14.0, 0)
		var head_basis := Basis.looking_at(Vector3(sx * 8.0, 0, 52.0) - head, Vector3.UP)
		var hb := BoxMesh.new()
		hb.size = Vector3(2.0, 0.9, 0.45)
		prim(hb, "steel", head, head_basis)
		var lens := BoxMesh.new()
		lens.size = Vector3(1.8, 0.75, 0.05)
		prim(lens, "flood", head + head_basis * Vector3(0, 0, -0.25), head_basis, false)
		if with_lights:
			spot(head + head_basis * Vector3(0, 0, -0.4), Vector3(sx * 8.0, 0, 52.0), Color(1.0, 0.86, 0.68), 5.0, 60.0, 34.0)
	if with_lights:
		for side in 2:
			var sx := 1.0 if side == 0 else -1.0
			spot(Vector3(sx * 6.5, 9.7, FRONT_Z + 0.85), Vector3(sx * 8.5, 0, 46.0), Color(1.0, 0.86, 0.68), 4.0, 40.0, 40.0)
	# Windsock downwind of the terrain's prevailing wind (35 deg).
	var pole := Vector3(-33.0, GROUND, 62.0)
	prim(cyl(0.07, 0.09, 6.6, 8), "steel", pole + Vector3(0, 3.3, 0))
	var wind := Vector3(sin(deg_to_rad(35.0)), -0.12, cos(deg_to_rad(35.0))).normalized()
	var xb := Vector3.UP.cross(wind).normalized()
	var sock_basis := Basis(xb, wind, xb.cross(wind))
	prim(cyl(0.16, 0.42, 2.6, 12), "windsock", pole + Vector3(0, 6.5, 0) + wind * 1.3, sock_basis)


func build_signage() -> void:
	text3d("07", 64, 0.078, 0.12, "paint_cream", Transform3D(Basis.IDENTITY, Vector3(0, 17.95, front_skin_z + 0.02)), roof_props)
	text3d("RED HORIZON  ·  ARES FLIGHT OPS", 32, 0.03, 0.03, "paint_cream", Transform3D(Basis.IDENTITY, Vector3(0, 11.75, FRONT_Z + 1.21)))
	text3d("07", 64, 0.055, 0.1, "paint_cream", Transform3D(Basis(Vector3.UP, PI), Vector3(0, 17.6, rear_skin_z - 0.02)), roof_props)
	text3d("RED HORIZON", 64, 0.04, 0.05, "paint_cream", Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(-skin_x - 0.04, 9.2, 3.0)), roof_props)
	flat_text("07", 0.14, "paint_cream", 16.0, true)
	flat_text("07", 0.12, "paint_white", 88.0, false)


# ---------------------------------------------------------------- nodes and materials

func text3d(txt: String, size: int, pixel: float, depth: float, key: String, xform: Transform3D, parent: Node = null) -> void:
	var tm := TextMesh.new()
	tm.text = txt
	tm.font_size = size
	tm.pixel_size = pixel
	tm.depth = depth
	tm.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tm.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	prim(tm, key, xform.origin, xform.basis, false, parent)


## Text painted on a horizontal surface, readable when flying toward the hangar (-Z).
## On the roof its vertices are dropped onto the arch so it lies on the curved sheeting.
func flat_text(txt: String, pixel: float, key: String, z_center: float, on_roof: bool) -> void:
	var tm := TextMesh.new()
	tm.text = txt
	tm.font_size = 64
	tm.pixel_size = pixel
	tm.depth = 0.02
	tm.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tm.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var arrays := tm.get_mesh_arrays()
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var norms: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var lay := Basis(Vector3.RIGHT, -PI / 2.0)
	for i in verts.size():
		var p := lay * verts[i]
		p.z += z_center
		p.y += (top_y(p.x) + 0.03) if on_roof else 0.013
		verts[i] = p
		norms[i] = lay * norms[i]
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TANGENT] = null
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	prim(mesh, key, Vector3.ZERO, Basis.IDENTITY, false, roof_props if on_roof else null)


func prim(mesh: Mesh, key: String, pos: Vector3, orient := Basis.IDENTITY, shadows := true, parent: Node = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mats[key]
	mi.transform = Transform3D(orient, pos)
	if not shadows:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	(parent if parent != null else self).add_child(mi)
	extra_nodes += 1
	return mi


func cyl(r_top: float, r_bottom: float, height: float, sides := 16) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = r_top
	c.bottom_radius = r_bottom
	c.height = height
	c.radial_segments = sides
	return c


func sphere(r: float) -> SphereMesh:
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2.0
	s.radial_segments = 12
	s.rings = 6
	return s


func spot(pos: Vector3, target: Vector3, color: Color, energy: float, reach: float, angle: float) -> void:
	var l := SpotLight3D.new()
	l.light_color = color
	l.light_energy = energy
	l.spot_range = reach
	l.spot_angle = angle
	l.shadow_enabled = false
	add_child(l)
	l.look_at_from_position(pos, target, Vector3.UP)
	lights += 1


func make_materials() -> void:
	var shader := load(METAL_SHADER) as Shader
	var grime := load(ART + "paintedmetal_albedo.png") as Texture2D
	var wall_grime := load(ART + "wallpanel_albedo.png") as Texture2D
	var concrete_tex := load(ART + "concrete_albedo.png") as Texture2D
	mats["clad"] = metal(shader, wall_grime, Color(0.63, 0.61, 0.57), 0.22, 0.85, 0.5, 0.3, 0.0)
	mats["roof"] = metal(shader, grime, Color(0.56, 0.54, 0.51), 0.32, 0.9, 0.5, 0.35, 0.35)
	mats["steel"] = std(Color(0.21, 0.215, 0.225), grime, 0.18, 0.55, 0.5)
	mats["dark"] = std(Color(0.08, 0.085, 0.09), grime, 0.2, 0.4, 0.6)
	mats["accent"] = std(Color(0.58, 0.18, 0.08), grime, 0.2, 0.15, 0.6)
	mats["concrete"] = std(Color(0.60, 0.56, 0.52), concrete_tex, 0.12, 0.0, 0.85)
	mats["apron"] = std(Color(0.52, 0.49, 0.46), concrete_tex, 0.08, 0.0, 0.9)
	mats["hazard"] = std(Color(1, 1, 1), stripes(), 1.0 / 0.9, 0.1, 0.6)
	mats["paint_cream"] = std(Color(0.86, 0.80, 0.68), grime, 0.3, 0.0, 0.7)
	mats["paint_white"] = std(Color(0.84, 0.83, 0.80), concrete_tex, 0.1, 0.0, 0.8)
	mats["paint_yellow"] = std(Color(0.86, 0.63, 0.12), concrete_tex, 0.1, 0.0, 0.75)
	mats["windsock"] = std(Color(0.9, 0.33, 0.08), grime, 1.0, 0.0, 0.8)
	mats["flood"] = glow(Color(1.0, 0.86, 0.66), 6.0)
	mats["window"] = glow(Color(0.55, 0.85, 0.95), 2.2)
	mats["beacon_red"] = glow(Color(1.0, 0.08, 0.04), 10.0)
	mats["beacon_amber"] = glow(Color(1.0, 0.55, 0.10), 6.0)
	mats["edge_blue"] = glow(Color(0.25, 0.45, 1.0), 6.0)


func metal(shader: Shader, grime: Texture2D, color: Color, pitch: float, slope: float, rough: float, metal_amount: float, roof_dust: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("base_color", color)
	m.set_shader_parameter("grime_tex", grime)
	m.set_shader_parameter("rib_pitch", pitch)
	m.set_shader_parameter("rib_slope", slope)
	m.set_shader_parameter("roughness", rough)
	m.set_shader_parameter("metallic", metal_amount)
	m.set_shader_parameter("roof_dust", roof_dust)
	return m


func std(color: Color, tex: Texture2D, tile: float, metal_amount: float, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.albedo_texture = tex
	m.uv1_scale = Vector3(tile, tile, 1.0)
	m.metallic = metal_amount
	m.roughness = rough
	return m


func glow(color: Color, energy: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(color.r * 0.3, color.g * 0.3, color.b * 0.3)
	m.emission_enabled = true
	m.emission = color
	m.emission_energy_multiplier = energy
	return m


func stripes() -> ImageTexture:
	var img := Image.create_empty(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var band := int((x + y) / 16.0) % 2
			img.set_pixel(x, y, Color(0.86, 0.66, 0.10) if band == 0 else Color(0.06, 0.06, 0.06))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)
