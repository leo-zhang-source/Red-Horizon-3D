extends RefCounted
const KEYS := {
	"classic_left": [KEY_A, KEY_LEFT], "classic_right": [KEY_D, KEY_RIGHT],
	"classic_up": [KEY_W, KEY_UP], "classic_down": [KEY_S, KEY_DOWN],
	"classic_accept": [KEY_SPACE], "classic_pause": [KEY_ESCAPE], "classic_restart": [KEY_R]
}
var owned: Array[String] = []
func register() -> void:
	for action in KEYS:
		if InputMap.has_action(action): continue
		InputMap.add_action(action)
		owned.append(action)
		for key in KEYS[action]:
			var event := InputEventKey.new()
			event.physical_keycode = key
			InputMap.action_add_event(action, event)
func release() -> void:
	for action in owned:
		Input.action_release(action)
		InputMap.erase_action(action)
	owned.clear()
func movement() -> Vector2:
	return Vector2(Input.get_action_strength("classic_right") - Input.get_action_strength("classic_left"), Input.get_action_strength("classic_up") - Input.get_action_strength("classic_down")).limit_length()
