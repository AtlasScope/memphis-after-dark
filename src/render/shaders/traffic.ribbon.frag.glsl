in vec2 vAcross;
in vec3 vL;
in vec3 vRun;
flat in float vLane;
uniform vec2 uNow;
out vec4 outColor;
float hash(float n) { return fract(sin(n * 127.1) * 43758.5453); }
float hash2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float bump(float x) { float y = max(1.0 - x * x, 0.0); return 0.9375 * y * y; }
float noise(vec2 p) {
  vec2 i = floor(p), f = p - i;
  f *= f * (3.0 - 2.0 * f);
  return mix(mix(hash2(i), hash2(i + vec2(1.0, 0.0)), f.x), mix(hash2(i + vec2(0.0, 1.0)), hash2(i + 1.0), f.x), f.y);
}
// How bright the light is along a line, 1 on average: a few vehicles leave streaks, many of them a steady line. Every ten
// minutes others are on their way
float along(float own, float much) {
  float t = uNow.x * 6.0 + own, k = floor(t);
  vec2 p = vRun.xy + own * 37.0;
  float n = mix(noise(p + vec2(hash(k), hash(k + 0.5)) * 91.0), noise(p + vec2(hash(k + 1.0), hash(k + 1.5)) * 91.0), t - k);
  return max(0.0, 1.0 + (n * 2.0 - 1.0) * 2.2 * much);
}
void main() {
  // One line from afar, two from nearer. Close by every pair of lamps draws its own thread, as wide apart and as high as the
  // car had them
  float pixels = 2.0 / max(fwidth(vAcross.x), 1e-4), near = 1.0 - smoothstep(0.95, 1.6, vAcross.y);
  float two = near * smoothstep(9.0, 20.0, pixels), many = near * smoothstep(60.0, 130.0, pixels);
  float f = bump(vAcross.x), pair = bump((abs(vAcross.x) - 0.7) / 0.28) / 0.56;
  if (many < 1.0) f = mix(f, pair, two) * along(vLane, vRun.z);
  if (many > 0.0) {
    // The same threads everywhere, so that they run on from a lane through a junction into the next one
    float cell = (vAcross.x + 1.0) * 13.0, own = hash(floor(cell) + 7.0);
    f = mix(f, pair * own * own * 3.0 * bump((fract(cell) - 0.5) / 0.3) / 0.3 * along(own, min(1.0, vRun.z * 1.5)), many);
  }
  outColor = vec4(min(vL * f, vec3(6000.0)), 0.0);
}
