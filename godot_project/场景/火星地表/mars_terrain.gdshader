shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

// Zion / Bryce terrain. COLOR.rgb = sRGB albedo from MarsTerrainGenerator, COLOR.a = slickrock weight.
// Detail is world-space value noise, never a tiling texture. Every noise has a period that divides 4096 m
// (wn(p, N) = N cells per 4096 m); origin_wrap carries the floating-origin offset modulo 4096 m.
// Cross-bedding on slickrock = contour lines of a stretched noise field: long, sub-parallel, unevenly spaced.

uniform vec2 origin_wrap = vec2(0.0);
uniform float tone_strength : hint_range(0.0, 0.6) = 0.12;
uniform float grain_strength : hint_range(0.0, 0.6) = 0.09;
uniform float stripe_strength : hint_range(0.0, 1.0) = 0.22;
uniform float roughness_value : hint_range(0.0, 1.0) = 0.93;
uniform float specular_value : hint_range(0.0, 1.0) = 0.25;
// Custom fog: near terrain hazes toward a mix of the environment fog and the sky colour (clearer air than the
// hangar's own fog), far terrain toward the sky, so the edge of the generated area melts into the sky.
uniform vec4 horizon_color : source_color = vec4(0.5, 0.42, 0.38, 1.0);
uniform float horizon_energy = 1.9;
uniform vec4 haze_color : source_color = vec4(0.36, 0.22, 0.15, 1.0);
uniform float haze_energy = 0.7;
uniform float haze_density = 0.0035;
uniform float haze_scale : hint_range(0.0, 1.0) = 0.45;
uniform float haze_sky_mix : hint_range(0.0, 1.0) = 0.55;
uniform float fade_start = 820.0;
uniform float fade_end = 1020.0;
uniform bool debug_lod = false;
instance uniform float lod_level = 0.0;

varying vec3 world_pos;

float hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float periodic_noise(vec2 p, vec2 period) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	float a = hash12(mod(i, period));
	float b = hash12(mod(i + vec2(1.0, 0.0), period));
	float c = hash12(mod(i + vec2(0.0, 1.0), period));
	float d = hash12(mod(i + vec2(1.0, 1.0), period));
	return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

// Value noise with n cells per 4096 m (feature size 4096 / n metres).
float wn(vec2 p, float n) {
	return periodic_noise(p * (n / 4096.0), vec2(n));
}

// Stretched value noise: n.x cells per 4096 m along x, n.y along z. Contours run along the long axis.
float wn2(vec2 p, vec2 n) {
	return periodic_noise(p * (n / 4096.0), n);
}

vec3 srgb_to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 albedo = srgb_to_linear(COLOR.rgb);
	float slick = COLOR.a;
	vec2 p = mod(world_pos.xz + origin_wrap, 4096.0);
	float dist = length(VERTEX);
	float near = 1.0 - smoothstep(30.0, 200.0, dist);
	float tone = wn(p, 111.0) * 0.6 + wn(p, 293.0) * 0.4;
	float grain = wn(p, 1777.0) * 0.5 + wn(p, 6553.0) * 0.5;
	albedo *= 1.0 + (tone - 0.5) * tone_strength + (grain - 0.5) * grain_strength * near;
	if (slick > 0.01 && stripe_strength > 0.0) {
		// ~180 m patches switch between two bed-set directions; lines fade out before they alias.
		float set_w = smoothstep(0.3, 0.7, wn(p, 23.0));
		float field = mix(wn2(p, vec2(47.0, 331.0)), wn2(p, vec2(331.0, 47.0)), set_w) * 14.0 + wn(p, 239.0) * 2.0 + wn(p, 887.0) * 0.5;
		float fw = fwidth(field);
		float dline = abs(fract(field + 0.5) - 0.5);
		float line = 1.0 - smoothstep(0.07, 0.07 + 1.5 * fw, dline);
		float strength = 0.35 + 0.65 * hash12(vec2(floor(field + 0.5), 7.0));
		float fade = (1.0 - smoothstep(0.25, 0.5, fw)) * (1.0 - smoothstep(80.0, 260.0, dist));
		albedo *= mix(vec3(1.0), vec3(0.74, 0.60, 0.56), line * strength * stripe_strength * slick * fade);
		albedo *= 1.0 + (hash12(vec2(floor(field), 3.0)) - 0.5) * 0.36 * stripe_strength * slick * fade;
	}
	if (debug_lod) {
		vec3 tint = lod_level < 0.5 ? vec3(0.85, 0.25, 0.1) : lod_level < 1.5 ? vec3(0.9, 0.7, 0.1) : lod_level < 2.5 ? vec3(0.2, 0.6, 0.3) : vec3(0.2, 0.4, 0.85);
		albedo = mix(albedo, tint * 0.5, 0.65);
	}
	float haze = 1.0 - exp(-haze_density * haze_scale * dist);
	float edge = smoothstep(fade_start, fade_end, dist);
	vec3 sky = horizon_color.rgb * horizon_energy;
	vec3 near_fog = mix(haze_color.rgb * haze_energy, sky, haze_sky_mix);
	FOG = vec4(mix(near_fog, sky, smoothstep(120.0, fade_end, dist)), max(haze, edge));
	ALBEDO = clamp(albedo, 0.0, 1.0);
	ROUGHNESS = roughness_value;
	SPECULAR = specular_value;
}
