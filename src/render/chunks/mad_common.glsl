#ifndef MAD_COMMON
#define MAD_COMMON
#define PI 3.14159265359
#define saturate(x) clamp(x, 0.0, 1.0)

uniform float uTime;          // simulation seconds (wrapped), drives motion
uniform vec3 uCam;            // camera position, world metres
uniform float uExposure;      // pre-exposure: every material writes exposed radiance
uniform float uWaterLevel;    // river surface height, metres above gauge zero

float hash11(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec2 hash22(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }
vec3 hash32(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yxz + 33.33); return fract((p3.xxy + p3.yzz) * p3.zyx); }
float hash13(vec3 p3) { p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }

float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
  float a = 0.5, s = 0.0;
  for (int i = 0; i < 4; i++) { s += a * vnoise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + 17.3; a *= 0.5; }
  return s;
}
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
/** A square. pow() of a negative number is undefined, and many graphics cards answer with something that is not a number. */
float squared(float x) { return x * x; }
vec3 srgbToLinear(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
/** Approximate linear sRGB of a black body, luminance normalised, 1500-12000 K. */
vec3 blackbody(float k) {
  float t = k / 100.0;
  vec3 c;
  c.r = t <= 66.0 ? 1.0 : saturate(1.292936 * pow(t - 60.0, -0.1332047592));
  c.g = t <= 66.0 ? saturate(0.390081579 * log(t) - 0.631841444) : saturate(1.129890861 * pow(t - 60.0, -0.0755148492));
  c.b = t >= 66.0 ? 1.0 : t <= 19.0 ? 0.0 : saturate(0.543206789 * log(t - 10.0) - 1.196254089);
  c = srgbToLinear(c);
  return c / max(luma(c), 1e-3);
}
#endif
