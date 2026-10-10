extends RefCounted
## Scripted player for validation only: flies the core toward the gap of the next wall to arrive,
## keeps the crosshair on the gunship and holds fire. It never dashes, so a win shows the basic
## pattern is solvable with ordinary movement. It is not a stand-in for human feel.

var queue := [] ## [arrival_time, gap Rect2], oldest first.
var seen_walls := 0
var time := 0.0
var released := false
var idle := false ## Idle bot: never moves (checks that no fixed spot is safe).

func input(scene: Node, dt: float) -> Dictionary:
	time += dt
	var core: Vector3 = scene.player.core_position()
	while seen_walls < scene.wall_index:
		var arrival: float = time + scene.wall_telegraph + (scene.wall_form_z - core.z) / scene.wall_speed
		queue.append([arrival, scene.pattern.gap_rect(seen_walls)])
		seen_walls += 1
	while queue.size() > 0 and queue[0][0] < time - 0.3:
		queue.pop_front()
	var move := Vector3.ZERO
	if queue.size() > 0 and not idle:
		var gap: Rect2 = queue[0][1]
		var target := gap.get_center()
		move = Vector3(clampf((target.x - core.x) / 2.0, -1.0, 1.0), clampf((target.y - core.y) / 2.0, -1.0, 1.0), 0.0)
		if move.length() > 1.0: move = move.normalized()
	var cursor: Vector2 = scene.camera.unproject_position(scene.enemy.aim_point())
	var fire := released # One released frame first: the trigger is latched at fight start.
	released = true
	return {"move": move, "fire": fire, "dash": false, "cursor": cursor}
