shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, skip_vertex_transform;
#include "site.gdshaderinc"
// a carpet of grass blades that stays put in the world while the visible patch moves along with the walker
uniform float span = 22.0;
uniform sampler2D tex_diff : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 base = vec3(1.0);
uniform float sat = 1.0;
uniform float gain = 1.0;
varying float sunny;
varying vec3 tint;
varying vec3 up;

void vertex() {
	vec3 cam = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	vec2 o = MODEL_MATRIX[3].xz;
	vec2 p = o + span * round((cam.xz - o) / span);
	vec4 s = site_at(p);
	float r = n21(p * 3.17);
	float d = distance(p, cam.xz);
	float grow = step(0.92, s.g) * (1.0 - smoothstep(span * 0.22, span * 0.5, d)) * (0.65 + 0.5 * r) * (1.0 - 0.8 * step(r, s.b));
	float a = r * 6.283;
	mat2 m = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
	vec3 v = VERTEX;
	v.y *= grow;
	v.xz = m * v.xz * step(0.01, grow);
	v.xz += vec2(sin(TIME * 1.6 + p.x * 0.7 + p.y * 0.3), cos(TIME * 1.2 + p.y * 0.8)) * 0.006 * UV.y * grow;
	vec3 w = vec3(p.x, s.r - 0.004, p.y) + v;
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);
	up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	NORMAL = up;
	tint = grey(textureLod(tex_diff, vec2(0.5), 12.0).rgb, sat) * base * lawn(p) * (0.88 + 0.24 * fract(r * 7.0 + UV.x));
	sunny = s.a;
}

void fragment() {
	NORMAL = up;
	ALBEDO = tint * gain * (0.72 + 0.56 * UV.y);
	AO = mix(1.0, 0.55 + 0.45 * sunny, 0.75);
	AO_LIGHT_AFFECT = 0.12;
	ROUGHNESS = 0.9;
}
