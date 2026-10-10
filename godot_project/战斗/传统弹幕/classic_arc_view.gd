extends "res://战斗/传统弹幕/classic_legacy_view.gd"
## Fixed metric world. Legacy pixels are an authoring plane, never screen coordinates.
## Camera motion cannot change the world position or size of an enemy/hit region.
const UNITS := 50.0
var bridge
var landscape: Node3D

func resize_camera() -> void:
	viewport_size = Vector2(3840,2160)
	if is_instance_valid(bridge) and is_instance_valid(bridge.player): bridge.chase.snap()

func pixel_world(pixel: Vector2, height := 3.8) -> Vector3:
	return Vector3((viewport_size.x * 0.5 - pixel.x) / UNITS, 21.0 + height - 3.8, 70.0 + (550.0 - pixel.y) / UNITS)

func world_pixel(point: Vector3) -> Vector2:
	return Vector2(viewport_size.x * 0.5 - point.x * UNITS, 550.0 + (70.0-point.z)*UNITS)

func _sync_background(_game: Node2D) -> void:
	if landscape != null: return
	for child in get_children():
		if child is MeshInstance3D and child.position.y < 0: child.visible = false
	for mark in ground_marks: mark.visible = false
	landscape = Node3D.new()
	landscape.name = "RedDesertAirspace"
	add_child(landscape)
	box(landscape, Vector3(0,-5,70), Vector3(1600,4,1600), Color("442b30"))
	# Static mesas at three distances reveal camera parallax; none intrudes into the combat arc.
	for i in range(38):
		var angle := float(i) * 2.399963
		var radius := 200.0 + float(i % 3) * 140.0
		var height := 18.0 + fmod(float(i)*17.3, 66.0)
		var node := MeshInstance3D.new()
		var rock := CylinderMesh.new()
		rock.top_radius = 9 + i % 13
		rock.bottom_radius = rock.top_radius * 2.0
		rock.height = height
		rock.radial_segments = 6 + i % 3
		node.mesh = rock
		node.material_override = material(Color("72484a") if i%2 else Color("59404b"))
		node.position = Vector3(cos(angle)*radius, height*0.5-4.0, 70+sin(angle)*radius)
		node.rotation.y = angle
		landscape.add_child(node)
	for child in get_children():
		if child is WorldEnvironment:
			child.environment.background_color = Color("a6736b")
			child.environment.fog_enabled = true
			child.environment.fog_light_color = Color("b78072")
			child.environment.fog_density = 0.0018
			child.environment.ambient_light_color = Color("d6c0b5")

func _beam(_index: int, _origin: Vector2, _end: Vector2, _width: float, _active: bool) -> void:
	pass # The spatial bridge supplies both the real beam and its identical hit segment.

func show_beam(index: int, a: Vector3, b: Vector3, radius: float, active: bool) -> void:
	if index >= beam_nodes.size(): beam_nodes.append(box(self, Vector3.ZERO, Vector3.ONE, Color.WHITE, true))
	var node := beam_nodes[index]
	var axis := (b-a).normalized()
	var right := axis.cross(Vector3.UP).normalized()
	if right.length_squared() < 0.01: right = Vector3.RIGHT
	node.transform = Transform3D(Basis(right*radius*2.0, right.cross(axis)*radius*2.0, axis*a.distance_to(b)), (a+b)*0.5)
	node.visible = true
	node.material_override = material(Color("ff536f") if active else Color("ffc179"), true)
