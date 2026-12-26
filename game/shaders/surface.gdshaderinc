#include "site.gdshaderinc"
uniform sampler2D tex_diff : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D tex_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_arm : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D tex_wood : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform vec3 tint = vec3(1.0);
uniform float has_diff = 0.0;
uniform float has_arm = 0.0;
uniform float has_nor = 0.0;
uniform float sat = 1.0;
uniform float rough = 1.0;
uniform float metal = 0.0;
uniform float bumpy = 1.0;
uniform float glow = 0.0;
uniform float mirror = 0.0;
uniform float grass = 0.0;
uniform float ground = 0.0;
uniform float shade_from = 63.0;
varying vec3 wp;
varying vec3 wn;
varying float sunny;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = NORMAL;
}

void fragment() {
	vec3 a = tint;
	float d = length(VERTEX);
#ifdef GROUND
	dist3 = d;
#endif
	float big = soft(wp.xz * 0.055) * 0.6 + soft(wp.xz * 0.21) * 0.4;
	if (has_diff > 0.5) {
		vec3 t = texture(tex_diff, UV).rgb;
		if (ground > 0.5) {
			// a second, larger layer hides the repeat
			t = mix(t, texture(tex_diff, UV * 0.273 + 0.31).rgb, 0.45);
		}
		a = grey(t, sat) * tint;
	}
	float r = mix(1.0, texture(tex_arm, UV).g, has_arm) * rough;
	if (grass > 0.5) {
		float wood = smoothstep(0.25, 0.8, COLOR.g + (soft(wp.xz * 0.9) - 0.5) * 0.35);
		a *= lawn(wp.xz);
		vec3 f = grey(texture(tex_wood, UV * 1.1).rgb, 0.22) * vec3(0.42, 0.35, 0.27);
		a = mix(a, f, wood);
		r = 0.95;
	} else if (ground > 0.5) {
		a *= 0.94 + 0.12 * big;
	}
	vec4 s = site_at(wp.xz);
	sunny = s.a;
	if (ground > 0.5) {
		AO = mix(1.0, 0.55 + 0.45 * s.a, 0.75);
	} else {
		// walls darken towards the ground
		AO = 0.72 + 0.28 * smoothstep(0.0, 2.2, wp.y);
	}
	AO_LIGHT_AFFECT = 0.12;
	if (has_nor > 0.5) {
		NORMAL_MAP = texture(tex_nor, UV).rgb;
		NORMAL_MAP_DEPTH = bumpy * (1.0 - smoothstep(12.0, 70.0, d) * 0.92);
	}
	ALBEDO = a;
	ROUGHNESS = clamp(r, 0.04, 1.0);
	METALLIC = metal;
	SPECULAR = mix(0.35, 0.9, mirror);
	EMISSION = tint * glow;
}
