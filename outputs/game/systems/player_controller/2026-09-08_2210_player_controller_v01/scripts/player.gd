extends CharacterBody3D

## First-person walker for the ARES-07 hangar.
##
## Movement is WASD relative to where the camera looks, with mouse look on the body
## (yaw) and the camera pivot (pitch). The hangar collision is one big trimesh, so
## the capsule cannot climb anything on its own -- _try_step_up() does the stair work.

@export var walk_speed := 3.4
@export var sprint_speed := 6.2
@export var jump_velocity := 4.0
@export var mouse_sensitivity := 0.0022
@export var ground_accel := 14.0
@export var air_accel := 2.5
## Tallest ledge the player can walk up. Hangar stairs rise 0.165 m per tread and the
## east stair is a little taller; 0.4 clears both without letting the player mount crates.
@export var max_step_height := 0.40
@export var eye_height := 1.62

@onready var _pivot: Node3D = $CamPivot
@onready var _camera: Camera3D = $CamPivot/Camera3D

var _pitch := 0.0
var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity", 9.8)


func _ready() -> void:
	floor_max_angle = deg_to_rad(50.0)
	floor_snap_length = 0.5        # keeps the capsule glued to treads when walking down
	floor_stop_on_slope = true
	safe_margin = 0.002
	_pivot.position.y = eye_height
	_capture_mouse(true)


func _capture_mouse(on: bool) -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if on else Input.MOUSE_MODE_VISIBLE


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotate_y(-event.relative.x * mouse_sensitivity)
		_pitch = clampf(_pitch - event.relative.y * mouse_sensitivity, -1.45, 1.45)
		_pivot.rotation.x = _pitch
	elif event.is_action_pressed("ui_cancel"):
		_capture_mouse(Input.mouse_mode != Input.MOUSE_MODE_CAPTURED)
	elif event is InputEventMouseButton and event.pressed \
			and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		_capture_mouse(true)


func _physics_process(delta: float) -> void:
	var on_floor := is_on_floor()
	if not on_floor:
		velocity.y -= _gravity * delta
	elif Input.is_action_just_pressed("jump"):
		velocity.y = jump_velocity

	var iv := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var wish := (transform.basis * Vector3(iv.x, 0.0, iv.y))
	wish.y = 0.0
	if wish.length() > 1.0:
		wish = wish.normalized()
	var speed: float = sprint_speed if Input.is_action_pressed("sprint") else walk_speed
	var target := wish * speed
	var accel: float = ground_accel if on_floor else air_accel
	velocity.x = move_toward(velocity.x, target.x, accel * delta)
	velocity.z = move_toward(velocity.z, target.z, accel * delta)

	var before := global_position
	var intended := Vector3(velocity.x, 0.0, velocity.z) * delta
	move_and_slide()

	# move_and_slide() stops dead against a stair riser. If we were grounded and barely
	# moved despite wanting to, try lifting over the ledge instead.
	if on_floor and intended.length() > 0.0005:
		var actual := global_position - before
		actual.y = 0.0
		if actual.length() < intended.length() * 0.75:
			_try_step_up(intended)


func _try_step_up(intended: Vector3) -> bool:
	var dir := Vector3(intended.x, 0.0, intended.z)
	if dir.length() < 0.0001:
		return false
	# Probe slightly further than this frame's motion so we clear the tread nose even
	# at low speed; otherwise slow walking never makes it onto a step.
	var probe := dir.normalized() * maxf(dir.length(), 0.12)

	var xf := global_transform
	if test_move(xf, Vector3.UP * max_step_height):
		return false                                    # ceiling too low to rise
	var up := xf.translated(Vector3.UP * max_step_height)
	if test_move(up, probe):
		return false                                    # a real wall, not a step
	var ahead := up.translated(probe)

	var drop := Vector3.DOWN * (max_step_height + 0.05)
	var hit := KinematicCollision3D.new()
	if not test_move(ahead, drop, hit):
		return false                                    # nothing to land on: a gap
	if hit.get_normal().angle_to(Vector3.UP) > floor_max_angle:
		return false                                    # landing face is too steep
	global_position = ahead.origin + hit.get_travel()
	velocity.y = 0.0
	return true
