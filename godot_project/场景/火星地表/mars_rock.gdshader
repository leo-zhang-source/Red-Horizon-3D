shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

// Scattered rocks share the terrain's fog (mars_terrain.gdshader), so a rock never looks hazier than the
// ground it sits on. COLOR = per-instance tint from the MultiMesh. Fog parameters are synced by the streamer.

uniform vec4 albedo_color : source_color = vec4(0.67, 0.55, 0.45, 1.0);
uniform vec4 horizon_color : source_color = vec4(0.5, 0.42, 0.38, 1.0);
uniform float horizon_energy = 1.9;
uniform vec4 haze_color : source_color = vec4(0.36, 0.22, 0.15, 1.0);
uniform float haze_energy = 0.7;
uniform float haze_density = 0.0035;
uniform float haze_scale : hint_range(0.0, 1.0) = 0.45;
uniform float haze_sky_mix : hint_range(0.0, 1.0) = 0.55;
uniform float fade_start = 820.0;
uniform float fade_end = 1020.0;

void fragment() {
	ALBEDO = albedo_color.rgb * COLOR.rgb;
	ROUGHNESS = 0.92;
	SPECULAR = 0.3;
	float dist = length(VERTEX);
	float haze = 1.0 - exp(-haze_density * haze_scale * dist);
	float edge = smoothstep(fade_start, fade_end, dist);
	vec3 sky = horizon_color.rgb * horizon_energy;
	vec3 near_fog = mix(haze_color.rgb * haze_energy, sky, haze_sky_mix);
	FOG = vec4(mix(near_fog, sky, smoothstep(120.0, fade_end, dist)), max(haze, edge));
}
