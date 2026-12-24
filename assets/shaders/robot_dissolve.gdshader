// Dissolve / rebuild for the salvage bot (scripts/salvage/robot_dissolve.gd puts it in
// place of the bot's own materials and copies their textures and settings across).
// Each point gets a value from its height above base_y (0 at the feet, 0.8 at the top
// of the head) plus some noise; only points with cut_low <= value <= cut_high are drawn,
// and the edges next to a cut glow.
//   Dissolving in acid:  cut_low climbs 0 -> 1, the bot eats away from the feet up.
//   Rebuilding:          cut_high climbs 0 -> 1, the bot builds up from the feet.
shader_type spatial;
render_mode cull_back, depth_draw_opaque;

uniform vec4 albedo_color : source_color = vec4(1.0);
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform bool use_albedo_tex = false;
uniform float roughness = 0.8;
uniform sampler2D rough_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec4 rough_channel = vec4(0.0, 1.0, 0.0, 0.0);
uniform bool use_rough_tex = false;
uniform float metallic = 0.0;
uniform sampler2D metal_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec4 metal_channel = vec4(0.0, 0.0, 1.0, 0.0);
uniform bool use_metal_tex = false;
uniform vec3 emission : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform sampler2D emission_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform bool use_emission_tex = false;
uniform vec2 uv_scale = vec2(1.0);
uniform vec2 uv_offset = vec2(0.0);

uniform float base_y = 0.0;
uniform float height = 1.85;
uniform float cut_low = -1.0;
uniform float cut_high = 2.0;
uniform float edge = 0.045;
uniform vec3 edge_color : source_color = vec3(0.45, 1.0, 0.25);
uniform float edge_energy = 5.0;

varying vec3 wpos;

float hash(vec3 p) {
	p = fract(p * 0.3183099 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float vnoise(vec3 x) {
	vec3 i = floor(x);
	vec3 f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x),
	               mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
	           mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x),
	               mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float n = vnoise(wpos * 16.0) * 0.6 + vnoise(wpos * 47.0) * 0.4;
	float v = clamp((wpos.y - base_y) / height, 0.0, 1.0) * 0.8 + n * 0.2;
	if (v < cut_low || v > cut_high) {
		discard;
	}
	vec2 uv = UV * uv_scale + uv_offset;
	vec4 a = albedo_color;
	if (use_albedo_tex) {
		a *= texture(albedo_tex, uv);
	}
	float r = roughness;
	if (use_rough_tex) {
		r *= dot(texture(rough_tex, uv), rough_channel);
	}
	float m = metallic;
	if (use_metal_tex) {
		m *= dot(texture(metal_tex, uv), metal_channel);
	}
	vec3 e = emission * emission_energy;
	if (use_emission_tex) {
		e *= texture(emission_tex, uv).rgb;
	}
	float g = clamp(max(1.0 - (v - cut_low) / edge, 1.0 - (cut_high - v) / edge), 0.0, 1.0);
	ALBEDO = mix(a.rgb, edge_color, g);
	ROUGHNESS = r;
	METALLIC = m * (1.0 - g);
	EMISSION = e + edge_color * g * edge_energy;
}
