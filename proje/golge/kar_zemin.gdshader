shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Kar ortusu: taze kar + ezilmis patika (COLOR.r), ruzgar dalgalari, isikta pirilti
uniform sampler2D kar_renk : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D kar_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ezik_renk : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ezik_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 dp;
float h21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
void vertex() { dp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 u = dp.xz / 2.6; vec2 u2 = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * dp.xz / 7.3;
	float e = smoothstep(0.25, 0.75, COLOR.r + (texture(kar_renk, u2 * 1.7).g - 0.5) * 0.6);
	vec3 a = mix(texture(kar_renk, u).rgb, texture(kar_renk, u2).rgb, 0.45);
	vec3 b = texture(ezik_renk, dp.xz / 1.9).rgb;
	ALBEDO = mix(a * vec3(0.90, 0.94, 1.0), b * vec3(0.80, 0.84, 0.90), e);
	vec3 n1 = texture(kar_normal, u).rgb; vec3 n2 = texture(kar_normal, u2).rgb; vec3 n3 = texture(ezik_normal, dp.xz / 1.9).rgb;
	NORMAL_MAP = mix(mix(n1, n2, 0.5), n3, e); NORMAL_MAP_DEPTH = mix(0.9, 1.3, e);
	ROUGHNESS = mix(0.72, 0.85, e); SPECULAR = 0.35;
	float uz = length(VERTEX);
	vec2 c = floor(dp.xz * 260.0); float s = h21(c);
	vec3 yon = normalize(vec3(h21(c + 3.1) - 0.5, 0.35, h21(c + 7.7) - 0.5));
	float par = pow(max(dot(normalize((INV_VIEW_MATRIX * vec4(-normalize(VERTEX), 0.0)).xyz + yon * 0.8), yon), 0.0), 60.0) * step(0.965, s) * smoothstep(7.0, 1.0, uz);
	ROUGHNESS = mix(ROUGHNESS, 0.12, par * 0.8); SPECULAR = mix(SPECULAR, 1.0, par);
	SSS_STRENGTH = 0.10;
}
