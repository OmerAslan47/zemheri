shader_type spatial;
render_mode unshaded, shadows_disabled;
// Ciplak ampul: ortada akkor tel, kenara dogru turuncu cam. Duz beyaz daire gorunmesin
void fragment() {
	float n = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	ALBEDO = mix(vec3(0.85, 0.34, 0.10), vec3(1.0, 0.70, 0.38) * 1.7, smoothstep(0.15, 0.80, n)) + vec3(1.0, 0.86, 0.62) * 5.0 * smoothstep(0.90, 0.995, n);
}
