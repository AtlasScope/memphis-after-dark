#include <mad_common>
in vec2 vUv;
in vec3 vHead;
in vec3 vTrail;
in float vBorn;
flat in vec4 vSpark;
out vec4 outColor;

// The tone curve pulls strong colours towards white. This is what it takes away, given back beforehand.
const mat3 PURE = mat3(1.115, -0.371, -0.166, -1.027, 0.553, -0.255, -0.087, -0.182, 0.421);
/** Much brighter than film can hold, a star burns out in its middle and keeps its colour around it. */
vec3 held(vec3 e) {
  const float CAP = 9.0;
  float m = max(e.r, max(e.g, e.b)) + 1e-6;
  vec3 c = mix(CAP * (1.0 - exp(-e / CAP)), e / m * CAP * (1.0 - exp(-m / CAP)), 0.86);
  return c + 0.35 * (PURE * c);
}

void main() {
  float x = vUv.x, y = vUv.y;
  vec3 e;
  if (vSpark.z > 1.5) e = vHead * step(abs(y), 0.62);
  else if (vSpark.z > 0.5) {
    vec2 q = vUv * 2.5, cell = floor(q);
    float slot = floor(vSpark.w * 24.0);
    vec3 h = hash32(cell + vec2(slot * 7.0 + vSpark.y, slot * 3.0));
    vec2 d = q - cell - 0.25 - 0.5 * h.xy;
    e = vHead * exp(-dot(d, d) * 46.0) * step(0.66, h.z) * (1.0 - smoothstep(0.7, 1.0, dot(vUv, vUv)));
  } else {
    float edge = 1.0 - smoothstep(0.62, 1.0, abs(x));
    float trail = exp(-2.4 * x * x) * smoothstep(-0.3, 0.5, y);
    if (vSpark.x > 0.05) {
      // Glowing dust: grains of different brightness that come and go while they cool, never finer than two pixels
      float fine = 56.0 * exp2(-ceil(max(log2(fwidth(vBorn) * 112.0 + 1e-6), 0.0)));
      vec2 cell = vec2(floor(vBorn * fine), floor(x * 1.5 + 0.75) + vSpark.y);
      float r = hash12(cell), t = floor(vSpark.w * 15.0 + r * 9.0);
      float grain = 0.22 + 2.6 * pow(r, 2.5) * (0.35 + 1.3 * step(0.45, hash12(cell + t * 5.3)));
      trail *= mix(1.0, grain, vSpark.x);
    }
    e = (vHead * exp(-2.6 * (x * x + y * y)) + vTrail * trail) * edge;
  }
  outColor = vec4(held(e), 0.0);
}
