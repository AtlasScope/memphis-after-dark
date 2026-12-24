#ifndef MAD_CLOUDS
#define MAD_CLOUDS
uniform sampler2D tCloudA;
uniform sampler2D tCloudB;
uniform vec3 uCloudMix; // x blend A to B, y exposure scale for A, z exposure scale for B
/** Exposed in-scattered light in rgb and transmittance in a. */
vec4 cloudLayer(vec3 d) {
  if (d.y <= 0.0) return vec4(0.0, 0.0, 0.0, 1.0);
  float el = asin(clamp(d.y, 0.0, 1.0)) / (0.5 * PI);
  vec2 uv = vec2(fract(atan(d.x, -d.z) / (2.0 * PI)), sqrt(el));
  // Explicit LOD: the azimuth wrap would otherwise break the implicit derivatives.
  vec4 a = textureLod(tCloudA, uv, 0.0), b = textureLod(tCloudB, uv, 0.0);
  a.rgb *= uCloudMix.y; b.rgb *= uCloudMix.z;
  return mix(a, b, uCloudMix.x);
}
#endif
