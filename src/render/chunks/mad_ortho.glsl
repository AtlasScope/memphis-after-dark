#ifndef MAD_ORTHO
#define MAD_ORTHO
// Aerial colour for any place on the map. See Ortho.ts for how the layers are filled.
precision highp sampler2DArray;
uniform sampler2DArray tOrtho;
uniform highp sampler2D tOrthoIndex;
const float ORTHO_MIN = -40960.0;
const float ORTHO_SIZE = 81920.0;

vec4 orthoLayer(vec2 en, float layer, float level, vec2 dx, vec2 dy) {
  float s = exp2(level) / ORTHO_SIZE;
  vec2 f = fract((en - ORTHO_MIN) * s);
  vec2 uv = (vec2(f.x, 1.0 - f.y) * 504.0 + 4.0) / 512.0;
  float g = s * 504.0 / 512.0;
  return textureGrad(tOrtho, vec3(uv, layer), vec2(dx.x, -dx.y) * g, vec2(dy.x, -dy.y) * g);
}
/** rgb albedo, a vegetation amount. `en` is east, north in metres. Beyond its edge the map goes on as its own mirror image, see farLand.ts. */
vec4 orthoGrad(vec2 en, vec2 dx, vec2 dy) {
  if (max(abs(en.x), abs(en.y)) >= -ORTHO_MIN) en = clamp(-ORTHO_MIN - abs(mod(en - ORTHO_MIN, 2.0 * ORTHO_SIZE) - ORTHO_SIZE), ORTHO_MIN + 1.0, -ORTHO_MIN - 1.0);
  ivec2 c = ivec2(floor((en - ORTHO_MIN) * (512.0 / ORTHO_SIZE)));
  if (any(lessThan(c, ivec2(0))) || any(greaterThan(c, ivec2(511)))) return vec4(0.09, 0.10, 0.06, 0.6);
  vec4 e = floor(texelFetch(tOrthoIndex, c, 0) * 255.0 + 0.5);
  if (e.r > 254.5) return vec4(0.09, 0.10, 0.06, 0.6);
  float level = mod(e.g, 16.0), under = floor(e.g / 16.0);
  vec4 a = orthoLayer(en, e.r, level, dx, dy);
  if (e.a < 254.5) a = mix(orthoLayer(en, e.b, under, dx, dy), a, e.a / 255.0);
  // The picture was taken through miles of air, which turned its greens towards teal.
  a.b = mix(a.b, min(a.b, a.g * 0.5), smoothstep(0.35, 0.75, a.a));
  return a;
}
/**
 * Ground under trees. Crowns in the June picture are far darker than lawns. Under bare trees that ground is brown with fallen
 * leaves, which far away the branches hide, and in summer whoever stands below them sees thin grass, not the tops of the
 * crowns. `o` is the picture, `bare` how far the trees have lost their leaves; a = how surely a crown stood there.
 */
vec4 underTrees(vec3 albedo, vec4 o, float bare, float dist) {
  float l = dot(o.rgb, vec3(0.2126, 0.7152, 0.0722));
  float crown = smoothstep(0.12, 0.5, o.a) * (1.0 - smoothstep(0.045, 0.080, l));
  // Close by it is the ground itself, far away the whole bare wood: twigs, shade and leaves together, as Sentinel-2 saw it on
  // 30 December 2025.
  vec3 litter = mix(vec3(0.130, 0.088, 0.053), vec3(0.056, 0.042, 0.033), smoothstep(250.0, 1400.0, dist)) * mix(0.72, 1.1, clamp(l / 0.06, 0.0, 1.0));
  vec3 thin = mix(albedo, vec3(0.098, 0.104, 0.053), 0.6 - 0.6 * smoothstep(50.0, 200.0, dist));
  return vec4(mix(albedo, mix(thin, litter, bare * 0.95), crown), crown);
}
/**
 * Lawns in winter. Bermuda grass goes tan after the first frost; fescue and weeds stay green. `lawn` is a noise around 0.47 that
 * says which grows where. The satellite finds every shade between the two, half of the grass lying past the middle.
 */
vec3 winterGrass(vec3 albedo, float veg, float lawn, float dormant) {
  float l = dot(albedo, vec3(0.2126, 0.7152, 0.0722));
  return mix(albedo, vec3(1.42, 1.12, 0.72) * mix(l, 0.105, 0.55), dormant * veg * 0.9 * smoothstep(0.34, 0.60, lawn));
}
#ifndef MAD_NO_SHADE // vertex shaders have no derivatives
vec4 orthoAt(vec2 en) { return orthoGrad(en, dFdx(en), dFdy(en)); }
#endif
#endif
