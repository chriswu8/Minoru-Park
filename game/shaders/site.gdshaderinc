// The whole site in one picture: r height, g grass, b woodland, a sunlight reaching the ground.
uniform sampler2D site : filter_linear, repeat_disable;
const vec2 SITE0 = vec2(-400.0, -520.0);
const vec2 SITE1 = vec2(820.0, 960.0);
vec4 site_at(vec2 xz) {
	vec2 u = (vec2(xz.x, -xz.y) - SITE0) / SITE1;
	return textureLod(site, vec2(u.x, 1.0 - u.y), 0.0);
}
float n21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float soft(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(n21(i), n21(i + vec2(1, 0)), f.x), mix(n21(i + vec2(0, 1)), n21(i + vec2(1, 1)), f.x), f.y);
}
// The lawn's gentle change of green from place to place, shared by the ground and the blades standing on it.
vec3 lawn(vec2 p) {
	float big = soft(p * 0.045) * 0.6 + soft(p * 0.16) * 0.4;
	return mix(vec3(1.05, 1.01, 0.92), vec3(0.95, 0.99, 0.98), smoothstep(0.2, 0.8, big));
}
vec3 grey(vec3 t, float s) { return mix(vec3(dot(t, vec3(0.2126, 0.7152, 0.0722))), t, s); }
