class_name HangarGroundPlayer3D
extends CharacterBody3D
@export var walk_speed := 3.2
@export var sprint_speed := 5.0
@export var acceleration := 16.0
@export var gravity_strength := 20.0
@export var mouse_sensitivity := 0.002
@export var eye_height := 1.62
var input_enabled := true
var read_keyboard := true
var move_input := Vector2.ZERO
@onready var camera: Camera3D = $Head/Camera3D

func _ready() -> void:
	$Head.position.y = eye_height
	floor_max_angle = deg_to_rad(45)
	floor_snap_length = 0.3
	floor_constant_speed = true
	floor_stop_on_slope = true
	safe_margin = 0.01

func _unhandled_input(event: InputEvent) -> void:
	if input_enabled and event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotation.y -= event.relative.x * mouse_sensitivity
		$Head.rotation.x = clampf($Head.rotation.x - event.relative.y * mouse_sensitivity, -1.35, 1.35)

func _physics_process(delta: float) -> void:
	if not input_enabled:
		return
	if read_keyboard:
		move_input = Vector2.ZERO
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			move_input.x = float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A))
			move_input.y = float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W))
	var direction := global_basis * Vector3(move_input.x, 0, move_input.y).limit_length()
	var speed := sprint_speed if read_keyboard and Input.is_physical_key_pressed(KEY_SHIFT) else walk_speed
	velocity.x = move_toward(velocity.x, direction.x * speed, acceleration * delta)
	velocity.z = move_toward(velocity.z, direction.z * speed, acceleration * delta)
	if not is_on_floor(): velocity.y -= gravity_strength * delta
	elif velocity.y < 0: velocity.y = 0
	move_and_slide()

func freeze_for_boarding() -> void:
	input_enabled = false
	move_input = Vector2.ZERO
	velocity = Vector3.ZERO
	collision_layer = 0
	collision_mask = 0
	$BodyShape.set_deferred("disabled", true)
	hide()
