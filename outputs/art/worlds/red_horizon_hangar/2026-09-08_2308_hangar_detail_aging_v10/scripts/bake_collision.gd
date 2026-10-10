extends SceneTree

# The glTF importer creates no collision, so the hangar is walk-through. Merge every
# imported surface into one ConcavePolygonShape3D saved as a resource, instead of
# calling create_trimesh_collision() on 2000+ nodes at every startup.
#
# Transforms are accumulated by hand down the hierarchy: global_transform only works
# for nodes inside the scene tree, and this runs before there is one.
func _initialize() -> void:
	var src := "res://assets/Red_Horizon_ARES07_Godot_v10.glb"
	var packed: PackedScene = load(src)
	if packed == null:
		push_error("cannot load " + src); quit(1); return
	var root: Node = packed.instantiate()
	var t0 := Time.get_ticks_msec()
	var faces := PackedVector3Array()
	var stats := {"meshes": 0, "skipped_thin": 0, "examples": []}
	_collect(root, Transform3D.IDENTITY, faces, stats)

	var shape := ConcavePolygonShape3D.new()
	shape.set_faces(faces)
	shape.backface_collision = false
	DirAccess.make_dir_recursive_absolute("res://collision")
	var err := ResourceSaver.save(shape, "res://collision/hangar_collision.res",
		ResourceSaver.FLAG_COMPRESS)

	# Sanity: the hangar spans roughly x -130..130, y -1..15, z -31..175. A bake with
	# broken transforms collapses onto the origin, which this catches.
	var lo := Vector3(1e9, 1e9, 1e9)
	var hi := -lo
	for i in faces.size():
		lo = lo.min(faces[i]); hi = hi.max(faces[i])
	print("BAKE meshes=%d triangles=%d skipped_thin=%d ms=%d save_err=%d"
		% [stats.meshes, faces.size() / 3, stats.skipped_thin, Time.get_ticks_msec() - t0, err])
	print("BOUNDS min=%s max=%s" % [lo, hi])
	var f := FileAccess.open("res://collision/bake_report.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"meshes": stats.meshes, "triangles": faces.size() / 3,
		"skipped_thin": stats.skipped_thin, "skipped_examples": stats.examples,
		"bounds_min": [lo.x, lo.y, lo.z], "bounds_max": [hi.x, hi.y, hi.z]}, "  "))
	f.close()
	quit(0)

func _collect(n: Node, parent_xf: Transform3D, faces: PackedVector3Array, stats: Dictionary) -> void:
	var xf := parent_xf
	if n is Node3D:
		xf = parent_xf * (n as Node3D).transform
	if n is MeshInstance3D and (n as MeshInstance3D).mesh != null:
		var mi: MeshInstance3D = n
		var aabb := mi.mesh.get_aabb()
		# Painted markings and decals are paper-thin and coplanar with the floor;
		# colliding with them only risks the capsule catching on nothing.
		if aabb.size.y < 0.004 and aabb.size.x * aabb.size.z > 0.05:
			stats.skipped_thin += 1
			if stats.examples.size() < 12:
				stats.examples.append(mi.name)
		else:
			var f := mi.mesh.get_faces()
			for i in f.size():
				faces.append(xf * f[i])
			stats.meshes += 1
	for c in n.get_children():
		_collect(c, xf, faces, stats)
