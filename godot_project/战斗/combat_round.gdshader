shader_type spatial;
// Combat round: solid bright core with a coloured rim. Unshaded and fog-free so rounds are never
// swallowed by haze; glow stays limited because only the core exceeds the bloom threshold.
render_mode unshaded, fog_disabled, cull_back;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 1.0);
uniform vec3 rim_color : source_color = vec3(1.0, 0.16, 0.82);
uniform float core_energy = 2.2;
uniform float rim_energy = 1.25;

varying vec4 instance_tint;

void vertex() {
	instance_tint = COLOR;
}

void fragment() {
	float facing = clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0);
	float core = smoothstep(0.45, 0.9, facing);
	ALBEDO = mix(rim_color * rim_energy, core_color * core_energy, core) * instance_tint.rgb;
}
