shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx;
#include "plant.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;

void fragment() {
	if (gone > 0.0 && fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715)))) < gone) {
		discard;
	}
	vec4 c = texture(tex, UV);
	vec2 px = UV * vec2(textureSize(tex, 0));
	float lod = max(0.0, 0.5 * log2(max(dot(dFdx(px), dFdx(px)), dot(dFdy(px), dFdy(px)))));
	ALPHA = clamp(c.a * (1.0 + lod * 0.30), 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALBEDO = c.rgb * tint;
	ROUGHNESS = 0.6;
	SPECULAR = 0.22;
	BACKLIGHT = c.rgb * tint * vec3(0.55, 0.6, 0.3);
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	AO = open;
	AO_LIGHT_AFFECT = 0.5;
}
