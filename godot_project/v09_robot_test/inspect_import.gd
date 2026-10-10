extends SceneTree
func _initialize() -> void:
	var model = load("res://assets/RobotArm_ARES_Service_v09.glb").instantiate()
	root.add_child(model)
	for node in model.find_children("*", "AnimationPlayer", true, false):
		print("ANIMATION_PLAYER_IMPORT_ID=", node.get_meta("import_id", "PATH:" + str(model.get_path_to(node))))
		for name in node.get_animation_list():
			var animation = node.get_animation(name)
			print(name, " tracks=", animation.get_track_count(), " first_track_keys=", animation.track_get_key_count(0))
	quit()
