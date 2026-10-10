class_name AresRobotArm
extends Node3D
## Reusable animation component. Geometry retains the original hangar coordinates.
signal clip_finished(clip: StringName)
signal sequence_finished
signal contact_sparks_emitted
const DEPLOY: StringName = &"Robot_Deploy_OneShot"
const WORK: StringName = &"Robot_Work_Loop"
const RETRACT: StringName = &"Robot_Retract_OneShot"
const FULL: StringName = &"Robot_Maintenance_Full_OneShot"
const CLIPS := [DEPLOY, WORK, RETRACT, FULL]
@export var enable_shortcuts := false
@export var auto_repeat := false
@export_range(0.0, 120.0) var repeat_delay := 10.0
@export var sparks_enabled := true
var repeat_remaining := 10.0
var sparks: CPUParticles3D
var spark_light: OmniLight3D
var spark_count := 0
var _flash_remaining := 0.0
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
	_build_sparks()
	_install_contact_events()
	add_to_group("robot_arm")
	reset_folded()
	if auto_repeat:
		play_full.call_deferred()

func _build_sparks() -> void:
	sparks = CPUParticles3D.new()
	sparks.name = "ContactSparks"
	sparks.emitting = false
	sparks.one_shot = true
	sparks.local_coords = false
	sparks.amount = 72
	sparks.lifetime = 0.5
	sparks.explosiveness = 1.0
	sparks.randomness = 0.35
	sparks.spread = 65.0
	sparks.initial_velocity_min = 1.2
	sparks.initial_velocity_max = 3.8
	sparks.gravity = Vector3(0, -6, 0)
	sparks.scale_amount_min = 0.5
	sparks.scale_amount_max = 1.4
	var mesh := SphereMesh.new()
	mesh.radius = 0.012
	mesh.height = 0.06
	mesh.radial_segments = 6
	mesh.rings = 3
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.vertex_color_use_as_albedo = true
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.emission_enabled = true
	material.emission = Color(1.0, 0.35, 0.025)
	material.emission_energy_multiplier = 5.0
	mesh.material = material
	sparks.mesh = mesh
	var ramp := Gradient.new()
	ramp.colors = PackedColorArray([Color(1, 0.95, 0.55, 1), Color(1, 0.35, 0.03, 1), Color(0.5, 0.06, 0.005, 0)])
	ramp.offsets = PackedFloat32Array([0, 0.3, 1])
	sparks.color_ramp = ramp
	contact_socket.add_child(sparks)
	spark_light = OmniLight3D.new()
	spark_light.name = "ContactFlash"
	spark_light.light_color = Color(1, 0.5, 0.1)
	spark_light.omni_range = 1.8
	spark_light.light_energy = 0
	contact_socket.add_child(spark_light)

func _install_contact_events() -> void:
	var animation_root := player.get_node(player.root_node)
	var target := animation_root.get_path_to(self)
	for clip in [WORK, FULL]:
		var animation := player.get_animation(clip)
		var track := animation.add_track(Animation.TYPE_METHOD)
		animation.track_set_path(track, target)
		var times := [1.0, 3.0] if clip == WORK else [5.0, 7.0]
		for time in times:
			animation.track_insert_key(track, time, {"method": &"_emit_contact_sparks", "args": []})
	player.callback_mode_method = AnimationMixer.ANIMATION_CALLBACK_MODE_METHOD_IMMEDIATE

func _emit_contact_sparks() -> void:
	if not sparks_enabled:
		return
	skeleton.force_update_all_bone_transforms()
	# World-space particles remain at the contact point as the tool moves away.
	sparks.direction = Vector3(1, 0.8, 0.5).normalized()
	sparks.restart()
	sparks.emitting = true
	_flash_remaining = 0.12
	spark_light.light_energy = 4.0
	spark_count += 1
	contact_sparks_emitted.emit()

func _process(delta: float) -> void:
	if _flash_remaining > 0:
		_flash_remaining = maxf(0, _flash_remaining - delta)
		spark_light.light_energy = 4.0 * _flash_remaining / 0.12
	if auto_repeat and not _paused and not player.is_playing():
		repeat_remaining = maxf(0, repeat_remaining - delta)
		if repeat_remaining <= 0:
			play_full()

func set_auto_repeat(enabled: bool) -> void:
	auto_repeat = enabled
	repeat_remaining = repeat_delay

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
	repeat_remaining = repeat_delay
	if sparks:
		sparks.emitting = false
		_flash_remaining = 0
		spark_light.light_energy = 0
	skeleton.reset_bone_poses()
	skeleton.force_update_all_bone_transforms()

func _on_finished(clip: StringName) -> void:
	repeat_remaining = repeat_delay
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
