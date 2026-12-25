#ifndef MAD_CLOUDS
#define MAD_CLOUDS
uniform sampler2D tCloudA;
uniform sampler2D tCloudB;
uniform vec3 uCloudMix; // x blend A to B, y exposure scale for A, z exposure scale for B
uniform vec2 uCloudDip; // how far below level each dome reaches, radians
/** Exposed in-scattered light in rgb and transmittance in a. */
vec4 cloudLayer(vec3 d) {
  float el = asin(clamp(d.y, -1.0, 1.0)), az = fract(atan(d.x, -d.z) / (2.0 * PI));
  if (el <= -min(uCloudDip.x, uCloudDip.y)) return vec4(0.0, 0.0, 0.0, 1.0);
  vec2 v = sqrt((el + uCloudDip) / (0.5 * PI + uCloudDip));
  // Explicit LOD: the azimuth wrap would otherwise break the implicit derivatives.
  vec4 a, b;
  float low = 1.0 - smoothstep(0.10, 0.24, el);
  if (low > 0.0) {
    // Low in the sky a ray meets few of its steps, which leaves grain. Two looks a texel apart take it out again.
    vec2 o = 0.75 * low / vec2(textureSize(tCloudA, 0));
    a = 0.5 * (textureLod(tCloudA, vec2(az, v.x) + o, 0.0) + textureLod(tCloudA, vec2(az, v.x) - o, 0.0));
    b = 0.5 * (textureLod(tCloudB, vec2(az, v.y) + o, 0.0) + textureLod(tCloudB, vec2(az, v.y) - o, 0.0));
  } else {
    a = textureLod(tCloudA, vec2(az, v.x), 0.0);
    b = textureLod(tCloudB, vec2(az, v.y), 0.0);
  }
  a.rgb *= uCloudMix.y; b.rgb *= uCloudMix.z;
  return mix(a, b, uCloudMix.x);
}
#endif
