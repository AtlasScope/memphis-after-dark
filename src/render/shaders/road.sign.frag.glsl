// Paints, lenses and lettering of the signs along the streets. Paints have the numbers of src/world/roads/Signs.ts.
#include <mad_surface>
uniform sampler2D tLetters; // distance to the outline of letters and symbols: 0.5 on it, eight texels from 0 to 1
in vec3 vWorld;
in vec3 vNormal;
in vec2 vUv;
in float vFoot;
flat in ivec2 vPaint;
flat in vec4 vLit;
out vec4 outColor;

/** Share of the pixel that is inked. */
float ink(vec2 uv, vec2 dx, vec2 dy) {
  vec2 size = vec2(textureSize(tLetters, 0)), w = (abs(dx) + abs(dy)) * size;
  return saturate((textureGrad(tLetters, uv, dx, dy).r - 0.5) * 8.0 / max(max(w.x, w.y), 0.02) + 0.5);
}

/** A digit of seven bars in the unit square: distance to the nearest bar that is on. */
float digit(vec2 p, int n) {
  const int BARS[10] = int[10](63, 6, 91, 79, 102, 109, 125, 7, 127, 111);
  int b = BARS[clamp(n, 0, 9)];
  vec2 lie = vec2(max(abs(p.x - 0.5) - 0.38, 0.0), 0.0), up = vec2(0.0, max(abs(abs(p.y - 0.5) - 0.25) - 0.19, 0.0));
  bool high = p.y > 0.5;
  float d = 9.0;
  if ((b & 1) != 0) d = min(d, length(vec2(lie.x, p.y - 1.0)));
  if ((b & 64) != 0) d = min(d, length(vec2(lie.x, p.y - 0.5)));
  if ((b & 8) != 0) d = min(d, length(vec2(lie.x, p.y)));
  if ((b & (high ? 2 : 4)) != 0) d = min(d, length(vec2(p.x - 1.0, up.y)));
  if ((b & (high ? 32 : 16)) != 0) d = min(d, length(vec2(p.x, up.y)));
  return d;
}

/** A lamp in the dark burns out to a disc of its own colour, not to white: exposed light with a ceiling, as the neon has it. */
vec3 burning(vec3 c, float most) {
  c *= uExposure;
  float m = max(c.r, max(c.g, c.b)) + 1e-6;
  return c * (most * (1.0 - exp(-m / most)) / m) / uExposure;
}

void main() {
  const vec3 RED = vec3(4.2, 0.13, 0.05), AMBER = vec3(2.2, 0.72, 0.03), GREEN = vec3(0.05, 1.32, 0.38), ORANGE = vec3(2.9, 0.5, 0.04);
  vec2 dx = dFdx(vUv), dy = dFdy(vUv);
  float px = max(length(dx), length(dy));
  int paint = vPaint.x;
  Surface s;
  s.metal = 0.0; s.ao = 1.0; s.translucency = 0.0; s.height = vFoot; s.emissive = vec3(0.0); s.rough = 0.5;
  s.albedo = vec3(0.02);
  vec3 V = normalize(uCam - vWorld);
  s.normal = normalize(vNormal);
  if (dot(s.normal, V) < 0.0) s.normal = -s.normal; // hoods and plates are seen from both sides
  if (paint == 0) { s.albedo = vec3(0.012, 0.05, 0.034); s.rough = 0.36; }
  else if (paint == 1) { s.albedo = vec3(0.40, 0.41, 0.41) * (0.85 + 0.3 * vnoise(vWorld.xy * 9.0 + vWorld.z * 7.0)); s.metal = 0.4; s.rough = 0.52; }
  else if (paint == 3) { s.albedo = vec3(0.70, 0.40, 0.02); s.rough = 0.42; }
  else if (paint == 4) { s.albedo = mix(vec3(0.004, 0.125, 0.06), vec3(0.78), ink(vUv, dx, dy)); }
  else if (paint == 5) { s.albedo = mix(vec3(0.36, 0.012, 0.022), vec3(0.78), ink(vUv, dx, dy)); }
  else if (paint == 11) { s.albedo = mix(vec3(0.02), vec3(0.78), ink(vUv, dx, dy)); }
  else if (paint == 6) { s.albedo = vec3(0.42, 0.43, 0.44); s.metal = 0.5; s.rough = 0.45; }
  else if (paint == 9) {
    // A black plate with a yellow rim that throws headlights back.
    vec2 e = vec2(0.38, 0.73) - abs(vUv);
    s.albedo = mix(vec3(0.018), vec3(0.74, 0.50, 0.02), 1.0 - smoothstep(0.045 - px, 0.045 + px, min(e.x, e.y)));
  }
  else if (paint == 7) {
    vec2 q = vec2(vUv.x, fract(vUv.y) * 2.0 - 1.0);
    int lens = 2 - int(clamp(vUv.y, 0.0, 2.999));
    float glass = 1.0 - smoothstep(0.86 - px, 0.86 + px, length(q)), shape = glass;
    if (vPaint.y == 1) shape *= ink(vec2(11.0 + q.x, 7.0 - q.y) / vec2(16.0, 8.0), dx * vec2(0.0625, -0.25), dy * vec2(0.0625, -0.25));
    vec3 tint = lens == 0 ? RED : lens == 1 ? AMBER : GREEN;
    float lit = lens == 0 ? vLit.r : lens == 1 ? vLit.g : vLit.b;
    s.albedo = mix(vec3(0.018), vec3(0.012) + 0.03 * tint, glass);
    s.rough = mix(0.5, 0.2, glass);
    s.emissive = burning(tint * shape * lit * (lens == 1 ? 11.0 : 5.6) * powerAt(vWorld.xz), 2.9);
  }
  else if (paint == 8) {
    // On the left the hand or the walker, on the right the seconds that are left to reach the other side.
    int left = int(vLit.y + 0.5);
    float walk = vLit.x, hand = left > 0 ? step(fract(uTime), 0.5) : 1.0 - walk;
    vec2 q = vec2(0.17 + vUv.x * 1.22, 0.5 + (vUv.y - 0.5) * 1.06);
    float here = step(vUv.x, 0.51);
    vec2 scale = vec2(1.22, -1.06) * 2.0 / vec2(16.0, 8.0), to = vec2(q.x * 2.0, (1.0 - q.y) * 2.0);
    vec3 E = ORANGE * 4.0 * hand * here * ink((vec2(6.0, 6.0) + to) / vec2(16.0, 8.0), dx * scale, dy * scale);
    E += vec3(1.0) * 5.0 * walk * here * ink((vec2(8.0, 6.0) + to) / vec2(16.0, 8.0), dx * scale, dy * scale);
    if (left > 0) {
      vec2 d = (vUv - vec2(0.56, 0.24)) / vec2(0.145, 0.52);
      bool one = d.x > 1.3;
      if (one) d.x -= 1.48;
      int n = one ? left % 10 : left / 10;
      if (one || n > 0) E += ORANGE * 4.0 * (1.0 - smoothstep(0.1, 0.1 + 5.0 * px, digit(d, n)));
    }
    s.albedo = vec3(0.016);
    s.rough = 0.3;
    s.emissive = burning(E * powerAt(vWorld.xz), 3.0);
  }
  outColor = vec4(shadeSurface(s, vWorld), 1.0);
}
