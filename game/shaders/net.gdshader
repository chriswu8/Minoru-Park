shader_type spatial;
render_mode cull_disabled, shadows_disabled;
uniform vec3 tint = vec3(0.7);
void fragment() {
	// thin wires near by, an even veil far away
	vec2 g = UV * 14.0;
	vec2 w = fwidth(g);
	vec2 q = abs(fract(g) - 0.5);
	float line = max(smoothstep(0.42 - w.x, 0.46, q.x), smoothstep(0.42 - w.y, 0.46, q.y));
	ALPHA = mix(line, 0.24, smoothstep(0.15, 0.7, max(w.x, w.y))) * 0.8;
	ALBEDO = tint;
	ROUGHNESS = 0.7;
}
