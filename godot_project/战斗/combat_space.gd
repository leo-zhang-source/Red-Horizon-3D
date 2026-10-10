class_name CombatSpace3D
extends RefCounted
## Analytic combat volume: arena box, ground plane and static box blockers.
## Movement, enemy rounds, player rounds and muzzle occlusion all query these same shapes,
## so anything that stops one also stops the others.

var arena := AABB()                ## The whole aircraft hull must stay inside this box.
var ground_y := 0.0
var blockers: Array[AABB] = []

func _init(arena_box: AABB = AABB(), ground: float = 0.0) -> void:
	arena = arena_box
	ground_y = ground

## Legal aircraft origins so that origin + hull stays inside the arena (outline, not centre point).
func origin_limits(hull: AABB) -> AABB:
	var low := arena.position - hull.position
	var high := arena.end - hull.end
	return AABB(low, high - low)

func clamp_origin(origin: Vector3, hull: AABB) -> Vector3:
	var box := origin_limits(hull)
	return origin.clamp(box.position, box.end)

## Gap between the hull and each arena face: [-x, +x, -y, +y, -z, +z] in metres.
func edge_margins(origin: Vector3, hull: AABB) -> PackedFloat32Array:
	var low := origin + hull.position
	var high := origin + hull.end
	return PackedFloat32Array([
		low.x - arena.position.x, arena.end.x - high.x,
		low.y - arena.position.y, arena.end.y - high.y,
		low.z - arena.position.z, arena.end.z - high.z])

## True when the hull at this origin overlaps any blocker.
func hull_overlaps(origin: Vector3, hull: AABB) -> bool:
	var box := AABB(origin + hull.position, hull.size)
	for blocker in blockers:
		if box.intersects(blocker): return true
	return false

## Fraction of `motion` the hull can travel before touching a blocker (1.0 = free).
## Uses the Minkowski-expanded blocker, so the swept test is exact for this axis-aligned hull.
func sweep_hull(origin: Vector3, motion: Vector3, hull: AABB) -> float:
	var best := 1.0
	for blocker in blockers:
		var expanded := AABB(blocker.position - hull.end, blocker.size + hull.size)
		var t := segment_box_entry(origin, origin + motion, expanded)
		if t >= 0.0 and t < best: best = t
	return best

## First contact parameter t in [0, 1] for a sphere of `radius` moving a -> b against
## the ground and blockers, or -1 when the path is clear.
func segment_blocked(a: Vector3, b: Vector3, radius: float) -> float:
	var best := -1.0
	var low := ground_y + radius
	if b.y < low:
		best = 0.0 if a.y <= low else (a.y - low) / (a.y - b.y)
	for blocker in blockers:
		var t := segment_box_entry(a, b, blocker.grow(radius))
		if t >= 0.0 and (best < 0.0 or t < best): best = t
	return best

## Slab test: entry parameter of segment a -> b into box (0 when a starts inside), -1 on miss.
static func segment_box_entry(a: Vector3, b: Vector3, box: AABB) -> float:
	var t0 := 0.0
	var t1 := 1.0
	var d := b - a
	var low := box.position
	var high := box.end
	for i in 3:
		if absf(d[i]) < 1e-9:
			if a[i] < low[i] or a[i] > high[i]: return -1.0
		else:
			var near := (low[i] - a[i]) / d[i]
			var far := (high[i] - a[i]) / d[i]
			if near > far:
				var swap := near
				near = far
				far = swap
			t0 = maxf(t0, near)
			t1 = minf(t1, far)
			if t0 > t1: return -1.0
	return t0

## Continuous sphere-vs-sphere contact over one step: a round moving p0 -> p1 against a core
## moving c0 -> c1. Solved in relative motion, so a dash or a fast round cannot tunnel through.
## Returns the first contact t in [0, 1], or -1 when they never come within `radius`.
static func swept_contact(p0: Vector3, p1: Vector3, c0: Vector3, c1: Vector3, radius: float) -> float:
	var r := p0 - c0
	var d := (p1 - c1) - r
	var c := r.dot(r) - radius * radius
	if c <= 0.0: return 0.0
	var a := d.dot(d)
	if a < 1e-12: return -1.0 # Relative motion ~0 and not already touching.
	var b := r.dot(d)
	if b >= 0.0: return -1.0 # Separating.
	var disc := b * b - a * c
	if disc < 0.0: return -1.0
	var t := (-b - sqrt(disc)) / a
	return t if t <= 1.0 else -1.0
