class_name CombatArenaDressing
extends Node3D
## Test-range look: own light and environment (no hangar, no infinite terrain), a gridded ground
## for depth, the arena footprint, boundary faces that fade in only when the hull comes close,
## blocker meshes that exactly match the analytic collision boxes, and a few distant landmarks.

const GROUND_SHADER := """
shader_type spatial;
uniform vec3 base_color : source_color = vec3(0.40, 0.23, 0.15);
uniform vec3 line_color : source_color = vec3(0.66, 0.44, 0.30);
varying vec3 world_pos;
void vertex() { world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float grid(vec2 p, float cell, float width) {
	vec2 g = abs(fract(p / cell - 0.5) - 0.5) * cell;
	vec2 fw = fwidth(p);
	vec2 l = 1.0 - smoothstep(vec2(width) - fw, vec2(width) + fw, g);
	return max(l.x, l.y);
}
void fragment() {
	float fade = exp(-length(world_pos.xz) * 0.004);
	float lines = max(grid(world_pos.xz, 5.0, 0.05) * 0.35, grid(world_pos.xz, 25.0, 0.14) * 0.8) * fade;
	ALBEDO = mix(base_color, line_color, lines);
	ROUGHNESS = 0.95;
}
"""
const FACE_SHADER := """
shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled, fog_disabled;
uniform vec3 color : source_color = vec3(1.0, 0.7, 0.25);
uniform float strength = 0.0;
uniform vec2 cells = vec2(10.0, 6.0);
void fragment() {
	vec2 g = abs(fract(UV * cells) - 0.5);
	float line = smoothstep(0.43, 0.48, max(g.x, g.y));
	ALBEDO = color;
	ALPHA = strength * (0.05 + 0.55 * line);
}
"""
## Faces drawn in 3D: sides and floor only. The top face ends up between camera and play space when
## the camera rises above the arena ceiling, the front face overlays incoming rounds and the rear
## face sits in front of the camera (capture r1), so those three are HUD-only.
const FACE_INDICES := [0, 1, 2]

var space: CombatSpace3D
var faces := {}

var arc_center := Vector3.ZERO
var arc_radius := 72.0

func configure(combat_space: CombatSpace3D, center: Vector3, radius: float) -> void:
	space = combat_space
	arc_center = center
	arc_radius = radius
	_build_light()
	_build_ground()
	_build_frame()
	_build_blockers()
	_build_landmarks()

func _build_light() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.56, 0.43, 0.36)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.46, 0.40, 0.40)
	env.ambient_light_energy = 1.0
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.3
	env.fog_enabled = true
	env.fog_light_color = Color(0.58, 0.43, 0.34)
	env.fog_density = 0.0022
	env.fog_sky_affect = 0.0
	var world := WorldEnvironment.new()
	world.name = "CombatEnvironment"
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.name = "CombatSun"
	sun.light_color = Color(1.0, 0.87, 0.74)
	sun.light_energy = 1.7
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 220.0
	add_child(sun)
	sun.transform = Transform3D.IDENTITY.looking_at(Vector3(0.35, -0.8, 0.5), Vector3.UP)

func _unshaded(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = color
	return material

func _build_ground() -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(900, 900)
	var material := ShaderMaterial.new()
	material.shader = Shader.new()
	material.shader.code = GROUND_SHADER
	var ground := MeshInstance3D.new()
	ground.name = "Ground"
	ground.mesh = plane
	ground.material_override = material
	ground.position = Vector3(0, space.ground_y, 150)
	add_child(ground)

## Thin semicircular rails and endpoint posts: no screen-covering cage in the firing lane.
func _arc_point(angle: float, y: float) -> Vector3:
	return Vector3(arc_center.x + sin(angle) * arc_radius, y, arc_center.z - cos(angle) * arc_radius)

func _build_frame() -> void:
	var mesh := ImmediateMesh.new()
	mesh.surface_begin(Mesh.PRIMITIVE_LINES)
	for y in [space.ground_y + 0.06, space.arena.position.y, space.arena.end.y]:
		for i in 96:
			mesh.surface_add_vertex(_arc_point(-PI * 0.5 + PI * i / 96.0, y))
			mesh.surface_add_vertex(_arc_point(-PI * 0.5 + PI * (i + 1) / 96.0, y))
	for angle in [-PI * 0.5, PI * 0.5]:
		mesh.surface_add_vertex(_arc_point(angle, space.ground_y))
		mesh.surface_add_vertex(_arc_point(angle, space.arena.end.y))
	mesh.surface_end()
	var frame := MeshInstance3D.new()
	frame.name = "SemicircleBoundary"
	frame.mesh = mesh
	frame.material_override = _unshaded(Color(1.0, 0.72, 0.35, 0.35))
	frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(frame)

func update_edges(_margins: PackedFloat32Array) -> void:
	pass # Four active limits are shown next to the player's core by CombatHud.

func _build_blockers() -> void:
	var rock := StandardMaterial3D.new()
	rock.albedo_color = Color(0.36, 0.2, 0.13)
	rock.roughness = 1.0
	for i in space.blockers.size():
		var blocker := space.blockers[i]
		var mesh := BoxMesh.new()
		mesh.size = blocker.size # Exactly the collision box: what you see is what blocks.
		var node := MeshInstance3D.new()
		node.name = "Blocker%d" % i
		node.mesh = mesh
		node.material_override = rock
		node.position = blocker.get_center()
		add_child(node)

func _build_landmarks() -> void:
	var mesa := StandardMaterial3D.new()
	mesa.albedo_color = Color(0.45, 0.26, 0.17)
	mesa.roughness = 1.0
	# Fixed layout: parallax and scale references outside the arena, no collision.
	var spots := [
		[Vector3(-95, 0, 260), Vector3(70, 34, 50)], [Vector3(120, 0, 320), Vector3(90, 48, 60)],
		[Vector3(10, 0, 420), Vector3(140, 26, 70)], [Vector3(-60, 0, 150), Vector3(26, 14, 22)],
		[Vector3(58, 0, 120), Vector3(18, 10, 16)], [Vector3(-42, 0, 40), Vector3(8, 5, 9)],
		[Vector3(46, 0, 20), Vector3(10, 6, 7)], [Vector3(-38, 0, -10), Vector3(6, 4, 6)],
		[Vector3(40, 0, 75), Vector3(7, 9, 7)], [Vector3(-48, 0, 95), Vector3(9, 7, 12)]]
	for spot in spots:
		var size: Vector3 = spot[1]
		var mesh := CylinderMesh.new()
		mesh.top_radius = size.x * 0.4
		mesh.bottom_radius = size.x * 0.5
		mesh.height = size.y
		mesh.radial_segments = 9
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.material_override = mesa
		node.position = spot[0] + Vector3(0, size.y * 0.5, 0)
		node.scale = Vector3(1, 1, size.z / size.x)
		add_child(node)
