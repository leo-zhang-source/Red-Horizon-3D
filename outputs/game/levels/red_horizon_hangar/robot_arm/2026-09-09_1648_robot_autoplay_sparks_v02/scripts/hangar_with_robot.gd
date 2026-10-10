extends Node3D
## Wrapper keeps generated main.tscn, current lighting and player scripts intact.
var removed_static_meshes := 0
var collision_triangles := 0
var collision_build_ms := 0

func _ready() -> void:
	var scene: Node3D = $Hangar/Scene
	for node in scene.find_children("Robot_*", "MeshInstance3D", true, false):
		node.hide()
		removed_static_meshes += 1
	assert(removed_static_meshes > 0, "Static robot names changed; check hangar integration")
	# The old merged collider includes the static arm. Rebuild once from the current
	# hangar, excluding its robot, so regenerated main scenes cannot retain ghost collision.
	var started := Time.get_ticks_msec()
	var faces := PackedVector3Array()
	var collider: CollisionShape3D = $Hangar/WorldCollision/Shape
	var world_to_shape := collider.global_transform.affine_inverse()
	for node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		if str(mesh_node.name).begins_with("Robot_") or mesh_node.mesh == null:
			continue
		var bounds := mesh_node.mesh.get_aabb()
		if bounds.size.y < 0.004 and bounds.size.x * bounds.size.z > 0.05:
			continue
		var transform_to_shape := world_to_shape * mesh_node.global_transform
		var source_faces := mesh_node.mesh.get_faces()
		for point in source_faces:
			faces.append(transform_to_shape * point)
	var shape := ConcavePolygonShape3D.new()
	shape.set_faces(faces)
	collider.shape = shape
	collision_triangles = faces.size() / 3
	collision_build_ms = Time.get_ticks_msec() - started
	print("ROBOT_INTEGRATION static_hidden=%d collision_triangles=%d build_ms=%d" % [removed_static_meshes, collision_triangles, collision_build_ms])
