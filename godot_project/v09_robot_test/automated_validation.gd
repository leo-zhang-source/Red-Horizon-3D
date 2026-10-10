extends SceneTree
const CLIPS = {"Robot_Deploy_OneShot": 3.0, "Robot_Work_Loop": 4.0, "Robot_Retract_OneShot": 3.0, "Robot_Maintenance_Full_OneShot": 12.0}
var failures: Array = []
var report: Dictionary = {}

func _initialize() -> void:
	call_deferred("run_checks")

func find_type(node: Node, kind: String) -> Node:
	if node.is_class(kind):
		return node
	for child in node.get_children():
		var found := find_type(child, kind)
		if found:
			return found
	return null

func require(condition: bool, message: String) -> void:
	if not condition:
		failures.append(message)
		push_error(message)

func snapshot(sk: Skeleton3D) -> Array:
	sk.force_update_all_bone_transforms()
	var result: Array = []
	for i in range(sk.get_bone_count()):
		result.append(sk.get_bone_global_pose(i))
	return result

func compare(a: Array, b: Array) -> Dictionary:
	var distance := 0.0
	var angle := 0.0
	for i in range(a.size()):
		distance = maxf(distance, a[i].origin.distance_to(b[i].origin))
		var relative: Quaternion = a[i].basis.get_rotation_quaternion().normalized().inverse() * b[i].basis.get_rotation_quaternion().normalized()
		angle = maxf(angle, rad_to_deg(2.0 * atan2(Vector3(relative.x, relative.y, relative.z).length(), absf(relative.w))))
	return {"position_m": distance, "rotation_degrees": angle}

func check_close(result: Dictionary, label: String) -> void:
	require(result.position_m < 0.0001 and result.rotation_degrees < 0.05, label + ": " + str(result))

func run_clip(player: AnimationPlayer, name: String, seconds: float) -> void:
	player.play(name, 0.0)
	player.advance(0.0)
	for frame in range(int(round(seconds * 24))):
		player.advance(1.0 / 24.0)

func run_checks() -> void:
	var references = JSON.parse_string(FileAccess.get_file_as_string("res://v09_robot_test/blender_pose_reference.json"))
	for file in ["RobotArm_ARES_Service_v09.glb", "Red_Horizon_ARES07_Aircraft_v09.glb"]:
		var model = load("res://assets/" + file).instantiate()
		root.add_child(model)
		var player := find_type(model, "AnimationPlayer") as AnimationPlayer
		var sk := find_type(model, "Skeleton3D") as Skeleton3D
		require(player != null and sk != null, file + " missing AnimationPlayer/Skeleton3D")
		if not player or not sk:
			continue
		player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		var item := {"animations": Array(player.get_animation_list()), "bone_count": sk.get_bone_count(), "bones": [], "clips": {}}
		for i in range(sk.get_bone_count()):
			item.bones.append(sk.get_bone_name(i))
		require(sk.get_bone_count() == 32, file + " bone count")
		var socket_index := sk.find_bone("SOCKET_FX_EngineContact")
		require(socket_index >= 0, file + " socket bone")
		var attachment := BoneAttachment3D.new()
		attachment.bone_name = "SOCKET_FX_EngineContact"
		sk.add_child(attachment)
		sk.reset_bone_poses()
		var rest := snapshot(sk)
		for name in CLIPS:
			require(player.has_animation(name), file + " missing " + name)
			if not player.has_animation(name):
				continue
			var animation := player.get_animation(name)
			require(absf(animation.length - CLIPS[name]) < 0.0001, name + " duration")
			animation.loop_mode = Animation.LOOP_NONE
			var max_error := 0.0
			for f in references[name]:
				player.play(name, 0.0)
				player.seek((float(f) - 1.0) / 24.0, true)
				player.advance(0.0)
				sk.force_update_all_bone_transforms()
				for bone in references[name][f]:
					var xyz = references[name][f][bone].position
					var target := Vector3(xyz[0], xyz[2], -xyz[1])
					var actual := (sk.global_transform * sk.get_bone_global_pose(sk.find_bone(bone))).origin
					max_error = maxf(max_error, actual.distance_to(target))
			item.clips[name] = {"duration_seconds": animation.length, "tracks": animation.get_track_count(), "max_blender_position_error_m": max_error}
			require(max_error < 0.001, file + " " + name + " Blender/Godot mismatch " + str(max_error))
		run_clip(player, "Robot_Deploy_OneShot", 3.0)
		for repeat in range(3):
			run_clip(player, "Robot_Work_Loop", 4.0)
		run_clip(player, "Robot_Retract_OneShot", 3.0)
		item.sequence_reset = compare(snapshot(sk), rest)
		check_close(item.sequence_reset, file + " Deploy > Loop x3 > Retract")
		player.get_animation("Robot_Work_Loop").loop_mode = Animation.LOOP_LINEAR
		player.play("Robot_Work_Loop", 0.0)
		player.advance(0.0)
		var loop_start := snapshot(sk)
		var loops: Array = []
		for repeat in range(10):
			for frame in range(96):
				player.advance(1.0 / 24.0)
			var seam := compare(snapshot(sk), loop_start)
			loops.append(seam)
			check_close(seam, file + " loop repeat " + str(repeat + 1))
		item.ten_loop_seams = loops
		var full_runs: Array = []
		for repeat in range(3):
			run_clip(player, "Robot_Maintenance_Full_OneShot", 12.0)
			var end := compare(snapshot(sk), rest)
			full_runs.append(end)
			check_close(end, file + " full repeat " + str(repeat + 1))
		item.three_full_resets = full_runs
		player.stop()
		sk.reset_bone_poses()
		item.stop_reset = compare(snapshot(sk), rest)
		check_close(item.stop_reset, file + " Stop + Reset")
		await process_frame
		sk.force_update_all_bone_transforms()
		var expected := (sk.global_transform * sk.get_bone_global_pose(socket_index)).origin
		item.attachment_position_error_m = attachment.global_position.distance_to(expected)
		require(item.attachment_position_error_m < 0.0001, file + " BoneAttachment3D socket")
		report[file] = item
		root.remove_child(model)
		model.queue_free()
		print("GODOT_ASSET_CHECK ", file, " failures=", failures.size())
	report.status = "PASS" if failures.is_empty() else "FAIL"
	report.failures = failures
	var output := "user://robot_v09_validation.json"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--report="):
			output = arg.trim_prefix("--report=")
	var handle := FileAccess.open(output, FileAccess.WRITE)
	handle.store_string(JSON.stringify(report, "\t"))
	handle.close()
	print("GODOT_V09_VALIDATION ", report.status, " report=", output)
	quit(0 if failures.is_empty() else 1)
