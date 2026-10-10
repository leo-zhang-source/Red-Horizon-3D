class_name HangarPreflight3D
extends Node3D
## Bounded preparation starts automatically after boarding; flight is a later stage.
signal preparation_finished
signal preparation_progress(time: float)
@export var duration := 6.8
@export var plug_withdrawal := 0.28
@export var unlock_angle_degrees := 35.0
@export var cable_retain_length := 0.55
@export var plug_floor_clearance := 0.16
@export var plug_mesh_floor_clearance := 0.04
@export var chock_outward_distance := 1.0
@export var parked_base_yaw_degrees := 90.0
@export var engine_emission := 1.8
@export var vibration_amplitude := 0.006
@export_range(0.3, 0.8) var arm_clearance_fraction := 0.55
var active := false
var completed := false
var elapsed := 0.0
var hub: Node3D
var robot: AresRobotArm
var aircraft: Node3D
var aircraft_start: Transform3D
var cable_source: MeshInstance3D
var cable_visual: MeshInstance3D
var cable_material: Material
var cable_points := PackedVector3Array()
var visible_points := PackedVector3Array()
var distances := PackedFloat32Array()
var cable_length := 0.0
var plug_carrier: Node3D
var plug_origin := Vector3.ZERO
var plug_bounds := PackedVector3Array()
var chocks: Array[Dictionary] = []
var engines: Array[BaseMaterial3D] = []
var service_bodies: Array[StaticBody3D] = []
var cable_shapes: Array[CollisionShape3D] = []
var arm_shapes: Array[CollisionShape3D] = []
const ARM_LINKS := [["BasePitch", "Shoulder"], ["Shoulder", "Elbow"], ["Elbow", "Wrist"], ["Wrist", "ToolRoll"]]
var robot_clip: StringName
var robot_from := 0.0
var robot_to := 0.0
var robot_initial: Array[Transform3D] = []
var robot_folded: Array[Transform3D] = []
var robot_clear: Array[Transform3D] = []
var hydraulic_pins: Dictionary = {}

func configure(scene: Node3D) -> void:
	hub = scene
	robot = hub.get_node("RobotArm")
	aircraft = hub.aircraft_root
	aircraft_start = aircraft.transform
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_process(false)
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(hub.BASE + "data/preflight_cable_v11.json"))
	for p in data.points:
		cable_points.append(Vector3(p[0], p[1], p[2]))
	distances.append(0.0)
	for i in range(1, cable_points.size()):
		cable_length += cable_points[i].distance_to(cable_points[i - 1])
		distances.append(cable_length)

func begin() -> bool:
	if active or completed: return false
	active = true
	_prepare_robot()
	_prepare_hydraulic_pins()
	_prepare_arm_collisions()
	_prepare_cable()
	_prepare_chocks()
	_prepare_engines()
	set_process(true)
	return true

func _phase(time: float, start: float, end: float) -> float:
	return smoothstep(start, end, time)

func _process(delta: float) -> void:
	if not active: return
	elapsed = minf(duration, elapsed + delta)
	_apply(elapsed)
	preparation_progress.emit(elapsed)
	if elapsed >= duration:
		finish_safely()

func _meshes(group: Node) -> Array[Node]:
	return group.find_children("*", "MeshInstance3D", true, false)

func _source_name(mesh: Node) -> String:
	return str(mesh.get_meta("extras", {}).get("source_object_name", mesh.name))

func _disable_old_body(group: Node) -> void:
	var old := group.get_node_or_null("GroundCollision") as StaticBody3D
	if old: old.collision_layer = 0

func _mesh_body(mesh: MeshInstance3D) -> void:
	var body := StaticBody3D.new()
	body.name = "MovingServiceCollision"
	body.collision_layer = 17 # World + service equipment; follows the visible mesh.
	body.collision_mask = 0
	mesh.add_child(body)
	var shape := CollisionShape3D.new()
	shape.shape = mesh.mesh.create_trimesh_shape()
	body.add_child(shape)
	service_bodies.append(body)

func _prepare_cable() -> void:
	var group := hub.get_node("Model").find_child("ChargingCable_Root", true, false)
	_disable_old_body(group)
	plug_origin = cable_points[-1]
	plug_carrier = Node3D.new()
	plug_carrier.name = "DisconnectedPlug"
	add_child(plug_carrier)
	plug_carrier.position = plug_origin
	for node in _meshes(group):
		var mesh := node as MeshInstance3D
		if _source_name(mesh) == "PowerCable_ToAircraft":
			cable_source = mesh
			cable_material = mesh.get_active_material(0)
			mesh.hide()
		else:
			mesh.reparent(plug_carrier, true)
			_mesh_body(mesh)
			for corner in 8:
				plug_bounds.append(mesh.transform * mesh.get_aabb().get_endpoint(corner))
	cable_visual = MeshInstance3D.new()
	cable_visual.name = "RetractingCable"
	add_child(cable_visual)
	var body := StaticBody3D.new()
	body.name = "RetractingCableCollision"
	body.collision_layer = 17
	body.collision_mask = 0
	add_child(body)
	service_bodies.append(body)
	for i in 48:
		var shape := CollisionShape3D.new()
		var capsule := CapsuleShape3D.new()
		capsule.radius = 0.02
		capsule.height = 0.041
		shape.shape = capsule
		body.add_child(shape)
		cable_shapes.append(shape)
	_update_cable(0)

func _sample(distance: float) -> Vector3:
	for i in range(1, distances.size()):
		if distances[i] >= distance:
			return cable_points[i - 1].lerp(cable_points[i], inverse_lerp(distances[i - 1], distances[i], distance))
	return cable_points[-1]

func _update_cable(time: float) -> void:
	var withdrawal := _phase(time, 0.6, 1.0)
	var retract := _phase(time, 1.0, 3.4)
	var remaining := lerpf(cable_length, cable_retain_length, retract)
	var tip := _sample(remaining)
	var front_influence := 1.0 - _phase(retract, 0.0, 0.2)
	tip.x -= plug_withdrawal * withdrawal * front_influence
	tip.y = maxf(tip.y, plug_floor_clearance)
	var tangent := (_sample(minf(cable_length, remaining + 0.08)) - _sample(maxf(0, remaining - 0.08))).normalized()
	var orientation := Quaternion(Vector3.RIGHT, tangent)
	plug_carrier.quaternion = Quaternion.IDENTITY.slerp(orientation, _phase(time, 1.0, 1.35)) * Quaternion(Vector3.RIGHT, deg_to_rad(unlock_angle_degrees) * _phase(time, 0.3, 0.6))
	# The tilted plug extends below its origin. Protect the whole assembly, including lock ring.
	var lowest := INF
	for corner in plug_bounds:
		lowest = minf(lowest, (plug_carrier.basis * corner).y)
	tip.y = maxf(tip.y, plug_mesh_floor_clearance - lowest)
	plug_carrier.position = tip
	# Trim from the free end along the measured v11 route; ease the last 0.6 m into the plug.
	visible_points.clear()
	for i in 97:
		var d := remaining * float(i) / 96.0
		var point := _sample(d)
		point += (tip - _sample(remaining)) * smoothstep(maxf(0, remaining - 0.6), remaining, d)
		visible_points.append(point)
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_material(cable_material)
	for i in range(visible_points.size() - 1):
		var a := visible_points[i]
		var b := visible_points[i + 1]
		var axis := (b - a).normalized()
		var u := axis.cross(Vector3.UP).normalized()
		if u.length_squared() < 0.1: u = Vector3.RIGHT
		var v := axis.cross(u).normalized()
		for j in 10:
			var n0 := u * cos(TAU * j / 10.0) + v * sin(TAU * j / 10.0)
			var n1 := u * cos(TAU * (j + 1) / 10.0) + v * sin(TAU * (j + 1) / 10.0)
			for pair in [[a, n0], [b, n0], [a, n1], [a, n1], [b, n0], [b, n1]]:
				surface.set_normal(pair[1])
				surface.add_vertex(pair[0] + pair[1] * 0.02)
	cable_visual.mesh = surface.commit()
	for i in cable_shapes.size():
		var a := visible_points[i * 2]
		var b := visible_points[i * 2 + 2]
		var shape := cable_shapes[i]
		(shape.shape as CapsuleShape3D).height = maxf(0.041, a.distance_to(b) + 0.04)
		shape.position = (a + b) * 0.5
		shape.quaternion = Quaternion(Vector3.UP, (b - a).normalized())

func _prepare_chocks() -> void:
	var group := hub.get_node("Model").find_child("WheelChocks_Root", true, false)
	_disable_old_body(group)
	for node in _meshes(group):
		var mesh := node as MeshInstance3D
		var center := mesh.global_transform * mesh.get_aabb().get_center()
		var direction := signf(center.x)
		if absf(center.x) < 0.2: direction = -1.0 if center.z > 4.3 else 1.0
		chocks.append({"mesh":mesh, "start":mesh.position, "offset":Vector3(direction * chock_outward_distance, 0, 0)})
		_mesh_body(mesh)

func _prepare_engines() -> void:
	for node in _meshes(aircraft):
		var mesh := node as MeshInstance3D
		if not _source_name(mesh).begins_with("Aircraft_ExhaustInner"): continue
		for i in mesh.mesh.get_surface_count():
			var original := mesh.get_active_material(i) as BaseMaterial3D
			if original:
				var material := original.duplicate() as BaseMaterial3D
				material.emission_enabled = true
				material.emission = Color(0.28, 0.56, 1.0)
				material.emission_energy_multiplier = 0
				mesh.set_surface_override_material(i, material)
				engines.append(material)

func _prepare_robot() -> void:
	robot.set_auto_repeat(false)
	robot.enable_shortcuts = false
	robot.sparks_enabled = false
	robot.sparks.emitting = false
	robot.spark_light.light_energy = 0
	var playing := robot.player.current_animation
	var at := robot.player.current_animation_position if not playing.is_empty() else 0.0
	for i in robot.skeleton.get_bone_count(): robot_initial.append(robot.skeleton.get_bone_pose(i))
	# Continue the actual pose through an existing baked trajectory, including hoses and hydraulics.
	robot_clip = AresRobotArm.RETRACT
	robot_from = 0.0
	robot_to = 3.0
	if playing == AresRobotArm.DEPLOY:
		robot_clip = AresRobotArm.DEPLOY; robot_from = at; robot_to = 0
	elif playing == AresRobotArm.RETRACT:
		robot_from = at
	elif playing == AresRobotArm.FULL:
		robot_clip = AresRobotArm.FULL
		if at < 4.0: robot_from = at; robot_to = 0
		elif at >= 8.0: robot_from = at; robot_to = 12
		else: robot_from = 8; robot_to = 12
	elif playing.is_empty():
		robot_from = 3.0
	robot.player.pause()
	# Cache the verified folded configuration for the final base turn.
	robot.player.play(AresRobotArm.RETRACT)
	robot.player.seek(3.0, true)
	for i in robot.skeleton.get_bone_count(): robot_folded.append(robot.skeleton.get_bone_pose(i))
	robot.player.play(robot_clip)
	robot.player.seek(lerpf(robot_from, robot_to, arm_clearance_fraction), true)
	for i in robot.skeleton.get_bone_count(): robot_clear.append(robot.skeleton.get_bone_pose(i))
	robot.player.seek(robot_from, true)
	robot.player.pause()
	for i in robot_initial.size(): robot.skeleton.set_bone_pose(i, robot_initial[i])
	robot.skeleton.force_update_all_bone_transforms()

func _prepare_arm_collisions() -> void:
	var body := StaticBody3D.new()
	body.name = "AnimatedArmCollision"
	body.collision_layer = 17
	body.collision_mask = 0
	add_child(body)
	service_bodies.append(body)
	# Base dimensions measured from the imported production arm, not from the hidden static arm.
	var base := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.9, 0.5, 2.0)
	base.shape = box
	base.position = Vector3(6.8, 0.25, -3.7)
	body.add_child(base)
	for pair in ARM_LINKS:
		var shape := CollisionShape3D.new()
		var capsule := CapsuleShape3D.new()
		capsule.radius = 0.16
		capsule.height = 0.4
		shape.shape = capsule
		body.add_child(shape)
		arm_shapes.append(shape)
	_update_arm_collisions()

func _update_arm_collisions() -> void:
	for i in arm_shapes.size():
		var a := robot.skeleton.global_transform * robot.skeleton.get_bone_global_pose(robot.skeleton.find_bone(ARM_LINKS[i][0])).origin
		var b := robot.skeleton.global_transform * robot.skeleton.get_bone_global_pose(robot.skeleton.find_bone(ARM_LINKS[i][1])).origin
		var shape := arm_shapes[i]
		(shape.shape as CapsuleShape3D).height = maxf(0.33, a.distance_to(b) + 0.32)
		shape.position = (a + b) * 0.5
		shape.quaternion = Quaternion(Vector3.UP, (b - a).normalized())

func _prepare_hydraulic_pins() -> void:
	for joint in ["Shoulder", "Elbow"]:
		var pins := []
		for side in ["Base", "Rod"]:
			var mesh := robot.find_child("EXP_Robot_" + joint + "Hydraulic_" + side + "Pin_001", true, false) as MeshInstance3D
			var arrays := mesh.mesh.surface_get_arrays(0)
			var binding: int = arrays[Mesh.ARRAY_BONES][0]
			var bone := mesh.skin.get_bind_bone(binding)
			if bone < 0: bone = robot.skeleton.find_bone(mesh.skin.get_bind_name(binding))
			pins.append({"bone":bone, "point":mesh.skin.get_bind_pose(binding) * mesh.get_aabb().get_center()})
		hydraulic_pins[joint] = pins

func _set_world_bone(name_of_bone: String, pose: Transform3D) -> void:
	var s := robot.skeleton
	var index := s.find_bone(name_of_bone)
	var parent := s.get_bone_parent(index)
	s.set_bone_pose(index, s.get_bone_global_pose(parent).affine_inverse() * pose)

func _update_support_bones() -> void:
	var s := robot.skeleton
	var joints := ["BasePitch", "Shoulder", "Elbow", "Wrist"]
	# Re-evaluate the production rig's Bezier hose frames, instead of retiming baked support tracks separately.
	for i in 3:
		var pa := s.get_bone_global_pose(s.find_bone(joints[i]))
		var pb := s.get_bone_global_pose(s.find_bone(joints[i + 1]))
		var a := pa * Vector3(0, 0.28, 0)
		var b := pb * Vector3(0, 0.28, 0)
		var out := pa.basis.y
		var bow := 0.40 + 0.04 * (1.0 - pa.basis.z.dot(pb.basis.z))
		var c1 := a + (b - a) / 3.0 + out * bow + pa.basis.z * 0.06
		var c2 := b - (b - a) / 3.0 + out * bow + pb.basis.z * 0.06
		for k in 6:
			var t := float(k) / 5.0
			var u := 1.0 - t
			var point := u*u*u*a + 3*u*u*t*c1 + 3*u*t*t*c2 + t*t*t*b
			var y := (3*u*u*(c1-a) + 6*u*t*(c2-c1) + 3*t*t*(b-c2)).normalized()
			var x := y.cross(out).normalized()
			_set_world_bone("HOSE_%d_%d" % [i, k], Transform3D(Basis(x, y, x.cross(y).normalized()), point))
	for joint in hydraulic_pins:
		var pins: Array = hydraulic_pins[joint]
		var pa := s.get_bone_global_pose(pins[0].bone)
		var a: Vector3 = pa * pins[0].point
		var b: Vector3 = s.get_bone_global_pose(pins[1].bone) * pins[1].point
		for part in ["Barrel", "Rod"]:
			var z := (b - a).normalized() if part == "Barrel" else (a - b).normalized()
			var x := pa.basis.y.cross(z).normalized()
			_set_world_bone("HYD_" + joint + "_" + part, Transform3D(Basis(x, z.cross(x).normalized(), z), a if part == "Barrel" else b))
	s.force_update_all_bone_transforms()

func _update_robot(time: float) -> void:
	if time < 1.0: return
	if time < 1.65:
		# Withdraw the tool along the production trajectory before folding at the wrist.
		# Starting from the captured live pose avoids a snap when boarding during work.
		var progress := _phase(time, 1.0, 1.65)
		robot.player.seek(lerpf(robot_from, robot_to, arm_clearance_fraction * progress), true)
		for i in robot_initial.size():
			robot.skeleton.set_bone_pose(i, robot_initial[i].interpolate_with(robot.skeleton.get_bone_pose(i), _phase(time, 1.0, 1.18)))
	elif time < 3.8:
		for i in robot_clear.size(): robot.skeleton.set_bone_pose(i, robot_clear[i])
		var timing := {"Wrist":Vector2(1.65, 2.25), "Elbow":Vector2(1.95, 2.8), "Shoulder":Vector2(2.35, 3.25), "BasePitch":Vector2(2.8, 3.8), "BaseYaw":Vector2(1.65, 2.1), "ToolRoll":Vector2(1.65, 2.1), "Jaw_L":Vector2(1.65, 2.1), "Jaw_R":Vector2(1.65, 2.1)}
		for bone_name in timing:
			var index := robot.skeleton.find_bone(bone_name)
			var span: Vector2 = timing[bone_name]
			robot.skeleton.set_bone_pose(index, robot_clear[index].interpolate_with(robot_folded[index], _phase(time, span.x, span.y)))
		robot.skeleton.force_update_all_bone_transforms()
		_update_support_bones()
	else:
		var turn := Basis(Vector3(0, 0, 1), deg_to_rad(parked_base_yaw_degrees) * _phase(time, 3.8, 4.5))
		var pivot := robot_folded[1].origin
		for i in robot_folded.size():
			var pose := robot_folded[i]
			if i != 0 and robot.skeleton.get_bone_parent(i) == 0:
				pose.origin = pivot + turn * (pose.origin - pivot)
				pose.basis = turn * pose.basis
			robot.skeleton.set_bone_pose(i, pose)
	robot.skeleton.force_update_all_bone_transforms()

func _apply(time: float) -> void:
	_update_cable(time)
	_update_robot(time)
	_update_arm_collisions()
	for item in chocks:
		item.mesh.position = item.start + item.offset * _phase(time, 1.5, 3.0)
	var power := _phase(time, 3.5, 5.5)
	for material in engines: material.emission_energy_multiplier = engine_emission * power
	aircraft.transform = aircraft_start
	aircraft.position.y += vibration_amplitude * absf(sin(time * 47.0)) * power * (1.0 - _phase(time, 5.5, 6.4))

func finish_safely() -> void:
	if not active: return
	_apply(duration)
	preparation_progress.emit(duration)
	aircraft.transform = aircraft_start
	elapsed = duration
	active = false
	completed = true
	set_process(false)
	preparation_finished.emit()
