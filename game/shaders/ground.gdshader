shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_disabled;
#define GROUND
varying float dist3;
#include "surface.gdshaderinc"

// Beyond the reach of real shadows the shade map takes over.  It dims the sun only, exactly as a shadow does.
void light() {
	float far = smoothstep(46.0, 62.0, dist3);
	float seen = min(ATTENUATION, mix(1.0, smoothstep(0.25, 0.95, sunny), far));
	DIFFUSE_LIGHT += clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * seen * LIGHT_COLOR / PI;
}
