// Thick, glowing toxic sludge surface. Opaque on purpose: it's goo, not water,
// and opaque avoids transparency sorting issues with the terrain.
shader_type spatial;
render_mode cull_disabled;

uniform vec4 deep_color : source_color = vec4(0.05, 0.09, 0.02, 1.0);
uniform vec4 film_color : source_color = vec4(0.22, 0.24, 0.07, 1.0);
uniform vec4 glow_color : source_color = vec4(0.35, 0.80, 0.08, 1.0);
uniform float glow_strength : hint_range(0.0, 4.0) = 0.18;
uniform float pulse_speed = 0.6;

uniform sampler2D ripple_a : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D ripple_b : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D scum_noise : filter_linear_mipmap, repeat_enable;
uniform float ripple_scale = 0.04;
uniform vec2 flow_a = vec2(0.006, 0.004);
uniform vec2 flow_b = vec2(-0.004, 0.005);
uniform float ripple_depth : hint_range(0.0, 2.0) = 0.35;

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = world_pos.xz * ripple_scale;
	vec3 na = texture(ripple_a, uv + TIME * flow_a).rgb;
	vec3 nb = texture(ripple_b, uv * 1.9 + TIME * flow_b).rgb;
	NORMAL_MAP = mix(na, nb, 0.5);
	NORMAL_MAP_DEPTH = ripple_depth;

	// Slow-drifting yellow scum film on top of the dark goo.
	float scum = texture(scum_noise, uv * 0.6 + TIME * flow_a * 0.3).r;
	scum = smoothstep(0.6, 0.85, scum);

	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	float pulse = 0.5 + 0.5 * sin(TIME * pulse_speed + world_pos.x * 0.04 + world_pos.z * 0.03);

	ALBEDO = mix(deep_color.rgb, film_color.rgb, scum * 0.8);
	ROUGHNESS = mix(0.12, 0.9, scum);
	SPECULAR = mix(0.5, 0.1, scum);
	EMISSION = glow_color.rgb * glow_strength * (0.5 + 0.5 * pulse) * (1.0 - scum) * (1.0 - fresnel * 0.6);
}
