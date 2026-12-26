shader_type spatial;
render_mode cull_disabled, unshaded;
// Only used to cast shadows: simple cards, no wind, no fading.
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform float leaf = 1.0;
void fragment() {
	if (leaf > 0.5 && textureLod(tex, UV, 3.0).a < 0.42) {
		discard;
	}
}
