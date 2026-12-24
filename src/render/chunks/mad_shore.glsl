#ifndef MAD_SHORE
#define MAD_SHORE
// At what river stage each spot first gets wet, levees included. Metres above gauge zero, 17 for never.
precision highp sampler2DArray;
uniform sampler2DArray tShore; // layers: riverfront at 4 m, city at 20 m, surroundings at 40 m
uniform vec4 uShore;           // centre of the first layer (east, north), one over its width, maps ready
float arrivalAt(vec2 en) {
  vec2 uv = (en - uShore.xy) * uShore.z + 0.5;
  vec2 e = abs(uv - 0.5);
  float layer = 0.0;
  if (max(e.x, e.y) > 0.4995) {
    uv = en / 40960.0 + 0.5;
    e = abs(uv - 0.5);
    layer = 1.0;
    if (max(e.x, e.y) > 0.4995) { uv = en / 81920.0 + 0.5; layer = 2.0; }
  }
  return textureLod(tShore, vec3(uv, layer), 0.0).r * 25.0 - 8.0;
}
#endif
