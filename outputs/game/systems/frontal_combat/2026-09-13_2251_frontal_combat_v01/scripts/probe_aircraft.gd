extends SceneTree
## M0 probe: locate the ARES-07 subtree inside the v11 gameplay GLB and measure it in root-local space.
const GLB := "res://场景/机库开场3D/art/Red_Horizon_ARES07_v11_gameplay.glb"
var out := {}

func _walk(node: Node, depth: int, lines: Array) -> void:
	if depth > 3: return
	var extra := ""
	if node is MeshInstance3D: extra = " [mesh surfaces=%d]" % node.mesh.get_surface_count()
	lines.append("  ".repeat(depth) + node.name + " <" + node.get_class() + ">" + extra)
	for child in node.get_children(): _walk(child, depth + 1, lines)

func _initialize() -> void:
	var t0 := Time.get_ticks_usec()
	var packed := load(GLB) as PackedScene
	var t1 := Time.get_ticks_usec()
	var scene := packed.instantiate() as Node3D
	var t2 := Time.get_ticks_usec()
	root.add_child(scene)
	# r1: measured inside _initialize, before the root enters the tree -> identity transforms.
	await process_frame
	var aircraft := scene.find_child("Aircraft_Root_Gameplay", true, false) as Node3D
	out.load_ms = (t1 - t0) / 1000.0
	out.instantiate_ms = (t2 - t1) / 1000.0
	out.top_children = scene.get_children().map(func(n): return str(n.name))
	out.aircraft_found = aircraft != null
	if aircraft:
		out.aircraft_global = str(aircraft.global_transform)
		out.aircraft_parent = str(aircraft.get_parent().name)
		var inv := aircraft.global_transform.affine_inverse()
		var box := AABB()
		var first := true
		var meshes := 0
		var surfaces := 0
		var names := []
		var parts := {}
		for node in aircraft.find_children("*", "", true, false):
			if node is MeshInstance3D:
				meshes += 1
				surfaces += node.mesh.get_surface_count()
				var local: AABB = (inv * node.global_transform) * node.get_aabb()
				box = local if first else box.merge(local)
				first = false
				# Mesh origins are all baked at the root, so report each part by its own bounds.
				var lname := str(node.name).to_lower()
				for key in ["gun", "barrel", "muzzle", "gear","strut", "wheel", "tire", "landing", "nozzle", "exhaust", "canopy", "wingtip", "nose", "tail", "rail"]:
					if key in lname:
						var c := local.get_center()
						parts[str(node.name)] = {"center": [snappedf(c.x, 0.001), snappedf(c.y, 0.001), snappedf(c.z, 0.001)], "size": [snappedf(local.size.x, 0.001), snappedf(local.size.y, 0.001), snappedf(local.size.z, 0.001)]}
						break
		out.key_parts = parts
		var controls := {}
		for node in aircraft.find_children("CTRL_*", "Node3D", true, false):
			controls[str(node.name)] = {"local": str(inv * node.global_transform), "children": node.get_child_count()}
		out.controls = controls
		out.mesh_count = meshes
		out.surface_count = surfaces
		out.local_aabb = {"position": [box.position.x, box.position.y, box.position.z], "size": [box.size.x, box.size.y, box.size.z]}
		out.named_parts = names
		var lines := []
		_walk(aircraft, 0, lines)
		out.tree_depth3 = lines
	var path := OS.get_cmdline_user_args()[0]
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(out, " "))
	file.close()
	print("PROBE_RESULT found=%s meshes=%s load_ms=%.0f" % [out.aircraft_found, out.get("mesh_count", 0), out.load_ms])
	quit(0)
