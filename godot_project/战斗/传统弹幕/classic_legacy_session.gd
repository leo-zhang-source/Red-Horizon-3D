extends Node
## Scoped services for the faithfully copied 2D rules. No global pause/time/audio changes.
class LocalTimer:
	extends Node
	signal timeout
	var time_left: float
	var process_always: bool
	var born: int

var game: Node2D
var spatial: Node3D
var host: Node
var practice_invincible := false
var diagnostic := false
var save_records := true
var sound_enabled := true
var time_scale := 1.0
var bus_names: Dictionary = {}
var authored_routes: Dictionary = {}
var timers: Array = []
var tweens: Array[Tween] = []
var finished := false
var paused := false:
	set(value):
		paused = value
		if is_instance_valid(game):
			game.process_mode = Node.PROCESS_MODE_DISABLED if value else Node.PROCESS_MODE_INHERIT

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 100000
	for kind in ["Master", "Music", "SFX"]:
		var bus_name := "Classic_%d_%s" % [get_instance_id(), kind]
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, bus_name)
		bus_names[kind] = bus_name
		if kind != "Master": AudioServer.set_bus_send(AudioServer.bus_count - 1, bus_names["Master"])
	if save_records: DirAccess.make_dir_recursive_absolute("user://classic_shmup")

func authored_bus(player: AudioStreamPlayer) -> String:
	# Reading AudioStreamPlayer.bus before that bus exists returns Master. Read the packed scene instead.
	var ancestor: Node = player
	var names: Array[String] = []
	while ancestor != null and ancestor.scene_file_path.is_empty():
		names.push_front(str(ancestor.name))
		ancestor = ancestor.get_parent()
	if ancestor == null: return "Master"
	var path := ancestor.scene_file_path
	if not authored_routes.has(path):
		var routes := {}
		var packed := load(path) as PackedScene
		var state := packed.get_state()
		for i in range(state.get_node_count()):
			if state.get_node_type(i) != &"AudioStreamPlayer": continue
			var bus := "Master"
			for j in range(state.get_node_property_count(i)):
				if state.get_node_property_name(i,j) == &"bus": bus = str(state.get_node_property_value(i,j))
			routes[str(state.get_node_path(i)).trim_prefix("./")] = bus
		authored_routes[path] = routes
	return authored_routes[path].get("/".join(names), "Master")

func audio_bus(kind: String) -> String:
	return bus_names.get(kind, bus_names.get("SFX", "Master"))

func get_nodes_in_group(group: StringName) -> Array[Node]:
	var found: Array[Node] = []
	for node in get_tree().get_nodes_in_group(group):
		if is_instance_valid(game) and game.is_ancestor_of(node): found.append(node)
	return found

func get_first_node_in_group(group: StringName) -> Node:
	var nodes := get_nodes_in_group(group)
	return nodes[0] if not nodes.is_empty() else null

func create_timer(seconds: float, process_always := true) -> LocalTimer:
	var timer := LocalTimer.new()
	timer.time_left = seconds
	timer.process_always = process_always
	timer.born = Engine.get_process_frames()
	add_child(timer)
	timers.append(timer)
	return timer

func scoped_tween(node: Node) -> Tween:
	var tween := node.create_tween()
	tweens.append(tween)
	return tween

func wait_tween(tween: Tween) -> LocalTimer:
	# A node-owned signal cancels coroutine waits on teardown, avoiding a Tween/reference cycle.
	var relay := LocalTimer.new()
	add_child(relay)
	tween.finished.connect(func():
		if is_instance_valid(relay):
			relay.timeout.emit()
			relay.queue_free()
	, CONNECT_ONE_SHOT)
	return relay

func _process(delta: float) -> void:
	for tween in tweens.duplicate():
		if not tween.is_valid(): tweens.erase(tween)
		else: tween.set_speed_scale(time_scale)
	for timer in timers.duplicate():
		if paused and not timer.process_always: continue
		timer.time_left -= delta * time_scale
		if timer.time_left < 0.0:
			timers.erase(timer)
			timer.timeout.emit()
			timer.queue_free()
	if not sound_enabled:
		for bus_name in bus_names.values(): AudioServer.set_bus_mute(AudioServer.get_bus_index(bus_name), true)

func reload_current_scene() -> void:
	if is_instance_valid(host): host.restart_encounter()

func complete(outcome: String, details: Dictionary) -> void:
	if finished: return
	finished = true
	host.finish_legacy(outcome, details)

func shutdown() -> void:
	if is_instance_valid(game):
		for player in game.find_children("*", "AudioStreamPlayer", true, false):
			player.stop()
			player.stream = null
	for tween in tweens:
		for connection in tween.get_signal_connection_list("finished"):
			tween.disconnect("finished", connection.callable)
		tween.kill()
	tweens.clear()

func _exit_tree() -> void:
	shutdown()
	timers.clear()
	for bus_name in bus_names.values():
		var index := AudioServer.get_bus_index(bus_name)
		if index >= 0: AudioServer.remove_bus(index)
