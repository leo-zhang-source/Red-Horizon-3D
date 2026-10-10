extends SceneTree
func _initialize() -> void: call_deferred("run")
func run() -> void:
	var capture := root.get_node("ProjectErrorCapture")
	var directory := OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(directory)
	capture.json_path = directory.path_join("runtime_errors.jsonl")
	capture.md_path = directory.path_join("runtime_errors.md")
	push_error("EXPECTED_TEST_ONLY: automatic error capture smoke test")
	for i in 5: await process_frame
	capture._flush()
	var contents := FileAccess.get_file_as_string(capture.md_path)
	assert("EXPECTED_TEST_ONLY" in contents,"error was not persisted as Markdown")
	assert(FileAccess.file_exists(capture.json_path),"JSON event source missing")
	print("CAPTURE_SMOKE_PASS")
	quit()
