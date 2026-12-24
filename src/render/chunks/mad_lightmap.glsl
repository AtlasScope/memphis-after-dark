#ifndef MAD_LIGHTMAP
#define MAD_LIGHTMAP
// Street light on the ground, usable in vertex shaders too.
#include <mad_sky>
uniform sampler2D tLight, tLightFar;     // R street lamps, G warm frontage, B sky visibility (square-root encoded)
uniform vec4 uLightRect, uLightFarRect;  // minE, minN, 1/width, 1/height
uniform vec3 uLampColor;
uniform float uLampLevel, uWarmLevel;

/** Street lamp, warm frontage and sky visibility at a ground position. */
vec3 lightMapAt(vec2 xz) {
  vec2 en = vec2(xz.x, -xz.y);
  vec2 uv = (en - uLightRect.xy) * uLightRect.zw;
  vec2 e = abs(uv - 0.5);
  vec3 m;
  if (max(e.x, e.y) < 0.5) m = texture(tLight, uv).rgb;
  else {
    uv = (en - uLightFarRect.xy) * uLightFarRect.zw;
    e = abs(uv - 0.5);
    m = max(e.x, e.y) < 0.5 ? texture(tLightFar, uv).rgb : vec3(0.0, 0.0, 1.0);
  }
  return vec3(m.rg * m.rg, m.b);
}
#endif
