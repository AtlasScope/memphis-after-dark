#ifndef MAD_LIGHTMAP
#define MAD_LIGHTMAP
// What reaches the ground: street lamps, white lamps of car parks and yards, warm light from shopfronts, and how much of
// the sky it sees. Three nested squares with 2.5, 10 and 40 m per texel; the first two follow the camera.
// Usable in vertex shaders too.
#include <mad_sky>
uniform highp sampler2DArray tLight;     // share of 100, 250 and 100 lux; alpha = share of the sky seen in this season
uniform vec4 uLightRect;                 // fine square: east and north of its middle, half width, 1 when there is one
uniform vec4 uLightFarRect;              // middle square likewise; the last number is 2 more when the outer one is ready, and up to 0.4 more: the share of private lamps that are not LED yet
uniform vec3 uLampColor;
uniform float uLampLevel, uWarmLevel;    // klx for 1.0 of what lightMapAt returns

#ifdef texture2DLodEXT
#define LIGHT_TAP(p, metres, layer) textureGrad(tLight, vec3((p) / metres, layer), dx / metres, dy / metres)
#else
#define LIGHT_TAP(p, metres, layer) textureLod(tLight, vec3((p) / metres, layer), 0.0)
#endif

/** Set by the functions that read the map: 1 beside the interstates whose lamps are still sodium, 0 elsewhere. */
float lightSodium = 0.0;
/** Set by them as well: colour of the white lamps there. */
vec3 lightYard = vec3(0.93, 1.0, 0.98);

/** 1 where the owner of a car park or yard has not changed to LED yet. */
float yardAge(vec2 en) {
  float old = min(fract(uLightFarRect.w) * 2.5, 1.0);
  float edge = mix(0.66 * sqrt(old), 1.0 - 0.66 * sqrt(1.0 - old), smoothstep(0.35, 0.65, old)); // so that this share of the city lies below it
  float ramps = max(abs(en.x - 7900.0) / 1500.0, abs(en.y + 10300.0) / 2200.0); // those of the airport all have the same new lamps
  return old > 0.0 ? smoothstep(1.0, 1.1, ramps) * (1.0 - smoothstep(edge - 0.02, edge + 0.02, vnoise(en / 260.0 + 71.3))) : 0.0;
}

/** Colour of the lamps of a car park or yard. Every owner buys his own, so it changes from lot to lot, not from post to post: neutral or cool LED, and among the old ones greenish metal halide or sodium. */
vec3 yardColour(vec2 en) {
  float hue = vnoise(en / 170.0 + 13.1);
  return mix(mix(vec3(1.06, 0.99, 0.86), vec3(0.96, 1.0, 1.12), smoothstep(0.25, 0.75, hue)), mix(vec3(1.95, 0.82, 0.12), vec3(0.93, 1.04, 0.92), smoothstep(0.48, 0.54, hue)), yardAge(en));
}

bool beside(vec2 en, vec4 line) {
  vec2 b = line.zw - line.xy, c = en - line.xy;
  c -= b * saturate(dot(c, b) / dot(b, b));
  return dot(c, c) < 90000.0;
}

/** There the warm channel holds the light of these lamps. The stretches are AMBER in pipeline/lights.py. */
float sodiumAt(vec2 en) {
  return beside(en, vec4(-3000, 898, -50, 898)) || beside(en, vec4(6800, -7590, 8000, -7555)) || beside(en, vec4(8000, -7555, 9450, -7190))
    || beside(en, vec4(2800, -4900, 2830, -3700)) || beside(en, vec4(3790, 2950, 3900, 4300)) || beside(en, vec4(3400, 5180, 5300, 5250))
    || beside(en, vec4(19900, 3120, 20900, 3670)) || beside(en, vec4(11450, -7150, 12050, -7260)) ? 1.0 : 0.0;
}

/** Share shown of the middle square at a place, 0 beyond it. */
float middleSquare(vec2 en) {
  vec2 a = abs(en - uLightFarRect.xy);
  return floor(mod(uLightFarRect.w, 2.0)) * (1.0 - smoothstep(uLightFarRect.z * 0.8, uLightFarRect.z, max(a.x, a.y)));
}

/** The map as it is stored: street lamps, white lamps and warm light as shares of 100, 250 and 100 lux, sky view. */
vec4 lightTexel(vec2 xz) {
  vec2 en = vec2(xz.x, -xz.y);
#ifdef texture2DLodEXT
  vec2 dx = dFdx(en), dy = dFdy(en);
#endif
  vec2 a = abs(en - uLightRect.xy);
  float fine = uLightRect.w * (1.0 - smoothstep(uLightRect.z * 0.8, uLightRect.z, max(a.x, a.y)));
  vec4 m = vec4(0.0, 0.0, 0.0, 1.0);
  if (fine < 1.0) {
    float middle = middleSquare(en);
    a = abs(en);
    if (middle < 1.0 && uLightFarRect.w > 1.5 && max(a.x, a.y) < 20480.0) {
      m = LIGHT_TAP(en, 40960.0, 2.0);
      m.rgb *= 0.55; // the rest is drawn as pools under the lamp sprites, so that distant streets stay strings of dots
    }
    if (middle > 0.0) m = mix(m, LIGHT_TAP(en, 10240.0, 1.0), middle);
  }
  if (fine > 0.0) m = mix(m, LIGHT_TAP(en, 2560.0, 0.0), fine);
  lightSodium = m.b > 0.002 ? sodiumAt(en) : 0.0;
  if (m.g > 0.0004 && uLampLevel > 0.0) lightYard = yardColour(en);
  return m;
}

/** Street and white lamps together (1.0 = 30 lux), warm frontage (1.0 = 50 lux) and sky view at a ground position. */
vec3 lightMapAt(vec2 xz) {
  vec4 m = lightTexel(xz);
  return vec3(m.r * 3.3333 + m.g * 8.3333 + m.b * lightSodium * 3.3333, m.b * (1.0 - lightSodium) * 2.0, m.a);
}

/** Colour and strength of all lamps for the texel of the map read last, klx on level ground. */
vec3 lampLight(vec4 m) { return (m.r * 3.3333 * uLampColor + m.g * 8.3333 * lightYard + m.b * 3.3333 * lightSodium * vec3(1.34, 0.74, 0.2)) * uLampLevel; }

/** Warm light of shopfronts and signs for the texel read last, klx in front of them. */
float warmLight(vec4 m) { return m.b * (1.0 - lightSodium) * 2.0 * uWarmLevel; }

/** Share of an evenly bright sky that a point on the ground sees between buildings and trees. */
float skyViewAt(vec2 xz) { return lightTexel(xz).a; }

/** The same for a point some metres up: walls and crowns around it sink away as it rises. */
float skyViewAt(float ground, float height) {
  float up = 1.0 - exp(-height * height / (400.0 + 1600.0 * ground * ground));
  return mix(ground, 1.0, up);
}

/** Light of the surrounding block, as a texel of the map: for what bounces up onto walls and into crowns. */
vec4 lightAround(vec2 xz) {
  vec2 en = vec2(xz.x, -xz.y);
  vec2 a = abs(en);
  vec4 m = vec4(0.0, 0.0, 0.0, 1.0);
  if (middleSquare(en) > 0.5) m = textureLod(tLight, vec3(en / 10240.0, 1.0), 3.0);
  else if (uLightFarRect.w > 1.5 && max(a.x, a.y) < 20480.0) m = textureLod(tLight, vec3(en / 40960.0, 2.0), 1.0);
  lightSodium = m.b > 0.002 ? sodiumAt(en) : 0.0;
  if (m.g > 0.0004 && uLampLevel > 0.0) lightYard = yardColour(en);
  return m;
}
#define MAD_LAMPS_AROUND
/** Street light averaged over the surrounding block, for what bounces up onto walls. */
float lampsAround(vec2 xz) { vec4 m = lightAround(xz); return m.r * 3.3333 + m.g * 8.3333 + m.b * lightSodium * 3.3333; }
#endif
