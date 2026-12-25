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
  // Sandbanks lie almost level: a hand's breadth of unevenness, or the grain of the map would draw their edges.
  float uneven = layer > 0.0 ? 0.3 * (vnoise(en * 0.009) - 0.5) + 0.16 * (vnoise(en * 0.031 + 7.0) - 0.5) : 0.0;
  return textureLod(tShore, vec3(uv, layer), 0.0).r * 25.0 - 8.0 + uneven;
}
/** How far the map has taken over from the ground in drawing the waterline, at a distance in metres. */
float mapRules(float dist) { return smoothstep(0.18, 0.34, dist * uPixel); }
/**
 * Whether the river shows at a place on its surface, for an eye `dist` away in direction V and `up` above it. At a grazing angle,
 * coarse ground that has given way to the river lies well in front of the water seen through it: there the look goes back a little.
 */
bool riverShows(vec2 en, vec3 V, float dist, float up, float apart) {
  float reached = uWaterLevel + 1.0 - apart;
  if (arrivalAt(en) <= reached) return true;
  if (apart <= 0.0) return false;
  return arrivalAt(en + vec2(V.x, -V.z) * min(1.6 * dist / max(up, 1.0), 260.0) * apart) <= reached;
}
#endif
