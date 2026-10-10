class_name CombatInput
extends RefCounted
## combat_* actions exist only while a combat scene is alive (register on enter, unregister on exit).
## Cruise/hangar actions in project.godot are never touched. Keyboard + mouse only; no gamepad claim yet.

const KEYS := {
	"combat_left": [KEY_A],
	"combat_right": [KEY_D],
	"combat_up": [KEY_W],
	"combat_down": [KEY_S],
	"combat_dash": [KEY_SPACE],
	"combat_restart": [KEY_R],
	"combat_pause": [KEY_ESCAPE],
	"combat_start": [KEY_ENTER, KEY_KP_ENTER],
}
const MOUSE := {"combat_fire": MOUSE_BUTTON_LEFT}

static func register() -> void:
	unregister()
	for action in KEYS:
		InputMap.add_action(action, 0.2)
		for key in KEYS[action]:
			var event := InputEventKey.new()
			event.physical_keycode = key
			InputMap.action_add_event(action, event)
	for action in MOUSE:
		InputMap.add_action(action, 0.2)
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE[action]
		InputMap.action_add_event(action, click)

static func unregister() -> void:
	for action in KEYS.keys() + MOUSE.keys() + ["combat_back", "combat_forward"]:
		if InputMap.has_action(action): InputMap.erase_action(action)

## Movement intent in the aircraft tangent frame: positive X goes screen-left along the arc.
## Diagonals are normalised: pressing two keys never moves faster than one.
static func move_intent() -> Vector3:
	var v := Vector3(
		Input.get_action_strength("combat_left") - Input.get_action_strength("combat_right"),
		Input.get_action_strength("combat_up") - Input.get_action_strength("combat_down"),
		0.0)
	return v.normalized() if v.length() > 1.0 else v
