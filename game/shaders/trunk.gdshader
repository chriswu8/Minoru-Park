shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_disabled;
#include "plant.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 wood = vec3(1.0);
uniform float plain = 0.0;

void fragment() {
	if (gone > 0.0 && fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715)))) < gone) {
		discard;
	}
	ALBEDO = plain > 0.5 ? wood : texture(tex, UV).rgb * wood;
	ROUGHNESS = 0.95;
	AO = open;
	AO_LIGHT_AFFECT = 0.3;
}
