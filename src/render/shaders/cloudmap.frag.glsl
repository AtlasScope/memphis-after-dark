// A tileable map of where clouds stand, 32 cloud lengths on a side. Drawn once; the marching reads it instead of
// adding up noise at every step. R clouds, G patches of a higher layer, B storm cells, A how tall each cloud grows.
// R, G and A hold deviations of a normal distribution, 6 of them from 0 to 1, so that a threshold sets the cover.
#include <mad_common>
in vec2 vUv;
out vec4 outColor;

float gradient(vec2 p, float per, float seed) {
  p *= per;
  vec2 i = floor(p), f = fract(p);
  vec2 w = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  float v = 0.0;
  for (int c = 0; c < 4; c++) {
    vec2 o = vec2(c & 1, (c >> 1) & 1);
    vec2 at = mod(i + o, per) + seed;
    vec2 g = vec2(hash12(at), hash12(at + 131.7)) * 2.0 - 1.0;
    vec2 m = mix(1.0 - w, w, o);
    v += m.x * m.y * dot(g, f - o);
  }
  return v;
}
float octaves(vec2 p, float per, int n, float seed) {
  float a = 1.0, s = 0.0;
  for (int i = 0; i < n; i++) { s += a * gradient(p, per, seed + float(i) * 41.0); per *= 2.0; a *= 0.5; }
  return s / 0.2; // the spread of such a sum, measured
}
void main() {
  float clouds = octaves(vUv, 32.0, 5, 3.0) * 0.8 + octaves(vUv, 12.0, 3, 700.0) * 0.6;
  float patches = octaves(vUv, 14.0, 5, 1400.0);
  float cells = 0.466 + 0.1234 * octaves(vUv, 40.0, 4, 2100.0);
  float tall = octaves(vUv, 20.0, 4, 2800.0);
  outColor = vec4(clouds / 6.0 + 0.5, patches / 6.0 + 0.5, cells, tall / 6.0 + 0.5);
}
