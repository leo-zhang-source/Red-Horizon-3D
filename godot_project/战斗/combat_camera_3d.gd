class_name CombatCamera3D
extends Camera3D
## Chase camera aligned with the front arc. Fixed FOV, world-up horizon and no dash kick.
## Fast position follow leaves a small movement cue without losing the enemy at arc endpoints.

@export var back_distance := 26.0
@export var height := 10.0
@export var look_ahead := 40.0
@export var look_height := 1.0
@export var follow_fraction := Vector3(0.35, 0.5, 0.85) ## Lateral, vertical, depth.
@export var follow_response := 12.0
@export var combat_fov := 65.0

var player: CombatPlayer3D
var anchor := Vector3.ZERO ## Arena reference point the partial follow is measured from.
var focus := Vector3.ZERO

func configure(combat_player: CombatPlayer3D, arena_anchor: Vector3) -> void:
	player = combat_player
	anchor = arena_anchor
	near = 0.2
	far = 1200.0
	snap()

func _target() -> Vector3:
	return player.core_position()

func snap() -> void:
	focus = _target()
	_apply()

func step(dt: float) -> void:
	focus = focus.lerp(_target(), 1.0 - exp(-follow_response * dt))
	_apply()

func _apply() -> void:
	fov = combat_fov
	var forward := player.forward_direction()
	var eye := focus - forward * back_distance + Vector3.UP * height
	transform = Transform3D(Basis.IDENTITY, eye).looking_at(focus + forward * look_ahead + Vector3.UP * look_height, Vector3.UP)
