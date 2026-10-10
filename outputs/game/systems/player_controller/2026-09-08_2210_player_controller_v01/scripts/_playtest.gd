extends Node

## Automated acceptance for the player controller. Drives real input actions through
## the real physics step, so it exercises the same code path a person would.

const RESULTS := "res://playtest_results.json"
var _out: Dictionary = {"tests": []}


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	await get_tree().physics_frame
	var player: CharacterBody3D = get_node("Main/Player")

	await _test_no_fall_through(player)
	await _test_stairs(player)
	await _test_wall(player)
	await _test_stairs_down(player)
	await _test_aircraft_solid(player)

	var f := FileAccess.open(RESULTS, FileAccess.WRITE)
	f.store_string(JSON.stringify(_out, "  "))
	f.close()
	for t in _out.tests:
		print("TEST %-22s %s  %s" % [t.name, "PASS" if t.pass else "FAIL", t.detail])
	get_tree().quit(0 if _out.tests.all(func(t): return t.pass) else 1)


func _settle(p: CharacterBody3D, frames: int) -> void:
	for i in frames:
		await get_tree().physics_frame


func _hold(action: String, frames: int) -> void:
	Input.action_press(action)
	for i in frames:
		await get_tree().physics_frame
	Input.action_release(action)


# 1. The capsule must rest on the hangar floor, not sink through the trimesh.
func _test_no_fall_through(p: CharacterBody3D) -> void:
	p.global_position = Vector3(-5, 0.5, 17)
	p.velocity = Vector3.ZERO
	await _settle(p, 120)
	var y := p.global_position.y
	var ok := y > -0.05 and y < 0.35 and p.is_on_floor()
	_out.tests.append({"name": "落地不穿地板", "pass": ok,
		"detail": "y=%.3f on_floor=%s" % [y, p.is_on_floor()],
		"final_y": y, "on_floor": p.is_on_floor()})


# 2. Walk at the maintenance stair from several headings; the correct one must gain
#    real height. 10 treads x 0.165 m = 1.65 m to the platform.
func _test_stairs(p: CharacterBody3D) -> void:
	var start := Vector3(-6.8, 0.4, 8.6)
	var best := {"gain": -99.0, "heading": 0}
	var per_heading: Array = []
	for deg in [0, 45, 90, 135, 180, 225, 270, 315]:
		p.global_position = start
		p.rotation = Vector3(0, deg_to_rad(deg), 0)
		p.velocity = Vector3.ZERO
		await _settle(p, 40)
		var y0 := p.global_position.y
		await _hold("move_forward", 260)
		await _settle(p, 20)
		var gain := p.global_position.y - y0
		per_heading.append({"heading_deg": deg, "gain_m": snappedf(gain, 0.001),
			"end": [snappedf(p.global_position.x, 0.01), snappedf(p.global_position.y, 0.01),
					snappedf(p.global_position.z, 0.01)]})
		if gain > best.gain:
			best = {"gain": gain, "heading": deg}
	var ok: bool = best.gain >= 1.30
	_out.tests.append({"name": "能走上楼梯", "pass": ok,
		"detail": "最佳朝向 %d° 上升 %.2f m (需 >= 1.30)" % [best.heading, best.gain],
		"best_heading": best.heading, "best_gain_m": best.gain, "per_heading": per_heading})


# 3. Walking into the rear wall must stop the player outside it, not inside.
func _test_wall(p: CharacterBody3D) -> void:
	p.global_position = Vector3(0, 0.4, -25.0)
	# rotation.y = 0 already faces -Z; PI would face +Z, away from the wall.
	p.rotation = Vector3.ZERO
	p.velocity = Vector3.ZERO
	await _settle(p, 40)
	await _hold("move_forward", 240)
	await _settle(p, 20)
	var z := p.global_position.z
	# Must be stopped short of the wall, but must actually have reached it.
	var ok := z > -30.44 and z < -28.0
	_out.tests.append({"name": "撞墙不穿模", "pass": ok,
		"detail": "停在 z=%.3f (后墙 z=-30.44，需停在 -30.44..-28.0)" % z, "final_z": z})


# 4. Walking back down the stair must not drop or jitter the player off the treads.
func _test_stairs_down(p: CharacterBody3D) -> void:
	p.global_position = Vector3(-6.8, 1.80, -2.0)
	p.rotation = Vector3(0, 0, 0)
	p.velocity = Vector3.ZERO
	await _settle(p, 40)
	var y0 := p.global_position.y
	p.rotation = Vector3(0, PI, 0)                     # turn round, walk back down
	var min_y := 99.0
	var airborne := 0
	Input.action_press("move_forward")
	for i in 260:
		await get_tree().physics_frame
		min_y = minf(min_y, p.global_position.y)
		if not p.is_on_floor():
			airborne += 1
	Input.action_release("move_forward")
	await _settle(p, 20)
	var y1 := p.global_position.y
	var ok := y1 < y0 - 1.0 and min_y > -0.05 and airborne < 60
	_out.tests.append({"name": "能走下楼梯", "pass": ok,
		"detail": "%.2f m -> %.2f m, 最低 y=%.2f, 离地帧 %d/260" % [y0, y1, min_y, airborne],
		"start_y": y0, "end_y": y1, "min_y": min_y, "airborne_frames": airborne})


# 5. The parked aircraft must be solid, not walk-through.
func _test_aircraft_solid(p: CharacterBody3D) -> void:
	p.global_position = Vector3(0.0, 0.4, 9.5)
	p.rotation = Vector3.ZERO
	p.velocity = Vector3.ZERO
	await _settle(p, 40)
	var z0 := p.global_position.z
	await _hold("move_forward", 200)
	await _settle(p, 20)
	var travelled := z0 - p.global_position.z
	# Unobstructed it would cover ~11 m in 200 frames; the fuselage must stop it early.
	var ok := travelled > 0.8 and travelled < 8.0
	_out.tests.append({"name": "飞机是实体", "pass": ok,
		"detail": "向机身走了 %.2f m 被挡住 (无阻挡约 11 m，需 0.8..8.0)" % travelled,
		"travelled_m": travelled})
