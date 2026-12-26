shader_type spatial;
render_mode cull_disabled, depth_draw_always, shadows_disabled;
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap;
uniform sampler2D depth : hint_depth_texture, filter_nearest;
uniform vec3 deep : source_color = vec3(0.03, 0.09, 0.085);
uniform float clear = 0.55;
uniform float wave = 1.0;
uniform float scale = 1.0;
varying vec3 wp;

float h(vec2 p) {
	float t = TIME * 0.55;
	float a = sin(p.x * 1.7 + t * 1.3 + sin(p.y * 1.1 + t)) + sin(p.y * 2.3 - t * 1.1 + sin(p.x * 0.9 - t * 0.7));
	a += 0.5 * (sin(p.x * 5.1 + p.y * 3.3 + t * 2.4) + sin(p.y * 6.7 - p.x * 2.9 - t * 2.1));
	a += 0.22 * (sin(p.x * 13.0 - p.y * 7.0 + t * 4.0) + sin(p.y * 15.0 + p.x * 9.0 + t * 3.6));
	return a;
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = wp.xz * scale;
	float e = 0.02;
	vec2 g = vec2(h(p + vec2(e, 0.0)) - h(p - vec2(e, 0.0)), h(p + vec2(0.0, e)) - h(p - vec2(0.0, e))) / (2.0 * e);
	float far = 1.0 / (1.0 + max(0.0, -VERTEX.z - 12.0) * 0.045);          // small waves blur together in the distance
	vec3 n = normalize(vec3(-g.x, 1.0 / (0.0075 * wave * far), -g.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec2 uv = SCREEN_UV + (n.xz) * 0.06 / max(1.0, -VERTEX.z * 0.3);
	float d = texture(depth, uv).r;
	vec4 q = INV_PROJECTION_MATRIX * vec4(uv * 2.0 - 1.0, d, 1.0);
	float thick = max(0.0, VERTEX.z - q.z / q.w);
	if (thick <= 0.0) {
		uv = SCREEN_UV;
		d = texture(depth, uv).r;
		q = INV_PROJECTION_MATRIX * vec4(uv * 2.0 - 1.0, d, 1.0);
		thick = max(0.0, VERTEX.z - q.z / q.w);
	}
	float f = 0.02 + 0.98 * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0);
	vec3 under = textureLod(screen, uv, 0.0).rgb * exp(-thick * vec3(1.5, 0.75, 0.85) / max(clear, 0.05));
	ALBEDO = deep * (1.0 - exp(-thick * 1.4 / max(clear, 0.05)));
	EMISSION = under * (1.0 - f);
	ROUGHNESS = 0.04;
	SPECULAR = 0.5;
	METALLIC = 0.0;
}
