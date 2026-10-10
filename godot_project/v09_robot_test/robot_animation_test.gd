extends Node3D

const CLIPS = ["Robot_Deploy_OneShot", "Robot_Work_Loop", "Robot_Retract_OneShot", "Robot_Maintenance_Full_OneShot"]
var player: AnimationPlayer
var skeleton: Skeleton3D
var status_label: Label
var generation := 0

func find_type(node: Node, kind: String) -> Node:
	if node.is_class(kind):
		return node
	for child in node.get_children():
		var found := find_type(child, kind)
		if found:
			return found
	return null

func _ready() -> void:
	var model = load("res://assets/Red_Horizon_ARES07_Aircraft_v09.glb").instantiate()
	add_child(model)
	# Inspection lighting belongs to this isolated test scene.
	for imported_light in model.find_children("*", "Light3D", true, false):
		imported_light.visible = false
	player = find_type(model, "AnimationPlayer") as AnimationPlayer
	skeleton = find_type(model, "Skeleton3D") as Skeleton3D
	assert(player and skeleton)
	for clip in CLIPS:
		assert(player.has_animation(clip))
	player.get_animation(CLIPS[1]).loop_mode = Animation.LOOP_LINEAR
	var socket := BoneAttachment3D.new()
	socket.name = "EngineContactAttachment"
	socket.bone_name = "SOCKET_FX_EngineContact"
	skeleton.add_child(socket)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.075, 0.085, 0.105)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.7, 0.76, 0.86)
	env.environment.ambient_light_energy = 0.55
	add_child(env)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-48, -35, 0)
	light.light_energy = 0.7
	light.shadow_enabled = false
	add_child(light)
	var task_light := OmniLight3D.new()
	task_light.position = Vector3(8, 5, 1)
	task_light.omni_range = 14.0
	task_light.light_energy = 3.5
	task_light.light_color = Color(1.0, 0.89, 0.72)
	add_child(task_light)
	var fill_light := OmniLight3D.new()
	fill_light.position = Vector3(4, 3.5, -1)
	fill_light.omni_range = 10.0
	fill_light.light_energy = 1.1
	fill_light.light_color = Color(0.7, 0.8, 1.0)
	add_child(fill_light)
	var camera := Camera3D.new()
	camera.name = "TestCamera"
	add_child(camera)
	camera.position = Vector3(11, 5.7, 5)
	camera.look_at(Vector3(5.05, 2.0, -3.5))
	camera.fov = 38
	camera.make_current()
	build_controls()
	reset_folded()
	if "--record-demo" in OS.get_cmdline_user_args():
		play_clip(CLIPS[3])

func build_controls() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.position = Vector2(18, 18)
	layer.add_child(panel)
	var margin := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 12)
	panel.add_child(margin)
	var box := VBoxContainer.new()
	margin.add_child(box)
	var title := Label.new()
	title.text = "ARES-07  |  ROBOT ARM v09"
	box.add_child(title)
	var row := HBoxContainer.new()
	box.add_child(row)
	var labels = ["1 Deploy", "2 Work loop", "3 Retract", "4 Full demo"]
	for i in range(4):
		var button := Button.new()
		button.text = labels[i]
		button.pressed.connect(play_clip.bind(CLIPS[i]))
		row.add_child(button)
	var controls := HBoxContainer.new()
	box.add_child(controls)
	var sequence := Button.new()
	sequence.text = "Deploy > Work x3 > Retract"
	sequence.pressed.connect(play_sequence)
	controls.add_child(sequence)
	var pause := Button.new()
	pause.text = "Pause / Resume [Space]"
	pause.pressed.connect(toggle_pause)
	controls.add_child(pause)
	var reset := Button.new()
	reset.text = "Stop + Fold [R]"
	reset.pressed.connect(reset_folded)
	controls.add_child(reset)
	status_label = Label.new()
	box.add_child(status_label)

func play_clip(clip: String) -> void:
	generation += 1
	player.get_animation(CLIPS[1]).loop_mode = Animation.LOOP_LINEAR
	player.play(clip, 0.0)
	player.advance(0.0)

func reset_folded() -> void:
	generation += 1
	player.stop()
	skeleton.reset_bone_poses()
	skeleton.force_update_all_bone_transforms()

func toggle_pause() -> void:
	if player.is_playing():
		player.pause()
	elif player.assigned_animation.is_empty():
		play_clip(CLIPS[3])
	else:
		player.play()

func play_sequence() -> void:
	generation += 1
	var token := generation
	player.get_animation(CLIPS[1]).loop_mode = Animation.LOOP_NONE
	for clip in [CLIPS[0], CLIPS[1], CLIPS[1], CLIPS[1], CLIPS[2]]:
		if token != generation:
			return
		player.play(clip, 0.0)
		await player.animation_finished
	if token == generation:
		player.get_animation(CLIPS[1]).loop_mode = Animation.LOOP_LINEAR
		reset_folded()

func _process(_delta: float) -> void:
	if status_label and player:
		var active: bool = not player.current_animation.is_empty()
		var seconds: float = player.current_animation_position if active else 0.0
		var label: String = str(player.current_animation) if active else "Folded"
		if active and not player.is_playing():
			label = "Paused: " + label
		status_label.text = "%s   %.2f s   |   32 bones / 24 fps" % [label, seconds]

func _unhandled_key_input(event: InputEvent) -> void:
	if not event.is_pressed() or event.is_echo():
		return
	if event is InputEventKey:
		if event.keycode == KEY_R:
			reset_folded()
		elif event.keycode == KEY_SPACE:
			toggle_pause()
		elif event.keycode >= KEY_1 and event.keycode <= KEY_4:
			play_clip(CLIPS[event.keycode - KEY_1])
