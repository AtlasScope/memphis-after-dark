// A tile of short waves that all run roughly along +x: slope xy, slope squared, height.
// The water shader scrolls copies of it at the speed waves of that size really travel.
#define PI 3.14159265359
uniform vec4 uWaves[64]; // kx, ky (integers), slope amplitude, phase
in vec2 vUv;
out vec4 outColor;
void main() {
  vec2 s = vec2(0.0);
  float h = 0.0;
  for (int i = 0; i < 64; i++) {
    vec4 w = uWaves[i];
    float k = length(w.xy);
    float a = 2.0 * PI * (dot(w.xy, vUv) + w.w);
    float c = cos(a) + 0.25 * cos(2.0 * a); // slightly peaked crests, as short wind waves have
    s += w.xy / k * w.z * c;
    h += w.z / (2.0 * PI * k) * (sin(a) + 0.125 * sin(2.0 * a));
  }
  outColor = vec4(s, dot(s, s), h);
}
