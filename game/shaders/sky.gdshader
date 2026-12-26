shader_type sky;
uniform sampler2D photo : filter_linear, repeat_enable;
uniform float turn = 0.0;
uniform vec3 power = vec3(1.0);
uniform vec3 sun_dir = vec3(0.0, 1.0, 0.0);
uniform vec3 sun_col = vec3(0.0);
uniform float moon = 0.0;
uniform float stars = 0.0;

float hash(vec3 p) {
	p = fract(p * 0.3183099 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

void sky() {
	// same mapping as Blender's environment texture (x, y, z) = (EYEDIR.x, -EYEDIR.z, EYEDIR.y)
	float a = atan(-EYEDIR.z, EYEDIR.x) - turn;
	vec2 uv = vec2(0.5 - a / TAU, acos(clamp(EYEDIR.y, -1.0, 1.0)) / PI);
	uv.y = min(uv.y, 0.497);
	vec3 c = textureLod(photo, vec2(fract(uv.x), uv.y), 0.0).rgb * power;
	if (!AT_CUBEMAP_PASS) {
		float d = acos(clamp(dot(EYEDIR, sun_dir), -1.0, 1.0));
		if (moon > 0.5) {
			float r = 0.022;
			vec3 side = normalize(cross(sun_dir, vec3(0.0, 1.0, 0.0)));
			vec2 q = vec2(dot(EYEDIR, side), dot(EYEDIR, cross(side, sun_dir))) / r;
			float sea = smoothstep(0.35, 0.7, 0.5 + 0.25 * sin(q.x * 3.1 + 1.0) * cos(q.y * 2.7) + 0.2 * sin(q.x * 6.0 + q.y * 4.0));
			c = mix(c, vec3(1.0, 0.97, 0.88) * (3.0 - 1.1 * sea), smoothstep(r, r * 0.94, d));
			c += vec3(0.5, 0.6, 0.8) * 0.10 * exp(-d * 9.0);
		} else {
			c += sun_col * smoothstep(0.0125, 0.0095, d);
			c += sun_col * 0.012 * exp(-d * 14.0);
		}
		if (stars > 0.0 && EYEDIR.y > 0.0) {
			vec3 g = floor(EYEDIR * 230.0);
			float s = hash(g);
			vec3 f = fract(EYEDIR * 230.0) - 0.5;
			c += vec3(0.9, 0.95, 1.0) * stars * step(0.9965, s) * smoothstep(0.32, 0.0, length(f)) * smoothstep(0.02, 0.3, EYEDIR.y) * fract(s * 7919.0);
		}
	}
	COLOR = c;
}
