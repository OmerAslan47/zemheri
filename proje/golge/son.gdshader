shader_type canvas_item;
// Son islem: vinyet, film greni, hafif renk kaymasi, soguk/korku kenarlari, bogulma
uniform sampler2D ekran : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform float gren = 0.045; uniform float vinyet = 0.42; uniform float kayma = 0.0011;
uniform float buz = 0.0; uniform float korku = 0.0; uniform float parlaklik = 1.0; uniform float dinle = 0.0; uniform float olum = 0.0;
float h(vec2 p) { p = fract(p * vec2(443.897, 441.423)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
float g(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
void fragment() {
	vec2 u = SCREEN_UV; vec2 c = u - 0.5; float r = dot(c, c);
	float nabiz = korku * (0.5 + 0.5 * sin(TIME * 9.0));
	u += c * r * (-0.02 * korku - 0.05 * olum) ;
	vec2 k = c * (kayma + 0.004 * korku * r + 0.01 * olum);
	vec3 s = vec3(texture(ekran, u + k).r, texture(ekran, u).g, texture(ekran, u - k).b);
	float l = dot(s, vec3(0.299, 0.587, 0.114));
	s = mix(s, vec3(l) * vec3(0.80, 0.92, 1.05), dinle * 0.65);
	float v = smoothstep(0.12, 0.62, r * (1.0 + 0.35 * nabiz + 0.8 * dinle));
	s *= 1.0 - v * (vinyet + 0.30 * korku + 0.3 * dinle);
	float bz = smoothstep(0.17, 0.52, r + 0.16 * (g(u * 14.0) + 0.5 * g(u * 47.0) - 0.75)) * buz;
	s = mix(s, vec3(0.62, 0.72, 0.84) * (0.10 + 0.55 * l), bz * 0.45);
	s = mix(s, vec3(l * 0.7, l * 0.08, l * 0.06), olum * 0.8);
	float n = h(u * vec2(1920.0, 1080.0) * 0.73 + fract(TIME * 7.13) * 91.7) - 0.5;
	s += n * gren * (0.35 + 0.9 * (1.0 - smoothstep(0.0, 0.5, l)));
	COLOR = vec4(max(s, 0.0) * parlaklik, 1.0);
}
