#include <mad_lightmap>
in vec3 vAt;
in float vRadius;
uniform vec3 uFall;     // velocity, m/s
uniform float uRain, uPixel, uFloor;
out vec4 outColor;
/** One layer of strands: x metres around, y metres up. Every strand lives in its own cell. */
float strands(vec2 p, float w, float len, float seed) {
  float c = floor(p.x / w), y = p.y / len + hash12(vec2(c, seed)) * 23.0;
  float h = hash12(vec2(c + seed * 7.0, floor(y)));
  // Never thinner than a pixel: a strand that would be is drawn fainter instead.
  float thin = 0.005 / w, seen = max(thin, 0.7 * uPixel * vRadius / w);
  float x = (fract(p.x / w) - 0.5 - (h - 0.5) * 0.8) / seen, v = fract(y);
  return step(1.0 - 0.75 * uRain, h) * exp(-x * x) * thin / seen * smoothstep(0.0, 0.3, v) * (1.0 - smoothstep(0.45, 1.0, v)) * (0.35 + 0.65 * hash12(vec2(floor(y), c)));
}
void main() {
  float around = atan(vAt.x, -vAt.z) * vRadius;
  // The wind leans the strands away from it: across the line of sight they slant, along it they only shorten.
  vec2 side = normalize(vec2(-vAt.z, vAt.x));
  float lean = dot(uFall.xz, side) / uFall.y;
  vec2 p = vec2(around - vAt.y * lean, vAt.y - uFall.y * uTime);
  float s = strands(p, 0.0075 * vRadius, 0.30 + 0.009 * vRadius, vRadius) + strands(p + 3.7, 0.0091 * vRadius, 0.42 + 0.009 * vRadius, vRadius + 5.0);
  s *= 1.0 - smoothstep(0.3, 1.0, abs(vAt.y) / (vRadius * 1.9));
  vec3 at = uCam + vAt;
  vec3 lm = lightMapAt(at.xz);
  // Drops show the sky and the dark ground at once; street lamps light them from their own height down.
  float below = exp(-max(at.y - uFloor - 7.0, 0.0) / 4.0);
  vec3 E = 0.7 * skyIrradiance(vec3(0.0, 1.0, 0.0)) + 0.16 * below * (lm.r * uLampLevel * uLampColor * 2.0 + lm.g * uWarmLevel) * uExposure * powerAt(at.xz);
  outColor = vec4(E / PI, min(s, 1.0) * 0.40);
}
