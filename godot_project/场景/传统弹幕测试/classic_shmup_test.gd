extends Node3D
## Legacy waves/health/audio run locally; the spatial adapter owns 3D movement and hits.
signal encounter_started(context: Dictionary)
signal encounter_finished(result: Dictionary)
signal return_requested(result: Dictionary)
const Session = preload("res://战斗/传统弹幕/classic_legacy_session.gd")
const View = preload("res://战斗/传统弹幕/classic_arc_view.gd")
const Spatial = preload("res://战斗/传统弹幕/classic_arc_bridge.gd")
const Legacy = preload("res://战斗/传统弹幕/legacy/main.tscn")
@export var config: Resource = preload("res://战斗/传统弹幕/classic_config.tres")
@export var production_aircraft := true
@export var embedded := false
@export var sound_enabled := true
@export var save_records := true
@export var test_invincible := true
@export_range(12.0, 80.0) var camera_distance := 26.0
var spatial
var session
var view
var game: Node2D
var legacy_viewport: SubViewport
var overlay: CanvasLayer
var pending_context: Dictionary = {}
var pending_start := false
var started := false
var last_result: Dictionary = {}
var frame_ms: Array[float] = []
var last_frame_usec := 0
var was_fighting := false
var session_id := ""
var perf_flush_left := 5.0
var peak_bullets := 0
var return_emitted := false
var node_queue: Array[Node] = []

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 110000
	view = View.new()
	add_child(view)
	view.configure(config, production_aircraft)
	view.camera_distance = camera_distance
	view.resize_camera()
	get_viewport().size_changed.connect(_resize)
	restart_encounter()

func begin_encounter(options: Dictionary = {}) -> void:
	pending_context = options.duplicate(true)
	pending_start = true
	if is_node_ready(): restart_encounter()

func restart_encounter() -> void:
	if is_instance_valid(session) and started and last_result.is_empty(): finish_legacy("aborted", {})
	if is_instance_valid(session):
		remove_child(session)
		session.queue_free()
	if is_instance_valid(overlay):
		remove_child(overlay)
		overlay.queue_free()
	node_queue.clear()
	if is_instance_valid(spatial):
		remove_child(spatial)
		spatial.queue_free()
	view.reset_visuals()
	last_result.clear()
	frame_ms.clear()
	last_frame_usec = 0
	was_fighting = false
	started = false
	return_emitted = false
	peak_bullets = 0
	perf_flush_left = 5.0
	session_id = "%d_%d" % [int(Time.get_unix_time_from_system()*1000), Time.get_ticks_usec()]
	session = Session.new()
	session.host = self
	session.practice_invincible = bool(pending_context.get("test_invincible", test_invincible and not embedded))
	session.diagnostic = session.practice_invincible or bool(pending_context.get("diagnostic", false))
	session.save_records = save_records
	session.sound_enabled = sound_enabled
	add_child(session)
	overlay = CanvasLayer.new()
	add_child(overlay)
	var container := SubViewportContainer.new()
	container.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	container.stretch = true
	overlay.add_child(container)
	legacy_viewport = SubViewport.new()
	# Keep the authored 4K encounter plane stable while the visible UI scales with its container.
	legacy_viewport.size_2d_override = Vector2i(3840,2160)
	legacy_viewport.size_2d_override_stretch = true
	legacy_viewport.transparent_bg = true
	legacy_viewport.disable_3d = true
	legacy_viewport.canvas_cull_mask = 1
	legacy_viewport.handle_input_locally = true
	legacy_viewport.world_2d = World2D.new()
	legacy_viewport.size = Vector2i(get_viewport().get_visible_rect().size)
	container.add_child(legacy_viewport)
	game = Legacy.instantiate()
	game.set_meta("classic_session", session)
	game.tree_exiting.connect(session.shutdown)
	session.game = game
	# Capture additions before ready so authored sounds already use local buses when they play.
	game.child_entered_tree.connect(_observe_node)
	_observe_node(game)
	spatial = Spatial.new()
	spatial.host = self
	add_child(spatial)
	session.spatial = spatial
	legacy_viewport.add_child(game)
	spatial.configure(game, session, view)
	_stamp_branding()
	_resize()
	if pending_start: _start()

func _observe_node(node: Node) -> void:
	if not node.child_entered_tree.is_connected(_observe_node): node.child_entered_tree.connect(_observe_node)
	if node is CollisionObject2D:
		node.collision_layer = 0
		node.collision_mask = 0
	if node is CanvasItem:
		var in_ui := false
		var ancestor := node.get_parent()
		while ancestor != null and ancestor != game:
			if ancestor is CanvasLayer: in_ui = true
			ancestor = ancestor.get_parent()
		node.visibility_layer = 1 if in_ui or node == game or node.name == &"Player" else 2
	if node is AudioStreamPlayer:
		var kind: String = session.authored_bus(node)
		node.bus = session.audio_bus(kind)
	if node is AnimatedSprite2D: node.speed_scale = session.time_scale
	for child in node.get_children(): _observe_node(child)

func _stamp_branding() -> void:
	var title: TextureRect = game.get_node("StartScreen/Center/VBox/Title")
	title.visible = false
	var label := Label.new()
	label.text = "RED HORIZON 3D"
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", 76)
	title.get_parent().add_child(label)
	title.get_parent().move_child(label, 0)
	if session.practice_invincible:
		game.get_node("StartScreen/Center/VBox/Subtitle").text = "击毁 MANTIS-LUX 母舰 · 测试无敌"
		game.get_node("HUD").set_infinite_hearts(true)
	game.get_node("StartScreen/Center/VBox/Subtitle").text += "\nA/D 沿弧线横移 · W/S 升降 · 鼠标瞄准 · 左键主副炮 · 空格冲刺"
	for item in game.get_node("StartScreen").find_children("*", "Label", true, false):
		if "移动 WASD" in item.text: item.text = "WASD / 方向键 移动 · 鼠标瞄准 · 左键射击 · 空格冲刺 · R 重开 · ESC 暂停"
	var exit_button := Button.new()
	exit_button.text = "返回" if embedded else "返回开始画面"
	exit_button.pressed.connect(request_return)
	game.get_node("PauseMenu/Center/VBox").add_child(exit_button)

func _resize() -> void:
		if is_instance_valid(view): view.resize_camera()

func _start() -> void:
	game.get_node("StartScreen")._start_game()
	if not started:
		started = true
		encounter_started.emit(pending_context.duplicate(true))

func set_encounter_paused(value: bool) -> void:
	if not started or not last_result.is_empty(): return
	session.paused = value
	game.get_node("PauseMenu").visible = value
	was_fighting = false
	last_frame_usec = 0

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and is_node_ready(): set_encounter_paused(true)

func _process(delta: float) -> void:
	if not is_instance_valid(game): return
	if not started and not game.get_node("StartScreen").visible:
		started = true
		encounter_started.emit(pending_context.duplicate(true))
	view.sync_legacy(game, session, delta)
	spatial.present(delta)
	var active: bool = started and not session.paused and last_result.is_empty()
	var now := Time.get_ticks_usec()
	if active and was_fighting and last_frame_usec > 0: frame_ms.append(float(now-last_frame_usec)/1000.0)
	was_fighting = active
	last_frame_usec = now
	peak_bullets = maxi(peak_bullets, session.get_nodes_in_group("bullet").size() + session.get_nodes_in_group("enemy_bullet").size())
	if active:
		perf_flush_left -= delta
		if perf_flush_left <= 0:
			_save_perf(false)
			perf_flush_left = 5.0

func finish_legacy(outcome: String, details: Dictionary) -> void:
	if not last_result.is_empty(): return
	last_result = details.duplicate(true)
	last_result.merge({"outcome": outcome, "combat_form": "frontal_arc", "diagnostic": session.diagnostic, "test_invincible": session.practice_invincible, "session_id": session_id, "context": pending_context.duplicate(true)}, true)
	_save_perf(true)
	encounter_finished.emit(get_encounter_result())

func get_encounter_result() -> Dictionary:
	return last_result.duplicate(true)

func request_return() -> void:
	if return_emitted: return
	if started and last_result.is_empty(): finish_legacy("aborted", {})
	return_emitted = true
	session.paused = true
	return_requested.emit(get_encounter_result())
	if not embedded:
		pending_start = false
		call_deferred("restart_encounter")

func performance_summary(final: bool) -> Dictionary:
	var sorted_frames := frame_ms.duplicate()
	sorted_frames.sort()
	var average := 0.0
	for value in sorted_frames: average += value
	if not sorted_frames.is_empty(): average /= sorted_frames.size()
	var data := {"schema_version": 2, "mode": "classic_shmup", "version": "v06", "combat_form": "frontal_arc", "session_id": session_id, "final": final, "diagnostic": session.diagnostic, "test_invincible": session.practice_invincible, "viewport": str(legacy_viewport.size), "display_driver": DisplayServer.get_name(), "real_time_graphics": DisplayServer.get_name() != "headless", "frame_count": sorted_frames.size(), "mean_ms": average, "peak_bullets": peak_bullets, "result": get_encounter_result()}
	for percentile in [95, 99]: data["p%d_ms" % percentile] = 0.0 if sorted_frames.is_empty() else sorted_frames[mini(sorted_frames.size()-1, int(ceil(sorted_frames.size()*percentile/100.0))-1)]
	return data

func _save_perf(final: bool) -> void:
	if not save_records: return
	var file := FileAccess.open("user://classic_shmup/perf_" + session_id + ".json", FileAccess.WRITE)
	if file != null: file.store_string(JSON.stringify(performance_summary(final), "\t"))
	else: push_warning("Classic performance log cannot be written")

func _exit_tree() -> void:
	if started and last_result.is_empty() and is_instance_valid(session):
		last_result = {"outcome": "aborted", "diagnostic": session.diagnostic, "session_id": session_id}
		_save_perf(true)

func _input(event: InputEvent) -> void:
	if not is_instance_valid(game): return
	var start_click: bool = event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed
	var start_key: bool = event is InputEventKey and event.pressed and not event.echo and event.keycode in [KEY_ENTER, KEY_KP_ENTER]
	if game.get_node("StartScreen").visible and (start_click or start_key):
		get_viewport().set_input_as_handled()
		_start()
	elif started and event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_R:
		get_viewport().set_input_as_handled()
		restart_encounter()
