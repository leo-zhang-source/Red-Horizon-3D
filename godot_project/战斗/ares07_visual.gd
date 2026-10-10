class_name Ares07Visual
extends RefCounted
## Combat look for ARES-07: only the Aircraft_Root_Gameplay subtree of the production v11
## gameplay GLB. The GLB, its import settings and the hangar nodes are left untouched; no hangar
## controller, robot arm or ground-interaction script is brought along.

const GLB := "res://场景/机库开场3D/art/Red_Horizon_ARES07_v11_gameplay.glb"
const ROOT_NAME := "Aircraft_Root_Gameplay"
const GEAR := ["CTRL_Aircraft_Nose_GearHinge", "CTRL_Aircraft_Port_GearHinge", "CTRL_Aircraft_Starboard_GearHinge"]
## Measured from the v11 GLB (frontal_combat v01 probe r2); aircraft-local, +Z forward, origin at the wheels.
const HULL := AABB(Vector3(-5.3903, 0.0, -5.3), Vector3(10.7806, 4.6454, 11.5))
const MUZZLES: Array[Vector3] = [Vector3(-1.43, 1.62, 4.05), Vector3(1.43, 1.62, 4.05)]
const CENTER := Vector3(0.0, 2.32, 0.45)
## Exhaust throat centres (ThroatLiner bounds, probe r2), slightly inside the nozzle exit.
const NOZZLES: Array[Vector3] = [Vector3(-2.15, 2.03, -4.85), Vector3(2.15, 2.03, -4.85)]

## Returns the detached aircraft subtree (caller owns it), or null if the GLB layout changed.
static func build(retract_gear := true) -> Node3D:
	var scene := (load(GLB) as PackedScene).instantiate() as Node3D
	var aircraft := scene.find_child(ROOT_NAME, true, false) as Node3D
	if aircraft == null:
		push_error("ARES-07 subtree %s not found in %s" % [ROOT_NAME, GLB])
		scene.free()
		return null
	for node in aircraft.find_children("*", "", true, false):
		node.owner = null
	aircraft.get_parent().remove_child(aircraft)
	aircraft.owner = null
	scene.free()
	aircraft.transform = Transform3D.IDENTITY
	if retract_gear:
		# No retract animation exists for v11; the gear is hidden rather than left hanging in combat.
		for hinge_name in GEAR:
			var hinge := aircraft.find_child(hinge_name, true, false) as Node3D
			if hinge != null: hinge.visible = false
	return aircraft
