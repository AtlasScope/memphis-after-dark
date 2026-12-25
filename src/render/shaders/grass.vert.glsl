// Plants at the walker's feet: tufts in the lawn, meadow, weeds at the water and fallen leaves, on a grid that follows the
// viewer. Mown grass itself is the ground's own texture; at this size a card can only blur it.
#define MAD_NO_SHADE
#include <mad_surface>
#include <mad_vertex>
#include <mad_ortho>
#include <mad_detail>
#include <mad_shore>
uniform highp sampler2D tLand; // around the viewer, one texel for 2 m, wrapping round: height, share of land under crowns, paved squares
uniform vec4 uSeason;          // dormant grass, bare trees, autumn, fresh green
uniform vec2 uWind;
uniform float uFall;
uniform ivec4 uRings;          // side of the three square grids, in plants; w: 1 leaves out the fallen leaves
out vec4 vUv;                  // place in the card, leaves left, what it is: 0 plant, 1 leaf on the ground
out vec4 vThrough, vAdd;
out vec3 vE, vSun;
flat out vec4 vL;
flat out vec3 vColour;
const float SPACING[3] = float[3](0.21, 0.48, 1.05);

float landAt(vec2 xz) {
  vec2 p = xz * 0.5;
  ivec2 i = ivec2(floor(p));
  vec2 f = p - vec2(i);
  float a = texelFetch(tLand, i & 63, 0).r, b = texelFetch(tLand, (i + ivec2(1, 0)) & 63, 0).r;
  float c = texelFetch(tLand, (i + ivec2(0, 1)) & 63, 0).r, d = texelFetch(tLand, (i + 1) & 63, 0).r;
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

/** Streets, walks and car parks, to half a metre. */
bool pavedAt(vec2 xz) {
  vec2 p = xz * 0.5;
  ivec2 i = ivec2(floor(p)), f = ivec2(fract(p) * 4.0);
  return (int(texelFetch(tLand, i & 63, 0).b) >> (f.y * 4 + f.x) & 1) == 1;
}

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  int i = gl_InstanceID, ring = 0;
  for (; ring < 2 && i >= uRings[ring] * uRings[ring]; ring++) i -= uRings[ring] * uRings[ring];
  int side = uRings[ring];
  float space = SPACING[ring], reach = float(side) * space * 0.5;
  vec2 cell = floor(uBendCenter.xz / space) + vec2(i % side, i / side) - float(side / 2);
  vec2 seed = cell + float(ring) * 511.0;
  vec4 h = vec4(hash22(seed), hash22(seed + 77.7));
  vec2 xz = (cell + h.xy) * space, off = xz - uBendCenter.xz;
  float d = length(off);
  if (d > reach) return;
  // Leave out what is behind the viewer before anything costly.
  vec4 c0 = projectionMatrix * viewMatrix * vec4(xz.x, uCam.y - 1.6, xz.y, 1.0);
  if (d > 3.0 && (c0.w < 0.0 || abs(c0.x) > c0.w * 1.15 + 1.0)) return;

  vec2 en = vec2(xz.x, -xz.y);
  vec4 o = orthoGrad(en, vec2(0.35, 0.0), vec2(0.0, 0.35));
  float veg = o.a, y = landAt(xz);
  if (y < uWaterLevel + uFall + 0.05) return;
  int code = groundCode(en);
  if (code > 7 || code == 4 || pavedAt(xz)) return;
  float lawnNoise = fbm(en * 0.011) * 0.65 + fbm(en * 0.045 + 9.0) * 0.35;
  float woods = texelFetch(tLand, ivec2(floor(xz * 0.5)) & 63, 0).g;
  if (code < 3 && h.z < smoothstep(0.55, 0.8, woods)) code = 3;
  bool guess = code == 0; // no map here: a meadow is less likely than a rough lawn
  if (guess) code = lawnNoise > 0.52 ? 2 : 1;
  float wild = code == 2 ? 1.0 : 0.0, bank = 1.0 - smoothstep(2.0, 6.5, y - uWaterLevel - uFall);
  float clump = vnoise(en * 0.35 + 3.0), patchy = vnoise(en * 0.09 + 40.0);

  int card = 29;
  float tall = 0.0, wide = 0.0, chance = 1.0;
  vec3 base = o.rgb;
  bool leaf = false;
  // Weeds dry up one after the other through the autumn.
  float bare = max(max(uSeason.x, uSeason.y), uSeason.z > 0.0 ? smoothstep(h.y - 0.25, h.y + 0.25, uSeason.z * 0.85) : 0.0);
  float fallen = max(uSeason.y * 0.9, uSeason.z * 0.55) * (code == 3 ? 1.0 : 0.16 * smoothstep(0.45, 0.75, patchy) * smoothstep(0.14, 0.34, veg));
  if (uRings.w == 0 && ring < 2 && h.w < fallen) {
    leaf = true;
  } else if (code == 3 || wild > 0.5) {
    if (veg < 0.3) return;
    if (bank > h.z * 1.1) { card = 31; tall = mix(0.5, 1.7, h.w * clump); wide = 0.55; chance = 0.55 * smoothstep(0.35, 0.6, clump); }
    else if (code == 3) { // herbs, and here and there brush as high as a man and higher; without a roof of leaves it closes
      float shade = smoothstep(0.2, 0.6, woods);
      card = 31;
      tall = mix(0.25, 1.1, h.w * h.w) + 1.7 * smoothstep(0.84, 1.0, h.w);
      wide = 0.7;
      chance = mix(0.45, 0.13, shade) * smoothstep(mix(0.15, 0.42, shade), mix(0.45, 0.65, shade), clump);
    }
    else {
      card = 30;
      tall = mix(0.18, 0.85, clump * clump + 0.25 * h.w) * mix(0.7, 1.25, h.y) * (guess ? 0.55 : 1.0);
      wide = 0.8;
      chance = (guess ? 0.30 : 0.75) * smoothstep(0.25, 0.6, clump + 0.3 * patchy);
    }
  } else {
    // Wild onion, annual grass and clover stand out of the mown lawn in loose groups.
    if (veg < 0.42 || ring > 1) return;
    tall = mix(0.05, 0.13, h.w * h.w);
    wide = 1.5;
    chance = (ring == 0 ? 0.13 : 0.35) * smoothstep(0.4, 0.75, vnoise(en * 1.3 + 17.0) * 0.6 + clump * 0.4);
  }
  float edge = 1.0 - smoothstep(reach * 0.55, reach, d + 0.15 * reach * h.z);
  if (!leaf && h.x * 0.999 > chance) return;
  if (edge < 0.02) return;

  base = winterGrass(base, veg, lawnNoise, uSeason.x);
  base = mix(base, base * vec3(0.86, 1.10, 0.80), uSeason.w * veg);
  base *= mix(0.95, 1.45, h.z);
  if (card == 29) base = mix(base * 0.85, vec3(0.050, 0.082, 0.026), uSeason.x * 0.75); // green all winter
  if (card == 30) base = mix(base, vec3(0.27, 0.195, 0.108), uSeason.x * 0.6); // broomsedge
  if (card == 31) base = mix(vec3(0.062, 0.095, 0.034), mix(vec3(0.13, 0.098, 0.066), vec3(0.19, 0.145, 0.10), h.y), bare);

  vec2 corner = vec2((gl_VertexID & 1) == 0 ? 0.0 : 1.0, (gl_VertexID & 2) == 0 ? 0.0 : 1.0);
  vec3 w = vec3(xz.x, y, xz.y), view = uCam - w;
  float dist = length(view);
  view /= dist;
  vec3 nrm = vec3(0.0, 1.0, 0.0);
  if (leaf) {
    // A leaf lies almost flat, a little curled. Two in three are the narrow ones of the willow oak, 5 to 9 cm long.
    float a = h.x * 6.283, slim = fract(h.w * 61.7) < 0.66 ? 0.42 : 1.35;
    float size = mix(0.026, 0.046, h.z) * (ring == 0 ? 1.0 : 1.35) * smoothstep(0.0, 0.3, edge);
    nrm = normalize(vec3((h.yz - 0.5) * 0.9, 1.0).xzy);
    vec3 u = normalize(vec3(cos(a), 0.0, sin(a)) - nrm * dot(nrm, vec3(cos(a), 0.0, sin(a)))), v = cross(nrm, u);
    w += (u * (corner.x - 0.5) * 2.0 + v * (corner.y - 0.5) * slim) * size + vec3(0.0, 0.010 + size * 0.2, 0.0);
    base = mix(mix(vec3(0.20, 0.115, 0.055), vec3(0.10, 0.062, 0.036), h.y), vec3(0.33, 0.20, 0.05), uSeason.z * h.x * 0.8);
    vUv = vec4(corner, 1.0, 1.0 + floor(h.w * 40.0) * 0.1);
  } else {
    tall *= smoothstep(0.0, 0.35, edge);
    if (card == 31) tall *= smoothstep(0.5 + 0.9 * tall, 1.2 + 1.3 * tall, d); // brush parts before whoever walks through it
    vec3 away = normalize(vec3(-view.x, 0.0, -view.z) + 1e-4);
    // Seen from above a tuft leans away, so that it never shows its edge.
    vec3 axis = normalize(vec3((h.xy - 0.5) * 0.35, 1.0).xzy + away * smoothstep(0.35, 0.95, view.y) * 0.9);
    float v = length(uWind), gust = 0.5 + 0.8 * vnoise(xz * 0.11 - uWind * uTime * 0.11);
    float bend = min(v * 0.028, 0.5) * gust * (1.0 + 0.35 * sin(uTime * 4.1 + h.x * 20.0 + xz.x)) * (card == 29 ? 0.4 : 1.0);
    if (v > 0.1) axis = normalize(axis + vec3(uWind.x, 0.0, uWind.y) / v * bend * corner.y);
    vec3 across = normalize(cross(axis, view) + vec3(h.w - 0.5, 0.0, h.z - 0.5) * 0.7);
    w += across * (corner.x - 0.5) * tall * wide + axis * (corner.y - 0.05) * tall * 1.16 - vec3(0.0, 0.01, 0.0);
    nrm = normalize(vec3(0.0, 1.0, 0.0) + view * 0.35);
    vUv = vec4((float(card & 7) + mix(0.012, 0.988, h.z > 0.5 ? corner.x : 1.0 - corner.x)) / 8.0, (float(card >> 3) + mix(0.988, 0.012, corner.y)) / 4.0, card == 31 ? mix(1.0, 0.05 + 0.4 * h.w * h.w, bare) : 1.0, 0.0);
  }
  base *= mix(1.0, 0.62, uWet * 0.6);
  vColour = mix(base, vec3(0.75, 0.77, 0.80), uSnow * 0.8);
  vec3 lm = lightMapAt(xz);
  float on = powerAt(xz) * uExposure / PI, root = leaf ? 1.0 : mix(card == 31 ? 0.45 : ring == 0 ? 0.62 : 0.8, 1.0, corner.y);
  vec3 through = mix(vec3(1.0), vec3(0.95, 1.0, 0.62), woods * (1.0 - uSeason.y)); // daylight below a roof of leaves
  // What hides the sky is lit itself. The ground counts that too, and without it herbs would stand out black against it.
  vec3 day = 0.35 * skyIrradiance(vec3(0.0, 1.0, 0.0)) + uKeyColor * uCloudShadow * uExposure * (0.19 * length(uKeyDir.xz) + 0.25 * max(uKeyDir.y, 0.0));
  vE = (skyIrradiance(nrm) * lm.b + vec3(0.17, 0.165, 0.12) * day * (1.0 - lm.b)) / PI * root * through + burstsOn(w) * lm.b * root + (lm.r * uLampLevel * uLampColor + lm.g * uWarmLevel * vec3(1.0, 0.78, 0.52)) * on * mix(0.7, 1.0, root);
  vSun = uKeyColor.g > 0.0 ? uKeyColor * uCloudShadow * keyShadow(w + uKeyDir * 0.06, vec3(0.0, 1.0, 0.0)) * uExposure / PI * root : vec3(0.0);
  vL = vec4(uKeyDir, leaf ? max(dot(nrm, uKeyDir), 0.0) : mix(0.62, 1.0, max(uKeyDir.y, 0.0)) * 0.72 + 0.5 * pow(max(dot(-view, uKeyDir), 0.0), 3.0));
  // Over sixty metres the air hardly matters; the lens over one channel does.
  vThrough = vec4(1.0);
  vAdd = vec4(0.0, 0.0, 0.0, w.y);
  gl_Position = toClip(w);
}
