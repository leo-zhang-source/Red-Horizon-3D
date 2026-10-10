class_name HangarGroundPlayer3D
extends "res://player/player.gd"
## Reuse the established walker, including jump, acceleration and step climbing.
var input_enabled := true
@onready var camera: Camera3D = $CamPivot/Camera3D

func _unhandled_input(event: InputEvent) -> void:
	if input_enabled and event is InputEventMouseMotion:
		super._unhandled_input(event)

func _physics_process(delta: float) -> void:
	if input_enabled:
		super._physics_process(delta)

func freeze_for_boarding() -> void:
	input_enabled = false
	velocity = Vector3.ZERO
	collision_layer = 0
	collision_mask = 0
	$BodyShape.set_deferred("disabled", true)
	hide()
