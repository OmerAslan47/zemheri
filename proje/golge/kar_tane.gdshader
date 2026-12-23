shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled, diffuse_lambert_wrap;
// Isigi alan kar tanesi. Kapali mekanlarin icinde gorunmez.
uniform vec3 kutu_min[5]; uniform vec3 kutu_max[5];
uniform float uzama = 1.0;
uniform bool cizgi = false;      // firtina: tane ruzgar yonunde uzar
varying vec3 dp; varying float gor;
void vertex() {
	vec3 m = MODEL_MATRIX[3].xyz; dp = m; gor = 1.0;
	for (int i = 0; i < 5; i++) { if (all(greaterThan(m, kutu_min[i])) && all(lessThan(m, kutu_max[i]))) gor = 0.0; }
	float o = length(MODEL_MATRIX[0].xyz);
	vec3 hiz = normalize(INSTANCE_CUSTOM.xyz + vec3(0.001)); // kullanilmiyor: bos kalirsa kare
	mat4 mv = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * o, INV_VIEW_MATRIX[1] * o * uzama, INV_VIEW_MATRIX[2] * o, MODEL_MATRIX[3]);
	if (cizgi) {
		vec3 eksen = normalize(MODEL_MATRIX[1].xyz); vec3 yan = normalize(cross(eksen, INV_VIEW_MATRIX[3].xyz - m));
		mv = VIEW_MATRIX * mat4(vec4(yan * o, 0.0), vec4(eksen * o * uzama, 0.0), vec4(cross(yan, eksen) * o, 0.0), MODEL_MATRIX[3]);
	}
	MODELVIEW_MATRIX = mv; MODELVIEW_NORMAL_MATRIX = mat3(1.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
	if (gor < 0.5) VERTEX = vec3(0.0);
}
void fragment() {
	float r = length(UV - 0.5) * 2.0; float yak = smoothstep(0.25, 0.9, -VERTEX.z);
	ALBEDO = vec3(0.92, 0.95, 1.0); ROUGHNESS = 1.0;
	ALPHA = smoothstep(1.0, 0.25, r) * 0.80 * yak * gor * COLOR.a;
}
