extends SceneTree

# Hand-writing Object(InputEventKey, ...) into project.godot is easy to get wrong;
# let the engine serialise it.
func _initialize() -> void:
	var actions := {
		"move_forward": [KEY_W, KEY_UP],
		"move_back": [KEY_S, KEY_DOWN],
		"move_left": [KEY_A, KEY_LEFT],
		"move_right": [KEY_D, KEY_RIGHT],
		"jump": [KEY_SPACE],
		"sprint": [KEY_SHIFT],
	}
	for name: String in actions:
		var path: String = "input/" + name
		var events: Array = []
		for kc: int in actions[name]:
			var ev := InputEventKey.new()
			ev.physical_keycode = kc
			events.append(ev)
		ProjectSettings.set_setting(path, {"deadzone": 0.2, "events": events})
	var err := ProjectSettings.save()
	print("INPUT_MAP_SAVED err=", err, " actions=", actions.size())
	quit(0)
