#ifndef MAD_CLOUDSHAPE
#define MAD_CLOUDSHAPE
// Where the low clouds are: shared by the sky and by the shadows they throw on the ground. Lengths in km.
#include <mad_common>
precision highp sampler3D;
uniform sampler3D tNoise;
uniform sampler2D tCloudMap; // see cloudmap.frag.glsl
uniform vec4 uCloud;   // x share of the sky with low cloud in it, y base km, z thickness km, w density
uniform vec4 uCloud2;  // x cirrus 0..1, y softness (0 cumulus .. 1 stratus), z length of a cloud km, w seed
uniform vec2 uAlto;    // the layer of small puffs in between: x cover 0..1, y height km
uniform vec4 uDrift;   // how far the wind has carried the clouds, km: xy the low ones, zw the high ones
uniform float uTurmoil; // 0 an even layer .. 1 a thunderstorm: deep cells beside thin cloud, and a torn base that sags
const float THICK = 42.0; // extinction of a cloud at full density, 1/km

float remap01(float x, float a, float b) { return saturate((x - a) / (b - a)); }

vec4 cloudMap(vec2 q) { return texture(tCloudMap, (q / uCloud2.z + uCloud2.w * 7.13) / 32.0); }
/** How far inside a cloud a place is, 0 at its rim .. 1. */
float coverage(vec4 m) {
  float z = (m.r - 0.5) * 6.0;
  z = mix(z, 1.4 + 0.45 * z, uCloud2.y * 0.6);
  float cover = clamp(uCloud.x, 0.01, 0.99);
  // The deviation that so much of the sky exceeds, less what the lumps eat away at the rim.
  float rim = 0.588 * log((1.0 - cover) / cover) - 1.0;
  return smoothstep(rim, rim + 1.6, z);
}
/** Where a storm is deep, 0 thin cloud .. 1 the heart of a cell. q includes the drift. Rain falls below the hearts. */
float cellAt(vec4 m) { return smoothstep(0.38, 0.62, m.b); }
/** A thunderstorm has an edge: beyond it the horizon stays bright under the dark base. p without the drift. */
float stormReach(vec2 p) {
  float d = length(p);
  float edge = 13.0 + 24.0 * fbm(p / max(d, 1.0) * 1.7 + uCloud2.w) + 9.0 * (fbm(p * 0.21 + 5.0) - 0.45);
  return 1.0 - smoothstep(0.5, 1.0, uTurmoil) * smoothstep(edge, edge + 26.0, d);
}
/** detail: 0 the bulk of the clouds, 1 with their billows, 2 down to the wisps. */
float cloudDensity(vec3 p, float hn, int detail) {
  vec2 q = p.xz + uDrift.xy;
  vec4 m = cloudMap(q + vec2(hn * 0.35, 0.0));
  float cov = coverage(m);
  float reach = uTurmoil > 0.0 ? stormReach(p.xz) : 1.0;
  cov *= reach;
  if (cov < 0.02) return 0.0;
  float heavy = 1.0, base = 0.0;
  if (uTurmoil > 0.0) {
    float cell = cellAt(m);
    heavy = mix(1.0, 0.32 + 1.6 * cell, uTurmoil);
    base = uTurmoil * max(0.0, 0.17 - 0.13 * cell - 0.30 * (fbm(q * 0.75 + 17.0) - 0.40));
  }
  // Small clouds stay shallow and wide ones tower, no two alike.
  float tall = mix((0.16 + 0.84 * smoothstep(0.25, 1.0, cov)) * (0.35 + 0.65 * smoothstep(0.25, 0.75, m.a)), 0.35 + 0.65 * reach, max(uCloud2.y, uTurmoil));
  float h = hn / tall;
  if (h >= 1.0) return 0.0;
  float prof = mix(remap01(h, base, base + 0.09) * (1.0 - h * h), remap01(hn, base, base + 0.15) * remap01(hn, 1.0, 0.6), uCloud2.y);
  // The lumps follow the size of the clouds.
  vec3 s = vec3(q.x, p.y * 1.3, q.y) * clamp(0.5 / uCloud.z, 0.2, 0.55);
  vec4 n = texture(tNoise, s);
  float shape = n.r * 0.62 + n.g * 0.26 + n.b * 0.12;
  float d = saturate((shape * prof - (1.0 - cov * 0.82)) / max(cov * 0.82, 0.05));
  if (detail > 0 && d > 0.0) {
    vec4 e = texture(tNoise, s * 2.7 + 0.17);
    float er = e.g * 0.55 + e.b * 0.45;
    if (detail > 1) er = er * 0.65 + texture(tNoise, s * 7.9 + 0.37).g * 0.35;
    er = mix(1.0 - er, er, smoothstep(0.0, 0.25, h)); // wisps under the base, billows above
    d = saturate((d - (1.0 - er) * mix(0.72, 0.40, max(uCloud2.y, uTurmoil)) * (1.0 - d)) / 0.88);
  }
  return d * uCloud.w * heavy;
}
#endif
