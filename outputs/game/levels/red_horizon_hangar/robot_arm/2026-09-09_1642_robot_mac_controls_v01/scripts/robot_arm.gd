class_name AresRobotArm
extends Node3D
## Reusable animation component. Geometry retains the original hangar coordinates.
signal clip_finished(clip: StringName)
signal sequence_finished
const DEPLOY: StringName = &"Robot_Deploy_OneShot"
const WORK: StringName = &"Robot_Work_Loop"
const RETRACT: StringName = &"Robot_Retract_OneShot"
const FULL: StringName = &"Robot_Maintenance_Full_OneShot"
const CLIPS := [DEPLOY, WORK, RETRACT, FULL]
@export var enable_shortcuts := false
var player: AnimationPlayer
var skeleton: Skeleton3D
var contact_socket: BoneAttachment3D
var _queue: Array[StringName] = []
var _sequence := false
var _paused := false
var _generation := 0

func _ready() -> void:
	player = $Model.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	skeleton = $Model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	# Imported resources are shared by instances. Own the libraries before changing loop modes.
	for library_name in player.get_animation_library_list():
		var library := player.get_animation_library(library_name).duplicate(true) as AnimationLibrary
		player.remove_animation_library(library_name)
		player.add_animation_library(library_name, library)
	for clip in CLIPS:
		assert(player.has_animation(clip), "Missing robot animation: " + str(clip))
	player.animation_finished.connect(_on_finished)
	contact_socket = BoneAttachment3D.new()
	contact_socket.name = "EngineContactSocket"
	contact_socket.bone_name = "SOCKET_FX_EngineContact"
	skeleton.add_child(contact_socket)
	add_to_group("robot_arm")
	reset_folded()

func play_clip(clip: StringName) -> bool:
	if clip not in CLIPS:
		return false
	_generation += 1
	_queue.clear()
	_sequence = false
	_start(clip, clip == WORK)
	return true

func _start(clip: StringName, loop: bool = false) -> void:
	_paused = false
	player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR if loop else Animation.LOOP_NONE
	player.play(clip, 0.0)
	player.advance(0.0)

func deploy() -> void:
	play_clip(DEPLOY)

func work_loop() -> void:
	play_clip(WORK)

func retract() -> void:
	play_clip(RETRACT)

func play_full() -> void:
	play_clip(FULL)

func play_sequence(work_cycles: int = 3) -> void:
	_generation += 1
	_queue.clear()
	for i in range(clampi(work_cycles, 0, 100)):
		_queue.append(WORK)
	_queue.append(RETRACT)
	_sequence = true
	_start(DEPLOY)

func pause() -> void:
	if player.is_playing():
		player.pause()
		_paused = true

func resume() -> void:
	if _paused:
		player.play()
		_paused = false

func toggle_pause() -> void:
	if _paused:
		resume()
	elif player.is_playing():
		pause()
	else:
		play_full()

func reset_folded() -> void:
	_generation += 1
	_queue.clear()
	_sequence = false
	_paused = false
	player.stop()
	skeleton.reset_bone_poses()
	skeleton.force_update_all_bone_transforms()

func _on_finished(clip: StringName) -> void:
	var token := _generation
	clip_finished.emit(clip)
	if token != _generation or not _sequence:
		return
	if not _queue.is_empty():
		_start(_queue.pop_front())
	else:
		reset_folded()
		sequence_finished.emit()

func _unhandled_key_input(event: InputEvent) -> void:
	if not enable_shortcuts or not event is InputEventKey or not event.pressed or event.echo:
		return
	match event.physical_keycode:
		KEY_1, KEY_F5: deploy()
		KEY_2, KEY_F6: work_loop()
		KEY_3, KEY_F7: retract()
		KEY_4, KEY_F8: play_full()
		KEY_5, KEY_F9: toggle_pause()
		KEY_6, KEY_F10: reset_folded()
		KEY_7, KEY_F11: play_sequence()
		_: return
	get_viewport().set_input_as_handled()
