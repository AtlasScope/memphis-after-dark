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
/** rgb albedo, a vegetation amount. `en` is east, north in metres. */
vec4 orthoGrad(vec2 en, vec2 dx, vec2 dy) {
  ivec2 c = ivec2(floor((en - ORTHO_MIN) * (512.0 / ORTHO_SIZE)));
  if (any(lessThan(c, ivec2(0))) || any(greaterThan(c, ivec2(511)))) return vec4(0.09, 0.10, 0.06, 0.6);
  vec4 e = floor(texelFetch(tOrthoIndex, c, 0) * 255.0 + 0.5);
  if (e.r > 254.5) return vec4(0.09, 0.10, 0.06, 0.6);
  float level = mod(e.g, 16.0), under = floor(e.g / 16.0);
  vec4 a = orthoLayer(en, e.r, level, dx, dy);
  if (e.a < 254.5) a = mix(orthoLayer(en, e.b, under, dx, dy), a, e.a / 255.0);
  return a;
}
#ifndef MAD_NO_SHADE // vertex shaders have no derivatives
vec4 orthoAt(vec2 en) { return orthoGrad(en, dFdx(en), dFdy(en)); }
#endif
#endif
