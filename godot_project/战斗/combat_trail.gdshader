shader_type spatial;
// Short additive streak behind a moving round. Instance alpha scales it (0 hides it).
render_mode unshaded, fog_disabled, blend_add, depth_draw_never, cull_disabled;

uniform vec3 color : source_color = vec3(1.0, 0.2, 0.8);
uniform float energy = 0.8;

varying vec4 instance_tint;

void vertex() {
	instance_tint = COLOR;
}

void fragment() {
	float fade = sin(clamp(UV.y, 0.0, 1.0) * PI);
	ALBEDO = color * energy * fade * instance_tint.a;
}
