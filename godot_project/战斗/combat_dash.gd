class_name CombatDash
extends RefCounted
## One directional dash with a start and an end. Displacement, duration and the invulnerable
## window are separate parameters; invulnerability is tied to elapsed time only, so a dash cut
## short by a wall or the arena edge still ends its invulnerability on schedule.

var duration := 0.32
var distance := 5.5
var invuln_start := 0.03
var invuln_end := 0.26
var max_charges := 1
var recharge_time := 1.6

var charges := 1
var recharge := 0.0      ## Progress toward the next charge, only while no dash is running.
var elapsed := -1.0      ## < 0 when idle.
var direction := Vector3.ZERO
var uses := 0

func reset() -> void:
	charges = max_charges
	recharge = 0.0
	elapsed = -1.0
	direction = Vector3.ZERO
	uses = 0

func active() -> bool:
	return elapsed >= 0.0

func invulnerable() -> bool:
	return active() and elapsed >= invuln_start and elapsed < invuln_end

## Needs a direction and a charge. With no movement input nothing happens and nothing is spent.
func try_start(intent: Vector3) -> bool:
	intent.z = 0.0
	if active() or charges <= 0 or intent.length() < 0.2: return false
	charges -= 1
	elapsed = 0.0
	direction = intent.normalized()
	uses += 1
	return true

## Displacement for this step. No velocity is carried out of the dash into later movement.
func advance(dt: float) -> Vector3:
	if active():
		var from := elapsed
		elapsed = minf(elapsed + dt, duration)
		var move := direction * distance * (_profile(elapsed) - _profile(from))
		if elapsed >= duration:
			elapsed = -1.0
			recharge += maxf(0.0, dt - (duration - from))
		return move
	if charges < max_charges:
		recharge += dt
		if recharge >= recharge_time:
			charges += 1
			recharge = 0.0
	return Vector3.ZERO

## 0..1 for the recharge ring; 1 when full.
func charge_fraction() -> float:
	if charges >= max_charges: return 1.0
	return (float(charges) + recharge / recharge_time) / float(max_charges)

func _profile(t: float) -> float:
	var x := clampf(t / duration, 0.0, 1.0)
	return x - sin(TAU * x) / TAU # Smooth boost: zero extra speed at both ends, exact extra distance.
