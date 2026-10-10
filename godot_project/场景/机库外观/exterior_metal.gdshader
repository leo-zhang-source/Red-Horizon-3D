shader_type spatial;
// 07 号机库外观：波纹金属板（墙板、屋面、补板）。
// UV 以米为单位：UV.x 横跨波纹，UV.y 顺着波纹。TANGENT 必须沿 +UV.x（hangar_exterior.gd 生成网格时保证）。
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec4 base_color : source_color = vec4(0.60, 0.58, 0.55, 1.0);
uniform sampler2D grime_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float grime_tiles_per_m = 0.16;
uniform float grime_strength = 1.0;
uniform float streak_strength = 0.3; // 顺着波纹拉长的尘痕
uniform float rib_pitch = 0.25;      // 波纹间距（米），0 = 平板
uniform float rib_slope = 0.9;
uniform float seam_every = 1.0;      // 板缝间距（米），0 = 没有板缝
uniform float roughness = 0.55;
uniform float metallic = 0.35;
uniform vec4 dust_color : source_color = vec4(0.52, 0.32, 0.20, 1.0);
uniform float dust_ground_y = -0.2;
uniform float dust_height = 1.6;
uniform float roof_dust = 0.3;

varying vec3 world_pos;
varying vec3 world_normal;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 grime = texture(grime_tex, UV * grime_tiles_per_m).rgb;
	vec3 streak = texture(grime_tex, vec2(UV.x * 0.7, UV.y * 0.04)).rgb;
	vec3 albedo = base_color.rgb * mix(vec3(1.0), grime, grime_strength) * mix(vec3(1.0), streak, streak_strength);
	if (seam_every > 0.0) {
		// Darker line at each sheet joint; fades out before it would alias.
		float d = abs(fract(UV.x / seam_every + 0.5) - 0.5) * seam_every;
		float seam_fade = 1.0 - smoothstep(0.05, 0.3, fwidth(UV.x / seam_every));
		albedo *= 1.0 - 0.3 * (1.0 - smoothstep(0.012, 0.035, d)) * seam_fade;
	}
	float ground = 1.0 - smoothstep(dust_ground_y, dust_ground_y + dust_height, world_pos.y);
	float up = smoothstep(0.55, 0.95, world_normal.y) * roof_dust;
	albedo = mix(albedo, dust_color.rgb, clamp(ground * 0.75 + up, 0.0, 1.0));
	ALBEDO = albedo;
	if (rib_pitch > 0.0) {
		float cycles = UV.x / rib_pitch;
		// Fade the ribs before they alias; far away the sheet reads as flat metal.
		float fade = 1.0 - smoothstep(0.2, 0.5, fwidth(cycles));
		NORMAL = normalize(NORMAL - TANGENT * cos(cycles * 6.2831853) * rib_slope * fade);
	}
	ROUGHNESS = roughness;
	METALLIC = metallic;
}
