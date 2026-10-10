extends SceneTree
# Confirm the glTF material features actually survived Godot's importer.
func _initialize() -> void:
	var packed: PackedScene = load("res://assets/Red_Horizon_ARES07_Godot_v10.glb")
	var root: Node = packed.instantiate()
	var seen := {}
	_walk(root, seen)
	var keys := seen.keys()
	keys.sort()
	var n_vc := 0
	var n_alb := 0
	var n_orm := 0
	var n_nrm := 0
	for k in keys:
		var m: StandardMaterial3D = seen[k]
		if m.vertex_color_use_as_albedo: n_vc += 1
		if m.albedo_texture: n_alb += 1
		if m.roughness_texture or m.metallic_texture: n_orm += 1
		if m.normal_enabled: n_nrm += 1
	print("MATCHECK total=%d vertex_color_albedo=%d albedo_tex=%d rough/metal_tex=%d normal=%d"
		% [keys.size(), n_vc, n_alb, n_orm, n_nrm])
	for k in ["Floor | stained concrete", "Paint | safety ochre metal", "Markings | aged ivory",
			  "Wall | dusty grey alloy", "Armor | oxidised oxblood", "Light | dead tube",
			  "Light | emergency cyan"]:
		if not seen.has(k):
			print("  MISSING %s" % k); continue
		var m: StandardMaterial3D = seen[k]
		print("  %-32s albedo=%s vc=%s tex=%s rough=%.2f metal=%.2f emis=%s uv1=%s" % [
			k, str(m.albedo_color).substr(0, 34), m.vertex_color_use_as_albedo,
			m.albedo_texture != null, m.roughness, m.metallic, m.emission_enabled,
			str(m.uv1_scale)])
	quit(0)

func _walk(n: Node, seen: Dictionary) -> void:
	if n is MeshInstance3D and n.mesh:
		for i in n.mesh.get_surface_count():
			var m = n.mesh.surface_get_material(i)
			if m is StandardMaterial3D:
				seen[m.resource_name] = m
	for c in n.get_children():
		_walk(c, seen)
