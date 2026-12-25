// Tileable Perlin-Worley shape noise in R, Worley octaves in GBA. Rendered once, slice by slice.
precision highp float;
uniform float uSlice;
uniform float uSize;
in vec2 vUv;
out vec4 outColor;

vec3 h33(vec3 p, float per) {
  p = mod(p, per);
  p = vec3(dot(p, vec3(127.1, 311.7, 74.7)), dot(p, vec3(269.5, 183.3, 246.1)), dot(p, vec3(113.5, 271.9, 124.6)));
  return fract(sin(p) * 43758.5453123);
}
float worley(vec3 p, float per) {
  p *= per;
  vec3 i = floor(p), f = fract(p);
  float d = 1.0;
  for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) {
    vec3 g = vec3(x, y, z);
    vec3 r = g + h33(i + g, per) - f;
    d = min(d, dot(r, r));
  }
  return 1.0 - sqrt(d);
}
float gradient(vec3 p, float per) {
  p *= per;
  vec3 i = floor(p), f = fract(p);
  vec3 w = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  float v = 0.0;
  for (int c = 0; c < 8; c++) {
    vec3 o = vec3(c & 1, (c >> 1) & 1, (c >> 2) & 1);
    vec3 g = h33(i + o, per) * 2.0 - 1.0;
    vec3 m = mix(1.0 - w, w, o);
    v += m.x * m.y * m.z * dot(g, f - o);
  }
  return v;
}
float remap(float x, float a, float b, float c, float d) { return c + (x - a) / (b - a) * (d - c); }
void main() {
  vec3 p = vec3(vUv, (uSlice + 0.5) / uSize);
  float pn = 0.0, a = 0.5, per = 4.0;
  for (int i = 0; i < 4; i++) { pn += a * gradient(p, per); per *= 2.0; a *= 0.5; }
  pn = clamp(pn * 1.1 + 0.5, 0.0, 1.0);
  float w1 = worley(p, 4.0) * 0.625 + worley(p, 8.0) * 0.25 + worley(p, 16.0) * 0.125;
  float w2 = worley(p, 8.0) * 0.625 + worley(p, 16.0) * 0.25 + worley(p, 32.0) * 0.125;
  float w3 = worley(p, 16.0) * 0.75 + worley(p, 32.0) * 0.25;
  outColor = vec4(clamp(remap(pn, w1 - 1.0, 1.0, 0.0, 1.0), 0.0, 1.0), w1, w2, w3);
}
