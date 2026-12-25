#ifndef TREE_LIT
#define TREE_LIT
// Light on leaves and twigs, from what the vertices worked out. The falls with height are those of mad_surface.
#ifndef MAD_LIGHTMAP
uniform vec3 uLampColor;
#endif
const vec3 TWIG = vec3(1.07, 0.98, 0.91);             // young wood is warmer than the bark
const vec3 SNOW = vec3(0.74, 0.76, 0.80);
const vec3 MISTLETOE = vec3(0.058, 0.077, 0.021);          // olive, paler than any holly
const vec3 GLOW = vec3(1.35, 1.20, 0.50);             // what passes through a leaf, against what it reflects
vec3 lampsOn(vec3 city, float h, float up) {
  float facing = mix(0.58, 1.0, saturate(up)) * mix(1.0, 0.35, saturate(-up));
  vec3 e = city.x * uLampColor * (facing * (1.0 - smoothstep(6.0, 13.0, h)) + 0.05 * exp(-h / 16.0) * mix(1.0, 1.5, saturate(-up)));
  e += city.y * uLampColor * vec3(1.0, 0.92, 0.8) * mix(1.0, 0.12, saturate(up)) * exp(-h / 85.0);
  return e + city.z * vec3(1.0, 0.78, 0.52) * (exp(-h / 4.5) + 0.05 * exp(-h / 18.0)) * mix(0.8, 1.0, saturate(up));
}
/** A round twig thinner than a pixel, averaged over the side that shows; c is the cosine between eye and light. */
float twigPhase(float c) { return 0.25 + 0.39 * c + 0.14 * c * c; }
#endif
