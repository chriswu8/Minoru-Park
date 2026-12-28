shader_type spatial;
render_mode cull_disabled, shadows_disabled, depth_draw_never;
// Window glass: clear when you look straight through, more like a mirror at an angle.
void fragment() {
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	NORMAL = n;
	float f = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 4.0);
	ALBEDO = vec3(0.10, 0.16, 0.16);
	ROUGHNESS = 0.05;
	SPECULAR = 0.6;
	ALPHA = mix(0.10, 0.62, f);
}
