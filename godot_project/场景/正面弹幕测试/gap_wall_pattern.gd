class_name GapWallPattern
extends RefCounted
## The one enemy pattern for stage 6: a slow wall of rounds covering every reachable core position
## except one gap. Hex spacing keeps the largest hole between neighbours (spacing / sqrt(3)) below
## round radius + core radius, so the gap is the only way through without dashing. The first
## walls use a fixed teaching gap; later walls cycle through a fixed list (reproducible, no RNG).

var region := Rect2() ## Reachable core positions in world (x, y).
var margin := 2.2 ## Wall extends past the region so the arena edge is never a safe spot.
var spacing := 2.2
var round_radius := 0.8
var core_radius := 0.55
var gap_size := Vector2(5.0, 4.0) ## Rectangle in which the core centre is safe.
var teaching_walls := 2
## Normalised (0..1) gap centres inside the region; world +X is screen-left.
var gap_sequence: Array[Vector2] = [
	Vector2(0.5, 0.5), Vector2(0.15, 0.75), Vector2(0.85, 0.7), Vector2(0.3, 0.2),
	Vector2(0.7, 0.85), Vector2(0.5, 0.25), Vector2(0.2, 0.45), Vector2(0.8, 0.4)]

func max_hole_radius() -> float:
	return spacing / sqrt(3.0)

func clearance() -> float:
	return round_radius + core_radius

func gap_center(wall_index: int) -> Vector2:
	var u := gap_sequence[0]
	if wall_index >= teaching_walls and gap_sequence.size() > 1:
		u = gap_sequence[1 + (wall_index - teaching_walls) % (gap_sequence.size() - 1)]
	var half := gap_size * 0.5
	var c := region.position + u * region.size
	return Vector2(
		clampf(c.x, region.position.x + half.x, region.end.x - half.x),
		clampf(c.y, region.position.y + half.y, region.end.y - half.y))

func gap_rect(wall_index: int) -> Rect2:
	return Rect2(gap_center(wall_index) - gap_size * 0.5, gap_size)

## Round positions (x, y) for one wall.
func build(wall_index: int) -> PackedVector2Array:
	var out := PackedVector2Array()
	var area := region.grow(margin)
	var gap := gap_rect(wall_index)
	var row_step := spacing * sqrt(3.0) * 0.5
	var row := 0
	var y := area.position.y
	while y <= area.end.y + 0.001:
		var x := area.position.x + (spacing * 0.5 if row % 2 == 1 else 0.0)
		while x <= area.end.x + 0.001:
			var p := Vector2(x, y)
			if distance_to_rect(p, gap) >= clearance() + 0.05: out.append(p)
			x += spacing
		y += row_step
		row += 1
	return out

static func distance_to_rect(p: Vector2, rect: Rect2) -> float:
	var nearest := p.clamp(rect.position, rect.end)
	return p.distance_to(nearest)

## Straight-line time for the core to reach the gap with normalised input and per-axis speeds.
## Adds `start_delay` for acceleration and reaction. Detours around blockers are not included.
static func travel_time(from: Vector2, gap: Rect2, speeds: Vector2, start_delay: float) -> float:
	var nearest := from.clamp(gap.position, gap.end)
	var d := nearest - from
	return Vector2(d.x / speeds.x, d.y / speeds.y).length() + (start_delay if d.length() > 0.001 else 0.0)
