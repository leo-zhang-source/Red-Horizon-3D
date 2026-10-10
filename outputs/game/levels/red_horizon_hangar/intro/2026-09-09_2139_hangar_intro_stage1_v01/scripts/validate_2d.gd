extends SceneTree
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var main: Node = load("res://main.tscn").instantiate()
	root.add_child(main)
	current_scene = main
	for i in range(20): await process_frame
	print("ORIGINAL_2D_RUNTIME_READY=", is_instance_valid(main))
	current_scene = null
	main.queue_free()
	for i in range(5): await process_frame
	quit()
