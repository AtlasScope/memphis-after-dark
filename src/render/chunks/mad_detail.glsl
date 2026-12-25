#ifndef MAD_DETAIL
#define MAD_DETAIL
// Ground materials seen from close by. Codes come from pipeline/surface.py; 0 leaves the choice to the photo.
precision highp sampler2DArray;
uniform sampler2DArray tDetail; // slope RG, tone B (one half is neutral), height A
uniform highp sampler2D tGround; // material codes
uniform vec4 uGroundRect;        // minimum east and north, one over width and height; all zero without a map
const float DETAIL_METRES[12] = float[12](2.2, 3.0, 2.4, 3.2, 3.0, 3.2, 5.0, 3.0, 2.4, 3.0, 1.6, 1.2);

/** Material at a place, its borders frayed by a metre or so. */
int groundCode(vec2 en) {
  vec2 q = en + (vec2(vnoise(en * 0.9), vnoise(en * 0.9 + 31.0)) - 0.5) * 3.0;
  vec2 uv = (q - uGroundRect.xy) * uGroundRect.zw;
  if (uGroundRect.z <= 0.0 || any(lessThan(uv, vec2(0.0))) || any(greaterThanEqual(uv, vec2(1.0)))) return 0;
  ivec2 n = textureSize(tGround, 0);
  return int(texelFetch(tGround, ivec2(uv.x * float(n.x), (1.0 - uv.y) * float(n.y)), 0).r * 255.0 + 0.5);
}
const vec3 PAVING[5] = vec3[5](vec3(0.29, 0.29, 0.295), vec3(0.39, 0.385, 0.375), vec3(0.56, 0.545, 0.515), vec3(0.72, 0.715, 0.70), vec3(0.42, 0.355, 0.29));
/** Pulls a blurred aerial colour towards the nearest real paving, so that edges stay crisp however close one stands. */
vec3 pavingColour(vec3 c) {
  vec3 s = sqrt(max(c, 0.0)), sum = vec3(0.0);
  float total = 0.0, near = 9.0;
  for (int i = 0; i < 5; i++) {
    vec3 d = s - PAVING[i];
    float e = dot(d, d), w = exp(-e * 260.0);
    near = min(near, e);
    sum += PAVING[i] * w;
    total += w;
  }
  // Painted courts, brick and the like are far from every entry and keep their own colour.
  vec3 q = mix(s, sum / max(total, 1e-6), 0.62 * (1.0 - smoothstep(0.008, 0.028, near)));
  return q * q;
}
/** One material without visible repeats: two shifted copies, swapped where slow noise says so. */
vec4 detailLayer(int layer, vec2 en, vec2 dx, vec2 dy) {
  float k = 1.0 / DETAIL_METRES[layer];
  vec2 uv = en * k;
  if (layer == 9 || layer == 11) return textureGrad(tDetail, vec3(uv, layer), dx * k, dy * k);
#ifndef HIGH_SHADOWS
  // One copy has to do on small devices. The blotches as large as a quarter of it are taken out, or its repeats would show as rows of dots.
  return textureGrad(tDetail, vec3(uv, layer), dx * k, dy * k) - textureLod(tDetail, vec3(uv, layer), log2(float(textureSize(tDetail, 0).x)) - 3.0) + 0.5;
#else
  float l = vnoise(en * 0.21 + 5.0) * 8.0, i = floor(l), f = l - i;
  vec4 a = textureGrad(tDetail, vec3(uv + sin(vec2(3.0, 7.0) * i), layer), dx * k, dy * k);
  if (f < 0.2) return a;
  vec4 b = textureGrad(tDetail, vec3(uv + sin(vec2(3.0, 7.0) * (i + 1.0)), layer), dx * k, dy * k);
  return mix(a, b, smoothstep(0.2, 0.8, f - 0.25 * (a.a - b.a)));
#endif
}
#endif
