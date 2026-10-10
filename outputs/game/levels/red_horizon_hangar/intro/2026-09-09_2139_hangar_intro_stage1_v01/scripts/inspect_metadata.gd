extends SceneTree
func _initialize() -> void:
	var model: Node = load("res://场景/机库开场3D/art/Red_Horizon_ARES07_v06_gameplay.glb").instantiate()
	for node in model.find_children("Aircraft_Canted*", "Node3D", true, false):
		print(node.name, " METADATA ", node.get_meta_list())
		for key in node.get_meta_list(): print(key, " = ", node.get_meta(key))
	model.free()
	quit()
