uniform float wind = 1.0;
uniform float fade_in = -1.0;      // appears beyond this distance
uniform float fade_out = 9999.0;   // gone beyond this distance
varying float open;
varying vec3 tint;
varying float gone;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float t = TIME * 0.9;
	vec3 sway = vec3(sin(t + w.x * 0.12 + w.z * 0.09), 0.0, cos(t * 0.8 + w.z * 0.13)) * 0.10 + vec3(sin(t * 3.1 + w.x * 1.7 + w.y * 2.1), sin(t * 2.7 + w.z * 2.3), 0.0) * 0.022;
	VERTEX += (vec4(sway * COLOR.g * wind, 0.0) * MODEL_MATRIX).xyz / max(0.01, dot(MODEL_MATRIX[1].xyz, MODEL_MATRIX[1].xyz));
	open = COLOR.r;
	tint = INSTANCE_CUSTOM.rgb;
	float d = distance(o.xz, MAIN_CAM_INV_VIEW_MATRIX[3].xz);
	gone = max(smoothstep(fade_out - 5.0, fade_out, d), 1.0 - smoothstep(fade_in - 5.0, fade_in, d) * step(0.0, fade_in) - step(fade_in, 0.0));
	if (gone >= 0.999) {
		VERTEX = vec3(0.0);        // nothing to draw: fold the tree away before it costs anything
	}
}

