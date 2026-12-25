#include <mad_common>
uniform vec4 uLens;
uniform float uBelong;
uniform vec3 uTone;
uniform float uNow; // counts the waves that run from the middle to the rim
in vec2 vAt;
flat in vec2 vPond;
out vec4 outColor;
void main() {
  float d = length(vAt);
  float px = max(fwidth(d), 1e-4); // share of the radius that one pixel covers
  float inside = 1.0 - smoothstep(1.0 - px, 1.0 + px, d);
  float rim = exp(-pow((d - 1.0) / max(1.2 * px, 0.006), 2.0));
  float t = fract(uNow + vPond.x);
  float wave = exp(-pow((d - t) / max(0.05, 1.5 * px), 2.0)) * (1.0 - t * t) * smoothstep(0.0, 0.15, t);
  vec3 c = uTone * (inside * (0.1 + 0.12 * d * d + 0.22 * wave) + 0.7 * rim) * vPond.y * uBelong * uLens.a;
  outColor = vec4(c, 0.0);
}
