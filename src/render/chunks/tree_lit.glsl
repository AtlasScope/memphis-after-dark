#ifndef TREE_LIT
#define TREE_LIT
// Light on leaves and twigs, from what the vertices worked out. The falls with height are those of mad_surface.
#ifndef MAD_LIGHTMAP
uniform vec3 uLampColor;
#endif
const vec3 TWIG = vec3(0.76, 0.60, 0.50);             // young wood is darker and browner than the bark
const vec3 SNOW = vec3(0.74, 0.76, 0.80);
const vec3 MISTLETOE = vec3(0.058, 0.077, 0.021);          // olive, paler than any holly
const vec3 GLOW = vec3(1.12, 1.25, 0.42);             // what passes through a leaf, against what it reflects
/** Thin leaves let the sun through, the thick ones of evergreens hardly. */
float sheer(vec3 leaf) { return mix(0.15, 1.0, smoothstep(0.06, 0.105, leaf.g)); }
const vec3 HANDED = 0.09 * vec3(1.0, 1.12, 0.6);      // sunlight that leaves pass on to each other, on the shady side
vec3 lampsOn(vec3 city, float h, float up) {
  float facing = mix(0.58, 1.0, saturate(up)) * mix(1.0, 0.35, saturate(-up));
  vec3 e = city.x * uLampColor * (facing * (1.0 - smoothstep(6.0, 13.0, h)) + 0.05 * exp(-h / 16.0) * mix(1.0, 1.5, saturate(-up)));
  e += city.y * uLampColor * vec3(1.0, 0.92, 0.8) * mix(1.0, 0.12, saturate(up)) * exp(-h / 85.0);
  return e + city.z * vec3(1.0, 0.78, 0.52) * (exp(-h / 4.5) + 0.05 * exp(-h / 18.0)) * mix(0.8, 1.0, saturate(up));
}
#ifdef LAYERED
/**
 * Two random numbers for each spot of a spray about as large as a pixel, and in z the mip level. The pattern is fixed to the
 * spray (`at`: place in texels) and passes smoothly from one size to the next, so that it neither swims nor jumps.
 */
vec3 grains(vec2 at, float seed) {
  vec2 gx = dFdx(at), gy = dFdy(at);
  float lod = 0.5 * log2(max(dot(gx, gx), dot(gy, gy))), l = max(lod, 0.0), k = floor(l);
  vec2 a = hash22(floor(at * exp2(-k)) + seed * 97.0), b = hash22(floor(at * exp2(-k - 1.0)) + seed * 57.0);
  return vec3(mix(a, b, l - k), lod);
}
/**
 * Coverage for the samples of a pixel. Where thin layers overlap each has to take its own share of them, or a pine stays
 * see-through however dense it is.
 */
float layered(float a, vec3 grain) {
  float t = mix(0.5, 0.06 + 0.92 * grain.x, smoothstep(-0.5, 0.8, grain.z));
  return clamp((min(a, 0.97) - t) * 2.5 + 0.5, 0.0, 1.0);
}
#endif
/** A round twig thinner than a pixel, averaged over the side that shows; c is the cosine between eye and light. */
float twigPhase(float c) { return 0.25 + 0.39 * c + 0.14 * c * c; }
#endif
