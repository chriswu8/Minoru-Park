shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, shadows_disabled, skip_vertex_transform;
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 grid = vec2(16.0, 9.0);
uniform float fade_in = 100.0;
varying vec3 tint;
varying flat vec2 cell;
varying float gone;
varying vec3 side;

void vertex() {
	// INSTANCE_CUSTOM: tint, first picture; the turn of the tree hides in the matrix
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 cam = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	vec3 to = cam - o;
	to.y = 0.0;
	float d = length(to);
	to /= max(d, 0.001);
	float turn = atan(MODEL_MATRIX[0].z, MODEL_MATRIX[0].x);
	float w = length(MODEL_MATRIX[0].xyz);
	float h = length(MODEL_MATRIX[1].xyz);
	side = vec3(to.z, 0.0, -to.x);
	vec3 p = o + side * VERTEX.x * w + vec3(0.0, VERTEX.y * h, 0.0);
	float v = mod(round((atan(to.x, to.z) + turn) / TAU * 8.0) + 16.0, 8.0);
	float id = floor(INSTANCE_CUSTOM.a + 0.5) + mod(8.0 - v, 8.0);
	cell = vec2(mod(id, grid.x), floor(id / grid.x));
	tint = INSTANCE_CUSTOM.rgb;
	gone = 1.0 - smoothstep(fade_in - 5.0, fade_in, d);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	NORMAL = (VIEW_MATRIX * vec4(normalize(to * 0.6 + side * VERTEX.x * 0.0 + side * (UV.x - 0.5) * 1.6 + vec3(0.0, 0.25 + UV.y * 0.0 + (0.75 - UV.y) * 0.8, 0.0)), 0.0)).xyz;
}

void fragment() {
	if (gone > 0.0 && fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715)))) < gone) {
		discard;
	}
	vec2 uv = (cell + clamp(UV, vec2(0.004), vec2(0.996))) / grid;
	vec4 c = textureLod(tex, uv, clamp(textureQueryLod(tex, UV / grid).x, 0.0, 4.0));
	ALPHA = clamp(c.a * 1.25, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	ALBEDO = c.rgb * tint * 1.25;
	ROUGHNESS = 0.9;
	BACKLIGHT = c.rgb * tint * vec3(0.45, 0.5, 0.25);
}
