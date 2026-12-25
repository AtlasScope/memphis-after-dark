// Facades and roofs. Every vertex brings the facts of its building along (see recordOf in buildings.mesh.ts); storeys,
// windows, doors, shopfronts, bricks and boards are worked out here, and so are the lamps people leave on at night.
#include <mad_surface>
#include <mad_ortho>
#include <mad_facade>
uniform vec4 uSeason;
#ifdef CLOSE
uniform float uReach; // where the close-up set ends
#endif
in vec3 vWorld;
in float vAlong;
in float vAo;
flat in vec3 vNormal;
flat in int vMat;
flat in uvec4 vA, vB, vC, vW;
out vec4 outColor;

// Mat, Win, Shop, Style, Role and Door of the worker's code.
const int WALL = 0, FLAT = 1, PITCHED = 2, TRIM = 3, SOFFIT = 4, CONCRETE = 5, MACHINE = 6, PLAIN = 7, ACCENT = 8, IRON = 9, GLASS = 10, PORCH = 11, COPING = 12, RAIL = 13, CANOPY = 14, GRATE = 15, BARS = 16;
const int SHOP_SAME = 0, SHOP_OLD = 1, SHOP_PLATE = 2, SHOP_LOBBY = 3, SHOP_DOORS = 4, SHOP_BOX = 5, SHOP_DOCK = 6, SHOP_RAMP = 7;
const int SILLS = 1, LINTELS = 2, CORNICE = 4, QUOINS = 8, ARCHES = 16, SHUTTERS = 32, FLOOD = 64, PIERS = 128;
const int INNER = 0, FRONT = 1, STREET = 2, YARD = 3, ALLEY = 4, PARTY = 5;
const int GARAGE_LEFT = 16, GARAGE_RIGHT = 32, UNDER_PORCH = 64, UPPER = 128;
const int NO_DOOR = 0, HOUSE_DOOR = 1, GLASS_DOOR = 2, SERVICE_DOOR = 3, RECESSED_DOOR = 4, GABLE = 5;
const int BRICK = 0, PAINTED = 1, SIDING = 2, STUCCO = 3, STONE = 4, PRECAST = 5, TILTUP = 6, METAL = 7, SHEER = 8, BLOCK = 9, TERRACOTTA = 10, PANEL = 11, BOARDS = 12, RUBBLE = 13;
const int SHINGLE = 0, MEMBRANE = 1, GRAVEL = 2, SEAM = 3, CORRUGATED = 4, TILE = 5, PARKDECK = 6;
const int K_SHOTGUN = 1, K_BUNGALOW = 2, K_FOUR = 3, K_TUDOR = 4, K_RANCH = 5, K_SUBURB = 6, K_TRAILER = 8, K_SHED = 9, K_LOFT = 10, K_PARKING = 15, K_GARDEN = 17, K_NEW = 18, K_CHURCH = 19, K_BOX = 20,
  K_STRIP = 21, K_TILTUP = 22, K_METAL = 23, K_FACTORY = 24, K_SCHOOL = 25, K_VILLA = 31;
const int VACANT = 11; // use: nobody there to switch a light on
const float ABOVE_ROOFS = 52.0; // height at which shadeSurface takes the sky for open, metres

float lo(uint v) { return float(v & 65535u); }
float hi(uint v) { return float(v >> 16); }
float b0(uint v) { return float(v & 255u); }
float b1(uint v) { return float((v >> 8) & 255u); }
float b2(uint v) { return float((v >> 16) & 255u); }
float b3(uint v) { return float(v >> 24); }
vec3 colour(uint v) { return srgbToLinear(vec3(b0(v), b1(v), b2(v)) / 255.0); }

int gKind, gStyle;
float gSeed, gBase, gNear; // gNear: 1 where the pattern of the wall can be seen
vec2 gBend;                // slope of the surface to the right and upwards: joints, ribs, laps
bool gHouse;
float dice(float k) { return hash12(vec2(gSeed * 173.3 + k * 7.31, k * 3.7 + gSeed * 11.0)); }

/** Clouds of dirt, stain and rust; small devices get two octaves of them instead of four. */
float cloudy(vec2 p) {
#ifdef HIGH_SHADOWS
  return fbm(p);
#else
  return 0.09 + 0.5 * vnoise(p) + 0.25 * vnoise(p * 2.0 + 17.3);
#endif
}

/** Bond of a brick wall. */
vec3 bricks(vec3 c, vec2 q, vec2 px, bool old, float paint, float fine) {
  vec2 b = q / vec2(0.2032, 0.0677);
  float row = floor(b.y);
  bool header = old && mod(row, 6.0) < 0.5; // every sixth course shows the ends of its bricks
  if (header) b.x = b.x * 2.0 + 0.5;
  else b.x += 0.5 * mod(row, 2.0);
  vec2 d = (fract(b + 0.5) - 0.5) * vec2(header ? 0.1016 : 0.2032, 0.0677); // metres from the nearest joints
  vec2 a = max(px, vec2(0.0015));
  float joint = max(stripe(d.x, 0.005, a.x), stripe(d.y, 0.0055, a.y));
  float tone = hash12(vec2(floor(b.x + 0.5), row) + gSeed * 77.0) - 0.5;
  vec3 mortar = mix(vec3(0.36, 0.33, 0.29), c, 0.25);
  vec3 brick = c * (1.0 + 0.42 * tone) * mix(vec3(1.0), vec3(1.05, 0.98, 0.93), hash11(row * 1.7 + floor(b.x + 0.5)));
  vec3 bare = mix(brick, mortar, joint * 0.8);
  vec3 coat = c * (1.0 + 0.06 * tone) * (1.0 - 0.26 * joint);
  gBend += fine * (1.0 - smoothstep(0.003, 0.012, max(px.x, px.y))) * 0.35 * vec2(exp(-abs(d.x) * 180.0) * sign(d.x), exp(-abs(d.y) * 180.0) * sign(d.y));
  return mix(c, mix(bare, coat, paint), fine);
}

/** Plain wall at u along and y up, metres. */
vec3 wallMaterial(int mat, vec3 c, vec3 trim, vec3 accent, float u, float y, float bay, float fh, vec2 px, float dist, inout float rough) {
  float fine = 1.0 - smoothstep(0.012, 0.034, max(px.x * 0.6, px.y)); // single bricks and boards
  float mid = 1.0 - smoothstep(0.1, 0.5, max(px.x, px.y));
  rough = 0.9;
  bool old = gKind == 9 || gKind == K_LOFT || gKind == 11 || gKind == 12 || gKind == K_FACTORY || gKind == K_SHOTGUN;
  if (mat == BRICK || mat == PAINTED) {
    float paint = mat == PAINTED ? 1.0 : 0.0;
    vec3 base = c;
    if (paint > 0.5 && old && mid > 0.0) {
      // Old paint lets the brick through where the weather gets at it.
      float bare = smoothstep(0.64, 0.74, cloudy(vec2(u * 1.1, y * 1.7) + gSeed * 60.0) + 0.09 * (cloudy(vec2(u, y) * 7.0) - 0.5)) * step(dice(13.0), 0.4);
      base = mix(c, vec3(0.20, 0.105, 0.075), bare * mid * 0.6);
      paint *= 1.0 - bare * 0.8;
    }
    if (paint < 0.5 && mid > 0.0) {
      // Kilns gave every load its own colour, and masons mixed them.
      float lot = vnoise(vec2(u * 1.9, y * 4.5) + gSeed * 40.0) - 0.5;
      base *= 1.0 + mid * 0.16 * lot;
    }
    if (paint > 0.5) rough = 0.75;
    return fine > 0.0 ? bricks(base, vec2(u, y), px, old, paint, fine) : base;
  }
  if (mat == SIDING) {
    float e = dice(3.0) < 0.5 ? 0.115 : dice(3.0) < 0.8 ? 0.16 : 0.2;
    float k = 1.0 - smoothstep(0.18, 0.42, px.y / e);
    c *= 1.0 - 0.42 * stripes(y + 0.008, e, 0.008, max(px.y, 0.002)) + k * 0.05 * fract(y / e); // the shadow under each lap
    gBend.y -= 0.05 * k;
    rough = 0.72;
    return c * (1.0 + fine * 0.05 * (hash12(vec2(floor(u / 3.6 + floor(y / e) * 0.37), floor(y / e))) - 0.5));
  }
  if (mat == STUCCO) {
    float n = vnoise(vec2(u, y) * 38.0) - 0.5;
    gBend += fine * vec2(n, vnoise(vec2(u, y) * 38.0 + 7.0) - 0.5) * 0.22;
    return c * (1.0 + 0.05 * fine * n);
  }
  if (mat == STONE) {
    float row = floor(y / 0.42);
    float x = u / 0.95 + 0.5 * mod(row, 2.0);
    float j = max(stripes(y, 0.42, 0.005, px.y), stripe((fract(x + 0.5) - 0.5) * 0.95, 0.005, px.x));
    rough = 0.8;
    return c * (1.0 + mid * 0.10 * (hash12(vec2(floor(x), row)) - 0.5)) * (1.0 - 0.38 * j * mid);
  }
  if (mat == TERRACOTTA) {
    float row = floor(y / 0.34);
    float x = u / 0.62 + 0.5 * mod(row, 2.0);
    float j = max(stripes(y, 0.34, 0.004, px.y), stripe((fract(x + 0.5) - 0.5) * 0.62, 0.004, px.x));
    rough = 0.42;
    return c * (1.0 + mid * 0.08 * (hash12(vec2(floor(x), row)) - 0.5)) * (1.0 - 0.3 * j * mid);
  }
  if (mat == PRECAST) {
    float j = max(stripes(y, max(fh, 2.6), 0.011, px.y), stripes(u, max(bay * 2.0, 3.0), 0.011, px.x));
    rough = 0.86;
    return c * (1.0 + mid * 0.05 * (hash12(floor(vec2(u / max(bay * 2.0, 3.0), y / max(fh, 2.6)))) - 0.5)) * (1.0 - 0.45 * j);
  }
  if (mat == TILTUP) {
    float j = stripes(u, 7.6, 0.012, px.x);
    rough = 0.88;
    return c * (1.0 + mid * 0.04 * (hash11(floor(u / 7.6 + 0.5) + gSeed * 9.0) - 0.5)) * (1.0 - 0.5 * j) * (1.0 - 0.22 * stripes(y, 2.9, 0.02, px.y));
  }
  if (mat == METAL) {
    // A rib every foot: its two flanks lean apart and cancel out where a pixel holds both.
    float a = max(px.x, 0.003), k = 1.0 - smoothstep(0.18, 0.42, a / 0.305);
    float d = (fract(u / 0.305 + 0.5) - 0.5) * 0.305;
    gBend.x += k * 0.55 * (stripe(d + 0.033, 0.018, a) - stripe(d - 0.033, 0.018, a));
    rough = 0.5;
    return c * (1.0 - 0.18 * stripes(u, 0.305, 0.026, a)) * (1.0 - 0.12 * mid * stripes(y, 2.4, 0.03, px.y));
  }
  if (mat == BLOCK) {
    float row = floor(y / 0.203);
    float x = u / 0.406 + 0.5 * mod(row, 2.0);
    float j = max(stripe((fract(y / 0.203 + 0.5) - 0.5) * 0.203, 0.006, max(px.y, 0.002)), stripe((fract(x + 0.5) - 0.5) * 0.406, 0.006, max(px.x, 0.002)));
    float k = 1.0 - smoothstep(0.03, 0.1, px.y);
    return c * (1.0 + k * 0.09 * (hash12(vec2(floor(x), row)) - 0.5)) * (1.0 - 0.3 * j * k);
  }
  if (mat == PANEL) {
    // Recent flats are put together from a few claddings, bay group by bay group.
    float g = floor(u / max(bay * 2.0, 3.0));
    float pick = hash12(vec2(g + floor(gSeed * 91.0), 3.0));
    vec3 q = pick < 0.4 ? c : pick < 0.7 ? mix(trim, c, 0.25) : pick < 0.88 ? accent : c * 0.6;
    float j = max(stripes(y, max(fh, 2.6) * 0.5, 0.008, px.y), stripes(u, max(bay, 1.5) * 0.5, 0.008, px.x));
    rough = 0.7;
    return q * (1.0 - 0.4 * j);
  }
  if (mat == BOARDS) {
    float a = max(px.x, 0.003), d = (fract(u / 0.3) - 0.5) * 0.3, k = 1.0 - smoothstep(0.18, 0.42, a / 0.3);
    float j = stripe(d, 0.02, a);
    gBend.x += k * 0.3 * (stripe(d - 0.02, 0.006, a) - stripe(d + 0.02, 0.006, a));
    return c * (1.0 - 0.14 * k * j) * (1.0 + 0.06 * mid * (hash11(floor(u / 0.3)) - 0.5));
  }
  if (mat == RUBBLE) {
    float row = floor(y / 0.24 + 0.35 * vnoise(vec2(u * 1.3, y * 2.0)));
    float x = u / mix(0.35, 0.6, hash11(row)) + hash11(row + 9.0) * 5.0;
    float j = max(stripe((fract(x + 0.5) - 0.5) * 0.45, 0.012, max(px.x, 0.003)), stripe((fract(y / 0.24 + 0.35 * vnoise(vec2(u * 1.3, y * 2.0)) + 0.5) - 0.5) * 0.24, 0.012, max(px.y, 0.003)));
    return c * (1.0 + mid * 0.35 * (hash12(vec2(floor(x), row)) - 0.5)) * (1.0 - 0.35 * j * mid);
  }
  rough = 0.25;
  return c;
}

/** Light of a lamp on the wall, l: along and up from the lamp, out: its distance from the wall. kcd/m2 for white. */
float lampOnWall(vec2 l, float reach, float candela) { float d = dot(l, l) + reach * reach; return candela * reach / (d * sqrt(d)) / PI; }

void put(inout Surface s, vec3 c, float k, float rough) { s.albedo = mix(s.albedo, c, k); s.rough = mix(s.rough, rough, k); gBend *= 1.0 - k; }

/** What a century leaves on the blind side of a building: a neighbour's outline, a painted sign, bricked-up openings, anchors, a downspout. */
void scars(inout Surface s, float u, float y, float len, float top, float fh, float floor0, float wseed, vec2 px, int role) {
  float r = hash11(wseed * 211.0 + 3.0), small = 1.0 - smoothstep(0.15, 0.5, max(px.x, px.y));
  if (r < 0.4) {
    // The house next door is gone, its plaster is not.
    float high = top * (0.35 + 0.35 * hash11(wseed * 77.0)), wide = len * (0.35 + 0.4 * hash11(wseed * 31.0)), at = r < 0.2 ? wide * 0.5 : len - wide * 0.5;
    float ragged = 0.5 * (vnoise(vec2(u * 1.3, y * 1.3)) - 0.5), in0 = rect(vec2(u - at + ragged, y - high * 0.5), vec2(wide, high) * 0.5, px);
    s.albedo = mix(s.albedo, s.albedo * 0.6 + vec3(0.085, 0.078, 0.068), in0 * 0.55 * (0.6 + 0.4 * vnoise(vec2(u, y) * 0.7 + wseed * 40.0)));
  } else if (r > 0.74 && len > 11.0 && top > 9.0) {
    // A sign painted on the bricks long ago. Nobody can read it any more.
    vec2 h = vec2(min(len * 0.32, 7.5), 2.0 + 1.2 * hash11(wseed * 57.0)), q = vec2(u - len * 0.5, y - top + h.y + 1.3);
    float board = rect(q, h, px), worn = 0.3 + 0.55 * cloudy(vec2(u * 0.9, y * 1.4) + wseed * 60.0);
    float row = floor((q.y + h.y) / 1.25), line = stripe((fract((q.y + h.y) / 1.25) - 0.5) * 1.25, 0.36, px.y);
    float word = step(0.28, vnoise(vec2(q.x * 0.55 + row * 13.0, wseed * 90.0))), stroke = step(0.42, vnoise(vec2(q.x * 3.6 + row * 7.0, floor(q.y * 3.2) * 0.9 + 5.0)));
    vec3 ground = r > 0.87 ? vec3(0.46, 0.44, 0.39) : vec3(0.06, 0.065, 0.07), ink = r > 0.87 ? vec3(0.08) : vec3(0.5, 0.47, 0.4);
    s.albedo = mix(s.albedo, mix(ground, ink, line * word * mix(0.45, stroke, small) * step(abs(q.x), h.x - 0.5)), board * worn * 0.55);
  }
  if (role == PARTY && small > 0.0) {
    // Openings closed with younger brick.
    float i = floor(u / 3.4), k = floor((y - floor0) / fh);
    if (k > 0.5 && hash12(vec2(i * 1.3, k * 2.1) + wseed * 73.0) < 0.12) {
      float in0 = rect(vec2(u - (i + 0.5) * 3.4, y - floor0 - (k + 0.5) * fh), vec2(0.5, 0.95), px) * step(y, top - 0.8);
      s.albedo *= 1.0 + small * in0 * (0.35 * hash12(vec2(i, k) + wseed * 9.0) - 0.22);
    }
  }
  // Iron plates hold the ends of the floor beams.
  vec2 a = vec2((fract(u / 2.6 + 0.5) - 0.5) * 2.6, (fract((y - floor0) / fh + 0.5) - 0.5) * fh);
  if (hash11(wseed * 131.0) < 0.5 && y > floor0 + fh * 0.6 && y < top - 1.0) s.albedo *= 1.0 - 0.75 * small * (1.0 - smoothstep(0.1, 0.15 + max(px.x, px.y), length(a)));
  // Rain comes down in one pipe.
  float pipe = u - len * (0.2 + 0.6 * hash11(wseed * 19.0));
  s.albedo = mix(s.albedo, vec3(0.13, 0.125, 0.115), 0.8 * small * step(y, top) * stripe(pipe, 0.055, px.x));
  s.albedo *= 1.0 - 0.3 * small * step(y, top) * stripe(pipe - 0.11, 0.05, px.x);
}

void facade(inout Surface s, vec3 w, float dist) {
  float len = lo(vW.x) / 50.0, top = hi(vW.x) / 50.0, foot = lo(vW.y) / 50.0;
  float gA = b2(vW.y) / 10.0, gB = b3(vW.y) / 10.0;
  float cols = b0(vW.z);
  int bits = int(b1(vW.z)), door = int(b3(vW.z)), role = bits & 15;
  float doorAt = b2(vW.z) / 255.0 * len, parapet = b0(vW.w) / 50.0, wseed = b1(vW.w) / 255.0, left = b2(vW.w) / 20.0, right = b3(vW.w) / 20.0;
  float floor0 = hi(vA.x) / 50.0, fh = lo(vB.x) / 1000.0, groundH = b2(vB.x) / 20.0, bay = b3(vB.y) / 20.0, tallest = hi(vC.z) / 50.0;
  int mat = int(b3(vA.y)), window = int(b3(vB.z)) & 15, shopKind = int(b3(vB.z)) >> 4, use = int(b3(vA.w));
  bool generator = (vC.z & (32u << 8)) != 0u;
  vec3 wallC = colour(vA.y), trim = colour(vA.z), accent = colour(vB.z);
  vec3 N = vNormal, T = normalize(vec3(N.z, 0.0, -N.x));
  float u = vAlong, y = w.y - gBase;
  vec2 px = max(fwidth(vec2(u, y)), vec2(1e-4));
  float gnd = mix(gA, gB, saturate(u / max(len, 0.1))), over = y - gnd;
  s.height = max(over, 0.0);
  // The map of the open sky knows the street only. A wall that begins above the roof next door sees nearly all of it.
  if (foot - gnd > 3.0) s.height = max(s.height, ABOVE_ROOFS);
  bool street = role == FRONT || role == STREET, upper = (bits & UPPER) != 0, porch = (bits & UNDER_PORCH) != 0;
  float mid = 1.0 - smoothstep(0.1, 0.6, max(px.x, px.y));
  float grid = use == VACANT ? 0.0 : generator ? 1.0 : powerAt(w.xz);
  vec3 V = normalize(w - uCam);
  float ha = 0.5 * max(px.x, px.y);

  // Which storey this is: its floor and its height.
  float y0 = floor0 + groundH, ys, sh, story;
  bool low = false; // the storey at the street
  if (y >= y0) { story = floor((y - y0) / fh); ys = y0 + story * fh; sh = fh; }
  else if (groundH > 0.0 && y >= floor0 - 0.05) { story = -1.0; ys = floor0; sh = groundH; low = true; }
  else { story = floor((y - floor0) / fh); ys = floor0 + story * fh; sh = fh; story -= 1.0; }
  if (groundH <= 0.0 && story == 0.0) low = true;
  bool shop = low && groundH > 0.0 && street && !upper && shopKind != SHOP_SAME;

  // Gables and foundations may be made of something else than the walls.
  bool gable = door == GABLE;
  int m2 = mat;
  vec3 c2 = wallC;
  bool below = !upper && y < floor0 - 0.08;
  if (gable && mat != SIDING && mat != BOARDS && gHouse) {
    float r = dice(5.0);
    if (gKind == K_TUDOR || (gKind == K_FOUR && r < 0.3)) { m2 = STUCCO; c2 = mix(vec3(0.62, 0.56, 0.45), trim, 0.3); }
    else if (gKind == K_BUNGALOW || gKind == K_RANCH || gKind == K_SUBURB || r < 0.6) { m2 = gKind == K_RANCH ? BOARDS : SIDING; c2 = mix(trim, wallC, 0.12); }
  }
  if (below && gHouse) {
    if (mat == SIDING || mat == STUCCO || mat == BOARDS) { m2 = gKind == K_TRAILER ? METAL : dice(6.0) < 0.5 ? BRICK : BLOCK; c2 = m2 == BRICK ? vec3(0.21, 0.105, 0.075) : vec3(0.36, 0.34, 0.31); }
  } else if (below && (gKind == 12 || gKind == 26 || gKind == K_SCHOOL || gKind == K_CHURCH) && mat != SHEER) { m2 = STONE; c2 = mix(wallC, vec3(0.42, 0.40, 0.36), 0.7); }
  if (shop && (shopKind == SHOP_LOBBY) && mat != SHEER && gKind == 12) { m2 = STONE; c2 = mix(wallC, vec3(0.52, 0.49, 0.43), 0.6); }

  // Masons kept the good brick for the street: sides and backs of old buildings are plain common brick, painted or not in front.
  bool aged = gKind == K_LOFT || gKind == 11 || gKind == 12 || gKind == K_FACTORY, plainSide = aged && !street && (m2 == BRICK || m2 == PAINTED);
  if (plainSide) {
    if (m2 == PAINTED && dice(51.0) < 0.6) { m2 = BRICK; c2 = vec3(0.19, 0.115, 0.085); }
    c2 = mix(vec3(dot(c2, vec3(0.3, 0.5, 0.2))), c2, 0.8) * mix(vec3(1.0), vec3(1.16, 1.1, 1.0), dice(52.0));
  }

  float rough;
  s.albedo = wallMaterial(m2, c2, trim, accent, u, y, bay, fh, px, dist, rough);
  s.rough = rough;
  // Large walls are never of one tone, however far one stands.
  float far = 1.0 - smoothstep(0.8, 3.0, max(px.x, px.y));
  if (far > 0.0 && m2 != SHEER && m2 != METAL) s.albedo *= 1.0 + far * (aged ? 0.3 : 0.15) * (vnoise(vec2(u * 0.13 + gSeed * 31.0, y * 0.1 + wseed * 17.0)) - 0.5);
  if (plainSide && len > 6.0 && top > 5.0) scars(s, u, y, len, top, fh, floor0, wseed, px, role);

  // Weather: broad unevenness, streaks below ledges, splashes at the foot.
  if (mid > 0.0 && m2 != SHEER) {
    float broad = cloudy(vec2(u * 0.33 + gSeed * 50.0, y * 0.21 + wseed * 30.0)) - 0.47;
    float age = m2 == SIDING || m2 == PANEL || m2 == METAL ? 0.45 : gKind == K_LOFT || gKind == 11 || gKind == 12 || gKind == K_FACTORY ? 1.25 : 0.85;
    s.albedo *= 1.0 + mid * age * 0.26 * broad;
    float streak = smoothstep(0.48, 0.85, cloudy(vec2(u * 2.6 + gSeed * 20.0, y * 0.07 + 3.0)));
    s.albedo *= 1.0 - mid * age * 0.24 * streak * smoothstep(top - 3.5, top + 0.5, y);
    s.albedo *= mix(vec3(1.0), vec3(0.78, 0.74, 0.68), mid * age * 0.55 * exp(-max(over, 0.0) * 2.4) * (0.5 + vnoise(vec2(u * 3.0, gSeed * 9.0))));
  }
  s.ao = saturate(vAo) * mix(0.62, 1.0, smoothstep(-0.2, 3.2, over));
  float under = top - y; // distance to the eaves or to the roof
  if (gHouse && !gable) s.ao *= mix(0.62, 1.0, smoothstep(0.0, 1.1, under));

  bool band0 = (gStyle & CORNICE) != 0 && street && !upper && !gHouse;
  float ledges = 0.0;
  if (!gHouse && !upper && m2 != SHEER) {
    if (street && groundH > 0.0 && shopKind != SHOP_DOCK && shopKind != SHOP_BOX && shopKind != SHOP_RAMP) ledges = stripe(y - y0 + 0.02, 0.13, px.y);
    if (band0) {
      // A frieze with brackets under the edge of the roof.
      float edge = top + parapet;
      ledges = max(ledges, stripe(y - edge + 0.32, 0.30, px.y));
      ledges = max(ledges, stripe(y - edge + 1.0, 0.07, px.y));
      float bracket = stripe(y - edge + 0.76, 0.17, px.y) * stripes(u, 0.62, 0.09, px.x);
      ledges = max(ledges, bracket);
    } else if (parapet > 0.15 && m2 != METAL) ledges = max(ledges, stripe(y - top - parapet + 0.06, 0.07, px.y) * 0.8);
  }
  if (gHouse && !below && !gable && (mat == SIDING || mat == BOARDS || mat == STUCCO)) {
    if (mat == SIDING) ledges = max(ledges, 1.0 - stripe(u - len * 0.5, len * 0.5 - 0.11, px.x));
    ledges = max(ledges, stripe(under - 0.1, 0.12, px.y));
    ledges = max(ledges, stripe(y - floor0 + 0.02, 0.06, px.y));
  }
  if ((gStyle & QUOINS) != 0 && !upper) {
    float row = floor(y / 0.42), q = mod(row, 2.0) < 0.5 ? 0.55 : 0.32;
    ledges = max(ledges, 0.7 * (1.0 - stripe(u - len * 0.5, len * 0.5 - q, px.x)));
  }
  if ((gStyle & PIERS) != 0 && cols > 0.5 && !upper) {
    // Brick piers stand proud between the bays of a mill.
    float pitch = (len - left - right) / cols, d = (fract((u - left) / pitch + 0.5) - 0.5) * pitch;
    s.albedo *= 1.0 - 0.3 * mid * stripe(d - 0.36, 0.05, px.x);
  }
  put(s, trim, ledges, 0.7);

  if (gable) {
    if (gKind == K_TUDOR && m2 == STUCCO) {
      vec2 q = vec2(u - len * 0.5, y - top);
      float beam = max(stripes(q.x, 0.62, 0.075, px.x), max(stripe(q.y - 0.07, 0.09, px.y), stripe(q.y - parapet * 0.45, 0.075, px.y)));
      put(s, vec3(0.055, 0.035, 0.024), beam, 0.8);
    }
    put(s, trim, stripe(y - top, 0.08, px.y), 0.7);
    if (parapet > 1.5) {
      // An attic window or a louvred vent.
      vec2 q = vec2(u - len * 0.5, y - top - parapet * 0.36);
      vec2 h = parapet > 2.3 && gKind != K_RANCH ? vec2(dice(8.0) < 0.5 ? 0.75 : 0.4, 0.45) : vec2(0.3, 0.34);
      put(s, trim, rect(q, h + 0.1, px), 0.7);
      float in0 = rect(q, h, px);
      if (h.x > 0.35) put(s, vec3(0.02), in0 * (1.0 - max(stripe(q.x, 0.03, px.x), stripe(q.y, 0.025, px.y))), 0.1);
      else put(s, trim * 0.35, in0 * (0.5 + 0.5 * stripes(q.y, 0.09, 0.02, px.y)), 0.9);
    }
    s.normal = normalize(N + T * gBend.x + vec3(0.0, gBend.y, 0.0));
    return;
  }

  // Openings of ordinary storeys.
  vec2 cell = vec2(0.0, story), p = vec2(1e3), size = vec2(bay, sh), hw = vec2(0.0);
  float lift = b2(vB.y) / 50.0 - 2.5;
  bool on = false;
  // Craftsman houses have small panes above and one large one below.
  int panes = window == PANES_SASH6 && (gKind == K_BUNGALOW || gKind == K_FOUR) ? PANES_OVER1 : window;
  float recess = 0.12;
  bool wide = window == PANES_RIBBON || window == PANES_CURTAIN || window == PANES_DECK || window == PANES_STEEL;
  // Garage doors take their stretch of the wall.
  vec2 gar = vec2(-1.0);
  if ((bits & GARAGE_LEFT) != 0) gar = vec2(0.45, 5.35);
  if ((bits & GARAGE_RIGHT) != 0) gar = vec2(len - 5.35, len - 0.45);

  if (!shop && cols > 0.5 && !below) {
    float pitch = (len - left - right) / cols, fx = (u - left) / pitch, cx = floor(fx);
    cell.x = cx;
    size = vec2(pitch, sh);
    p = vec2((fract(fx) - 0.5) * pitch, y - ys - 0.5 * sh);
    hw = 0.5 * vec2(wide ? pitch : min(bay, pitch), min(sh, 4.2)) * vec2(b0(vB.y), b1(vB.y)) / 255.0;
    if (low && groundH > 0.0) { hw.y = min(hw.y, 1.1); lift += 0.1; }
    // Rooms of one kind lie above one another; only houses arrange every floor anew. Old walls have single windows bricked up.
    float stack = gHouse ? story : 0.0;
    float r = hash12(vec2(cx * 1.7 + 0.3, stack * 2.9 + 1.1) + wseed * 97.0);
    if (!street && (gKind == K_LOFT || gKind == 11) && hash12(vec2(cx * 2.3, story * 3.7) + wseed * 61.0) < 0.08) r = -1.0;
    float skip = street ? 0.0 : b2(vC.y) / 255.0;
    // Some rooms do without a window on this side, but no long wall of a house stays blind.
    float sure = floor(hash11(wseed * 37.0 + 5.0) * cols);
    bool kept = gHouse && len > 5.0 && (cx == sure || (cols > 3.5 && cx == mod(sure + floor(cols * 0.5), cols)));
    on = cx >= 0.0 && cx < cols && (r >= skip || wide || kept);
    if (gHouse || gKind == K_GARDEN) {
      float r2 = hash12(vec2(cx * 3.1 + 7.7, stack * 1.3) + wseed * 53.0);
      if (street && window == PANES_SASH && pitch > hw.x * 4.3 + 0.5 && r2 < 0.45) { hw.x *= 1.95; panes = PANES_PAIR; }
      else if (!street && r2 < 0.25) { hw *= vec2(0.62, 0.55); lift += 0.3; if (panes == PANES_PICTURE) panes = PANES_SLIDER; }
      else if (panes == PANES_PICTURE && (r2 < 0.55 || !street)) { panes = PANES_SASH2; hw.x *= 0.7; }
    }
    float mx = left + (cx + 0.5) * pitch, my = ys + 0.5 * sh + lift;
    float g1 = mix(gA, gB, saturate(mx / max(len, 0.1)));
    if (my - hw.y < max(g1 + 0.3, foot + 0.3) || my + hw.y > top - (gHouse ? 0.12 : 0.22) || y > top) on = false;
    if (low && door == HOUSE_DOOR && abs(mx - doorAt) < hw.x + 0.72) on = false;
    if (low && door == SERVICE_DOOR && abs(mx - doorAt) < hw.x + 0.8) on = false;
    if (story <= 0.0 && gar.y > 0.0 && mx + hw.x > gar.x - 0.2 && mx - hw.x < gar.y + 0.2) on = false;
    if (window == PANES_CURTAIN) recess = 0.03;
    else if (window == PANES_RIBBON) recess = 0.12;
    else if (window == PANES_DECK) recess = 0.4;
    else if (gKind == K_LOFT || gKind == 11 || gKind == 12) recess = 0.2;
    else if (gHouse) recess = mat == SIDING ? 0.05 : 0.09;
  }

  Glazing g;
  g.level = 0.0; g.cool = 0.0; g.deck = false; g.arch = 0.0; g.lift = lift; g.seed = gSeed; g.use = use; g.shop = false; g.mirror = 0.0; g.blinds = 0.45; g.bar = 0.035;
  g.mull = vec2(0.0); g.frame = colour(vB.w); g.glass = vec3(0.012, 0.014, 0.016);
  bool office = use == 1 || use == 4 || use == 6 || use == 10;

  if (shop) {
    float z = y - floor0;
    float n = max(1.0, floor((len - 0.6) / 5.4 + 0.5)), bw = (len - 0.6) / n;
    float fx = (u - 0.3) / bw, cx = floor(fx);
    cell = vec2(cx, -1.0);
    float x = (fract(fx) - 0.5) * bw;
    bool inside = cx >= 0.0 && cx < n && y > gnd - 0.1;
    float mx = 0.3 + (cx + 0.5) * bw, g1 = mix(gA, gB, saturate(mx / max(len, 0.1)));
    bool room0 = g1 < floor0 + 0.7; // the sidewalk may climb past the shop window
    float r = hash12(vec2(cx * 5.3 + 1.0, wseed * 71.0));
    size = vec2(bw, groundH);
    on = false;
    if (shopKind == SHOP_OLD || shopKind == SHOP_PLATE) {
      float head = min(groundH - 0.75, 3.35), sill = shopKind == SHOP_OLD ? 0.55 : 0.12;
      bool entry = door != NO_DOOR && floor((doorAt - 0.3) / bw) == cx;
      // Iron columns carry the wall above; the signboard hides the beam.
      put(s, shopKind == SHOP_OLD ? accent * 0.8 : trim, stripe(z - (head + groundH) * 0.5, (groundH - head) * 0.5 - 0.1, px.y) * (shopKind == SHOP_OLD ? 0.85 : 0.6), 0.6);
      if (inside && room0) {
        float body = stripe(z - head * 0.5, head * 0.5, px.y) * stripe(x, bw * 0.5 - 0.2, px.x);
        put(s, shopKind == SHOP_OLD ? accent : trim * 0.5, body, 0.55);
        if (shopKind == SHOP_OLD) {
          float pan = rect(vec2((fract(x / 1.2 + 0.5) - 0.5) * 1.2, z - 0.28), vec2(0.5, 0.17), px);
          s.albedo *= 1.0 - 0.25 * pan * body;
        }
        float hgt = head - 0.1 - sill;
        g.lift = sill + hgt * 0.5 - groundH * 0.5;
        hw = vec2(bw * 0.5 - 0.32, hgt * 0.5);
        p = vec2(x, z - groundH * 0.5);
        panes = shopKind == SHOP_OLD && head > 2.95 ? PANES_OLD_SHOP : PANES_SHOP;
        recess = 0.10;
        if (entry) {
          // The door stands back between slanting show windows.
          float d = doorAt - mx;
          d = clamp(d, -bw * 0.5 + 1.2, bw * 0.5 - 1.2);
          if (abs(x - d) < 0.95) {
            recess = 1.1; panes = PANES_DOORS; p.x = x - d; hw = vec2(0.95, 1.2); g.lift = 1.2 - groundH * 0.5;
            put(s, vec3(0.022, 0.024, 0.026), rect(p - vec2(0.0, g.lift), hw, px), 0.12); // the slanting sides are glass as well
          }
        }
        on = true;
      }
      g.level = 0.0095; g.cool = 1.0; g.blinds = 0.06; g.frame = shopKind == SHOP_OLD ? accent * 0.7 : vec3(0.16);
    } else if (shopKind == SHOP_LOBBY) {
      float head = groundH - 0.85;
      if (inside && room0) {
        g.lift = head * 0.5 + 0.05 - groundH * 0.5;
        hw = vec2(bw * 0.5 - (mat == SHEER ? 0.05 : 0.55), head * 0.5);
        p = vec2(x, z - groundH * 0.5);
        panes = door != NO_DOOR && abs(doorAt - mx) < bw * 0.5 ? PANES_DOORS : PANES_SHOP;
        recess = 0.35;
        if (panes == PANES_DOORS && hw.x > 1.6 && abs(x) > 1.3) panes = PANES_SHOP;
        on = role == FRONT || r < 0.75;
      }
      g.level = 0.022; g.cool = 1.0; g.blinds = 0.05; g.frame = vec3(0.12, 0.12, 0.125);
    } else if (shopKind == SHOP_DOORS) {
      // Warehouse openings: loading doors, barred windows, some bricked up.
      if (inside && room0) {
        bool load = r < 0.5 || (door != NO_DOOR && floor((doorAt - 0.3) / bw) == cx);
        vec2 q = vec2(x, z - (load ? 1.45 : 1.75)), h = load ? vec2(min(1.35, bw * 0.36), 1.45) : vec2(min(0.85, bw * 0.26), 0.95);
        float ring = (gStyle & LINTELS) != 0 ? rect(q - vec2(0.0, h.y + 0.14), vec2(h.x + 0.2, 0.14), px) : 0.0;
        put(s, trim, ring, 0.8);
        if (load || r > 0.86) {
          float in0 = rect(q, h, px);
          vec3 wood = r > 0.86 ? s.albedo * 0.82 : accent;
          put(s, wood * (1.0 - 0.3 * stripes(q.x, 0.16, 0.008, px.x)) * (1.0 - 0.45 * stripe(q.x, 0.012, px.x)), in0, 0.75);
          s.ao *= 1.0 - 0.45 * in0 * exp(-(h.y - q.y) * 3.0);
        } else { p = q; g.lift = 0.0; hw = h; panes = PANES_SASH2; on = true; recess = 0.2; }
      }
      g.level = 0.014; g.blinds = 0.2;
    } else if (shopKind == SHOP_BOX) {
      float wide0 = min(len * 0.45, gKind == K_BOX ? 15.0 : 6.0);
      vec2 q = vec2(u - clamp(doorAt, wide0 * 0.5 + 0.5, max(len - wide0 * 0.5 - 0.5, wide0 * 0.5 + 0.5)), z - 1.6);
      put(s, accent, stripe(y - top + 1.6, 0.75, px.y) * (role == FRONT ? 1.0 : 0.0), 0.6);
      if (role == FRONT && len > 5.0 && y > gnd - 0.1) {
        put(s, trim, rect(q - vec2(0.0, 0.9), vec2(wide0 * 0.62, 2.7), px), 0.7);
        cell = vec2(floor(q.x / 3.0), -1.0);
        size = vec2(3.0, 3.4); p = vec2((fract(q.x / 3.0) - 0.5) * 3.0, q.y); g.lift = 0.0; hw = vec2(1.45, 1.55);
        panes = abs(q.x) < 3.0 ? PANES_DOORS : PANES_SHOP; recess = 0.6;
        on = abs(q.x) < wide0 * 0.5;
      }
      g.level = 0.0115; g.cool = 1.0; g.blinds = 0.0; g.frame = vec3(0.14);
    } else if (shopKind == SHOP_RAMP) {
      // The way in, with its striped bar.
      vec2 q = vec2(u - clamp(doorAt, 4.0, max(len - 4.0, 4.0)), z - 1.45);
      bool way = role == FRONT && len > 9.0 && abs(q.x) < 3.4;
      float pitch = cols > 0.5 ? (len - left - right) / cols : 1e3;
      if (way) {
        float in0 = rect(q, vec2(3.3, 1.45), px);
        put(s, vec3(0.015), in0, 0.9);
        s.emissive += in0 * blackbody(4200.0) * 0.006 * uWindowLevel * grid * smoothstep(-1.4, 1.3, q.y);
        float bar = rect(q - vec2(0.0, 1.05), vec2(3.1, 0.09), px);
        s.albedo = mix(s.albedo, fract((q.x + q.y) * 1.4) < 0.5 ? vec3(0.75, 0.52, 0.03) : vec3(0.02), bar);
      } else if (cols > 0.5) {
        fx = (u - left) / pitch; cell.x = floor(fx); size = vec2(pitch, groundH);
        p = vec2((fract(fx) - 0.5) * pitch, z - groundH * 0.5); hw = vec2(pitch * 0.46, groundH * 0.27); g.lift = 0.25; panes = PANES_DECK; recess = 0.4;
        on = cell.x >= 0.0 && cell.x < cols;
      }
      g.level = 0.013; g.deck = true;
    }
    lift = g.lift;
    use = shopKind == SHOP_DOORS || shopKind == SHOP_RAMP || shopKind == SHOP_LOBBY ? use : 2;
    g.use = use;
    g.shop = shopKind == SHOP_OLD || shopKind == SHOP_PLATE || shopKind == SHOP_BOX;
  } else {
    g.level = window == PANES_DECK ? 0.013 : office ? 0.019 : 0.0095;
    g.cool = office || window == PANES_DECK ? 1.0 : 0.0;
    g.deck = window == PANES_DECK;
    g.mirror = b3(vC.x) / 255.0;
    if (window == PANES_CURTAIN || window == PANES_RIBBON) {
      g.glass = colour(vC.x) * 0.12;
      g.blinds = window == PANES_CURTAIN ? 0.15 : 0.5;
      g.level *= window == PANES_CURTAIN ? 0.45 : 0.75; // tinted glass, and more of it than a room has lamps for
    }
    if (window == PANES_STAINED) { vec3 h3 = hash32(floor(p / vec2(0.34, 0.46)) + cell * 7.0); g.glass = vec3(0.05, 0.03, 0.06) * (0.4 + h3); g.blinds = 0.0; }
    if (window == PANES_STEEL) g.blinds = 0.25;
    if ((gStyle & ARCHES) != 0 || (gKind == K_LOFT && dice(11.0) < 0.35) || (gKind == 11 && dice(11.0) < 0.3)) g.arch = 1.0;
    if (g.arch > 0.5 && hw.y < hw.x) g.arch = 0.0;
  }

  // Docks for trucks along the working sides of a warehouse.
  float docks = 0.0;
  if (shopKind == SHOP_DOCK && low && !upper && role != PARTY && len > 9.0 && top > floor0 + 3.6) {
    float r = hash11(wseed * 91.0 + 2.0);
    bool many = r < (role == FRONT ? 0.35 : 0.6);
    float every = many ? 4.1 : len / max(floor(len / 26.0 + 0.5), 1.0);
    float d = (fract(u / every) - 0.5) * every, i = floor(u / every);
    float high = many ? 1.15 : 0.0; // truck height or level with the yard
    vec2 h = many ? vec2(1.3, 1.45) : vec2(1.85, 2.0);
    vec2 q = vec2(d, over - high - h.y);
    if (i >= 0.0 && (i + 0.5) * every < len - 1.5 && hash11(i + wseed * 33.0) > 0.12) {
      float rim = rect(q, h + 0.28, px);
      if (many) put(s, vec3(0.018), rim, 0.9);
      docks = rect(q, h, px);
      float slat = stripes(q.y, 0.5, 0.012, px.y);
      put(s, mix(vec3(0.62, 0.61, 0.58), trim, 0.4) * (1.0 - 0.35 * slat), docks, 0.6);
      if (many) put(s, vec3(0.02), rect(vec2(abs(d) - 0.75, over - high + 0.25), vec2(0.14, 0.2), px), 0.9);
      s.ao *= 1.0 - 0.3 * docks * smoothstep(h.y - 0.5, h.y, q.y);
      // A few stand open into a lit hall.
      if (hash11(i * 3.7 + wseed * 51.0) < 0.14) {
        put(s, vec3(0.02), docks, 0.9);
        s.emissive += docks * blackbody(4000.0) * 0.012 * uWindowLevel * grid * (0.5 + 0.5 * smoothstep(-1.0, 1.4, q.y));
      }
    }
  }

  if (on && docks < 0.5) {
    g.size = size; g.hw = hw; g.recess = recess;
    if (shop) gFoot = y - floor0 - (p.y - g.lift) - hw.y;
    if (panes == PANES_CURTAIN) g.bar = 0.03;
    if (panes == PANES_STEEL) g.bar = 0.045;
    if (gHouse || panes == PANES_SASH2 || panes == PANES_SASH) g.bar = 0.05;
    vec2 off = p - vec2(0.0, g.lift);
    float k = 1.0 - smoothstep(0.25, 0.7, max(px.x / size.x, px.y / size.y) * 2.0);
    if (!shop && k > 0.0 && !wide) {
      vec2 h = hw;
      if (mat == SIDING || (gHouse && mat == STUCCO) || mat == BOARDS) {
        float cas = max(rect(off, h + 0.1, px), rect(off - vec2(0.0, h.y + 0.13), vec2(h.x + 0.15, 0.06), px));
        put(s, trim, cas * k, 0.7);
      }
      if ((gStyle & SILLS) != 0) put(s, mat == BRICK && gHouse ? wallC * 0.9 : trim, rect(off + vec2(0.0, h.y + 0.07), vec2(h.x + 0.1, 0.065), px) * k * 0.9, 0.75);
      s.albedo *= 1.0 - 0.3 * k * rect(off + vec2(0.0, h.y + 0.2), vec2(h.x + 0.1, 0.06), px); // shadow under the sill
      if ((gStyle & LINTELS) != 0) {
        if (g.arch > 0.5) {
          float spring = h.y - h.x, rr = length(vec2(off.x, max(off.y - spring, 0.0)));
          put(s, trim, stripe(rr - h.x - 0.1, 0.1, ha * 2.0) * step(spring, off.y) * k * 0.9, 0.75);
        } else {
          vec3 stone = gHouse && mat == BRICK ? wallC * 1.08 : trim;
          put(s, stone * (gHouse ? 1.0 - 0.3 * stripes(off.x, 0.0677, 0.005, px.x) : 1.0), rect(off - vec2(0.0, h.y + 0.13), vec2(h.x + 0.14, 0.12), px) * k * 0.9, 0.75);
        }
      }
      bool shutters = street && gHouse && ((gStyle & SHUTTERS) != 0 || ((gKind == K_SUBURB || gKind == K_RANCH || gKind == 0) && dice(12.0) < 0.4));
      if (shutters && panes != PANES_PICTURE && size.x > (h.x + 0.55) * 2.0) {
        float sx = abs(off.x) - h.x - 0.24;
        put(s, accent * (1.0 - 0.35 * stripes(off.y, 0.07, 0.018, px.y)), rect(vec2(sx, off.y), vec2(0.2, h.y + 0.03), px) * k, 0.6);
      }
    }
    float open = glaze(s, g, panes, cell, p, px, V, 1.0, dist, grid);
    if (window == PANES_CURTAIN && !shop) {
      // Between the panes of a curtain wall there is glass too, with insulation behind it.
      s.albedo = mix(s.albedo, wallC * 0.45, (1.0 - open) * 0.8);
      s.rough = mix(s.rough, 0.12, 1.0 - open);
      s.metal = mix(s.metal, 0.35, 1.0 - open);
      float fin = stripe(abs(p.x) - size.x * 0.5, 0.035, px.x);
      put(s, g.frame, fin * 0.8, 0.4);
    }
    // Room air conditioners sit in the lower sash of older houses and flats.
    if ((gHouse || gKind == K_GARDEN) && !street && (panes == PANES_SASH || panes == PANES_SASH2) && gNear > 0.0) {
      float r = hash12(cell * 2.3 + wseed * 19.0);
      if (r < 0.16) {
        vec2 q = off + vec2(0.0, hw.y - 0.2);
        float in0 = rect(q, vec2(min(0.32, hw.x), 0.2), px);
        put(s, vec3(0.52, 0.51, 0.47) * (1.0 - 0.45 * stripes(q.y, 0.045, 0.012, px.y)), in0, 0.6);
        s.emissive *= 1.0 - in0;
        s.albedo *= 1.0 - 0.35 * rect(q + vec2(0.0, 0.26), vec2(0.32, 0.06), px);
      }
    }
  }

  // Doors.
  if (!shop && door != NO_DOOR && !upper && dist < 900.0) {
    float at = door == SERVICE_DOOR ? gnd : floor0;
    vec2 q = vec2(u - doorAt, y - at - 1.04);
    if (door == SERVICE_DOOR && (gKind == K_LOFT || gKind >= K_TILTUP || !gHouse) && docks < 0.1) {
      put(s, vec3(0.3), rect(q, vec2(0.56, 1.1), px), 0.6);
      put(s, mix(vec3(0.24, 0.25, 0.25), accent, 0.3), rect(q, vec2(0.48, 1.05), px), 0.5);
      put(s, vec3(0.4), rect(q - vec2(0.36, -0.05), vec2(0.05, 0.02), px), 0.3);
    } else if (door == HOUSE_DOOR && gHouse) {
      bool side = dice(14.0) < 0.35;
      put(s, trim, rect(q - vec2(0.0, 0.05), vec2(side ? 0.98 : 0.62, 1.2), px), 0.6);
      if (side) {
        float lights = rect(vec2(abs(q.x) - 0.73, q.y - 0.1), vec2(0.14, 0.85), px);
        put(s, vec3(0.02), lights, 0.1);
        s.emissive += lights * blackbody(2800.0) * 0.006 * uWindowLevel * grid * occupancy(0, false, vec2(91.0, 1.0), gSeed, vec3(0.5)).x;
      }
      float leaf = rect(q, vec2(0.47, 1.02), px);
      vec2 f = vec2(abs(q.x) - 0.22, abs(q.y + 0.05) - 0.45);
      float sunk = rect(f, vec2(0.15, 0.34), px);
      put(s, accent * (1.0 - 0.28 * sunk), leaf, 0.42);
      put(s, vec3(0.55, 0.42, 0.18), rect(q - vec2(0.38, -0.06), vec2(0.03, 0.03), px), 0.25);
    } else if (door == HOUSE_DOOR) {
      // Double doors of churches, schools and flats.
      float leaf = rect(q - vec2(0.0, 0.06), vec2(0.95, 1.1), px);
      put(s, trim, rect(q - vec2(0.0, 0.15), vec2(1.12, 1.35), px), 0.6);
      put(s, accent * (1.0 - 0.5 * stripe(q.x, 0.012, px.x)), leaf, 0.45);
      float lights = rect(vec2(abs(q.x) - 0.48, q.y - 0.35), vec2(0.3, 0.6), px);
      put(s, vec3(0.02), lights * (gKind == K_CHURCH ? 0.0 : 1.0), 0.08);
      s.emissive += lights * blackbody(3400.0) * 0.012 * uWindowLevel * grid * (gKind == K_CHURCH ? 0.0 : 1.0);
    }
  }
  if (gar.y > 0.0 && over < 2.6 && !upper) {
    vec2 q = vec2(u - (gar.x + gar.y) * 0.5, over - 1.12);
    put(s, trim, rect(q - vec2(0.0, 0.06), vec2(2.52, 1.2), px), 0.6);
    bool two = dice(15.0) < 0.3;
    float x = two ? abs(q.x) - 1.24 : q.x;
    float leaf = rect(vec2(x, q.y), vec2(two ? 1.12 : 2.4, 1.1), px);
    float pan = rect(vec2((fract(q.x / 0.6 + 0.5) - 0.5) * 0.6, (fract((q.y + 1.1) / 0.55) - 0.5) * 0.55), vec2(0.22, 0.17), px);
    vec3 leafC = mix(trim, vec3(0.62, 0.60, 0.55), 0.35);
    put(s, leafC * (1.0 - 0.13 * pan) * (1.0 - 0.35 * stripes(q.y + 1.1, 0.55, 0.008, px.y)), leaf, 0.55);
    if (dice(16.0) < 0.4) put(s, vec3(0.03), leaf * pan * step(0.55, q.y), 0.1);
  }

  if (distance(s.normal, N) < 1e-4) s.normal = normalize(N + T * gBend.x + vec3(0.0, gBend.y, 0.0));

  // Lamps on the wall.
  if (uNight > 0.01) {
    float glow = 0.0;
    vec3 tint = blackbody(2800.0);
    if (gHouse && door == HOUSE_DOOR && !upper) {
      float late = uHour < 12.0 ? uHour + 24.0 : uHour;
      float share2 = mix(0.62, 0.33, smoothstep(22.2, 24.5, late));
      if (dice(21.0) < share2) {
        vec2 l = vec2(u - doorAt - 0.72, y - floor0 - 1.95);
        glow = lampOnWall(l, 0.4, 0.075) * grid;
        s.emissive += rect(l, vec2(0.06, 0.1), px) * tint * 0.9 * grid * uNight;
      }
      tint = blackbody(dice(22.0) < 0.75 ? 2750.0 : 4000.0);
    } else if (!gHouse && !upper && role != PARTY && (gKind >= K_BOX && gKind <= 26 || gKind == K_GARDEN)) {
      // Lamps that guard yards and stairs all night.
      float every = gKind == K_GARDEN ? 10.5 : 15.2, i = floor(u / every);
      float hgt = min(top - 0.7, gKind == K_GARDEN ? gnd + 5.2 : gnd + 6.2);
      if (hash11(i * 1.9 + wseed * 41.0) < (gKind == K_GARDEN ? 0.7 : 0.6) && len > 5.0 && (i + 0.5) * every < len) {
        vec2 l = vec2(u - (i + 0.5) * every, y - hgt);
        glow = lampOnWall(l, 0.55, 0.42) * (1.0 - smoothstep(-0.5, 0.35, l.y)) * grid;
        tint = blackbody(hash11(i + wseed * 13.0) < 0.7 ? 4600.0 : 2200.0);
        s.emissive += rect(l, vec2(0.17, 0.1), px) * tint * 1.4 * grid * uNight;
      }
    } else if (door == SERVICE_DOOR && !upper) {
      vec2 l = vec2(u - doorAt, y - gnd - 2.5);
      glow = lampOnWall(l, 0.4, 0.09) * (1.0 - smoothstep(-0.4, 0.3, l.y)) * grid * step(dice(23.0), 0.7);
    }
    if ((gStyle & FLOOD) != 0 && street) glow += 0.0085 * exp(-max(over - 4.0, 0.0) / 24.0) * (0.7 + 0.3 * cos(u * 1.6)) * grid;
    s.emissive += s.albedo * tint * glow * uNight;
  }
}

void main() {
  vec3 w = vWorld;
  vec3 N = vNormal;
  float dist = length(uCam - w);
  gBase = lo(vA.x) * 0.02 - 40.0;
  gSeed = b3(vB.x) / 255.0;
  gStyle = int(b3(vB.w));
  gKind = int(b3(vC.y));
  gHouse = gKind <= K_TRAILER || gKind == K_VILLA;
  gNear = 1.0 - smoothstep(30.0, 90.0, dist);
  gBend = vec2(0.0);
  float alpha = 1.0;
  Surface s;
  s.metal = 0.0; s.emissive = vec3(0.0); s.translucency = 0.0; s.ao = saturate(vAo);
  s.normal = N;
  s.rough = 0.85;
  float floor0 = hi(vA.x) / 50.0;
  s.height = max(w.y - gBase - floor0 * 0.5, 0.0);
  if (vMat != WALL) s.height = mix(s.height, max(s.height, ABOVE_ROOFS), smoothstep(7.0, 12.0, s.height));

  if (vMat == WALL) facade(s, w, dist);
  else if (vMat == FLAT || vMat == PITCHED) {
    vec3 c = colour(vA.w);
    int roof = int(b3(vA.z));
    bool fine = (vC.z & (128u << 8)) != 0u;
    float foot = dist * uPixel; // metres per pixel
    // The aerial picture adds what lies on a roof. It is dependable only where walls and shadows have been taken out.
    vec4 o = orthoAt(vec2(w.x, -w.z));
    float trust = (fine ? 0.8 : vMat == FLAT ? 0.22 : 0.0) * (1.0 - o.a) * (vMat == FLAT ? 1.0 : 0.6);
    if (roof == PARKDECK) trust = max(trust, 0.55 * (1.0 - o.a));
    c = mix(c, o.rgb, trust);
    float close = 1.0 - smoothstep(0.06, 0.3, foot);
    if (vMat == PITCHED) {
      vec2 down = normalize(N.xz + 1e-5), side = vec2(-down.y, down.x);
      float x = dot(w.xz, side), t = dot(w.xz, down) / max(N.y, 0.2); // along the eaves, down the slope
      vec2 rp = max(vec2(fwidth(x), fwidth(t)), vec2(0.004)); // a flat view of a roof squeezes its courses
      if (roof == SEAM || roof == CORRUGATED) {
        float every = roof == SEAM ? 0.42 : 0.18, k = 1.0 - smoothstep(0.18, 0.42, rp.x / every);
        float d = (fract(x / every + 0.5) - 0.5) * every;
        c *= 1.0 - 0.28 * stripes(x - 0.02, every, 0.02, rp.x);
        s.normal = normalize(N + vec3(side.x, 0.0, side.y) * k * (roof == SEAM ? 0.8 * (stripe(d - 0.012, 0.01, rp.x) - stripe(d + 0.012, 0.01, rp.x)) : 0.5 * sin(x / every * 2.0 * PI)));
        s.rough = 0.42;
        s.metal = 0.0;
        float rust = smoothstep(0.55, 0.75, cloudy(w.xz * 0.5 + gSeed * 30.0));
        if (roof == CORRUGATED) c = mix(c, vec3(0.17, 0.075, 0.04), rust * 0.55);
      } else if (roof == TILE) {
        float k = 1.0 - smoothstep(0.18, 0.42, max(rp.x / 0.25, rp.y / 0.33));
        c *= 1.0 - 0.4 * stripes(t - 0.03, 0.33, 0.03, rp.y) + 0.2 * k * (hash12(vec2(floor(x / 0.25), floor(t / 0.33))) - 0.5);
        s.normal = normalize(N + vec3(side.x, 0.0, side.y) * k * 0.7 * sin(x / 0.25 * 2.0 * PI));
        s.rough = 0.75;
      } else {
        // Shingles: courses, tabs of slightly different grey, and the streaks that algae draw in this climate.
        float k = 1.0 - smoothstep(0.18, 0.42, max(rp.x / 0.3, rp.y / 0.143));
        float row = floor(t / 0.143), tab = floor(x / 0.3 + 0.5 * mod(row, 2.0) + 0.37 * hash11(row));
        c *= 1.0 + close * 0.22 * (vnoise(vec2(x * 1.6, t * 2.8)) - 0.5);
        c *= 1.0 + k * 0.34 * (hash12(vec2(tab, row)) - 0.5) - 0.3 * stripes(t - 0.008, 0.143, 0.008, rp.y);
        float algae = smoothstep(0.5, 0.8, cloudy(vec2(x * 0.9 + gSeed * 40.0, t * 0.12)));
        c *= 1.0 - 0.3 * algae * step(0.35, dice(31.0)) * (N.z < 0.0 ? 1.0 : 0.35);
        s.rough = 0.93;
      }
    } else {
      float stain = cloudy(w.xz * 0.16 + gSeed * 20.0);
      c *= 1.0 + 0.16 * (1.0 - trust) * (stain - 0.47) * 2.0;
      if (roof == GRAVEL) { c *= 1.0 + close * 0.3 * (vnoise(w.xz * 9.0) - 0.5); s.rough = 0.95; }
      else if (roof == PARKDECK) { c *= 1.0 + close * 0.08 * (vnoise(w.xz * 5.0) - 0.5); s.rough = 0.9; }
      else {
        // Sheets of membrane, lapped every three metres.
        vec2 q = w.xz;
        float a = floor(dice(33.0) * 2.0);
        c *= 1.0 - 0.1 * close * stripes(a > 0.5 ? q.x : q.y, 3.05, 0.05, max(foot, 0.01));
        s.rough = 0.7;
      }
      // Rain stands in the hollows.
      float wet = uWet * smoothstep(0.5, 0.62, stain);
      s.rough = mix(s.rough, 0.06, wet);
      c *= 1.0 - 0.35 * wet;
    }
    s.albedo = c * (1.0 - 0.32 * uWet);
    s.rough = mix(s.rough, s.rough * 0.7, uWet);
    float cover = uSnow * smoothstep(0.35, 0.75, N.y);
    s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), cover);
    if (gKind == K_PARKING && vMat == FLAT && uNight > 0.0) {
      // Pole lamps on the top deck.
      vec2 q = (fract(w.xz / 24.0) - 0.5) * 24.0;
      s.emissive += s.albedo * blackbody(4000.0) * 0.004 * uNight * powerAt(w.xz) * 36.0 / (36.0 + dot(q, q)) * step(0.5, dice(34.0));
    }
  } else {
    vec3 trim = colour(vA.z), accent = colour(vB.z), wallC = colour(vA.y);
    float y = w.y - gBase;
    vec2 px = vec2(max(fwidth(vAlong), 1e-4), max(fwidth(w.y), 1e-4));
    // Boards and copings thinner than a pixel would sparkle as dashes: from afar they take the colour of the wall.
    float thin = smoothstep(0.1, 0.45, dist * uPixel);
    trim = mix(trim, vMat == ACCENT ? trim : wallC, 0.75 * thin);
    if (vMat == TRIM || vMat == RAIL) { s.albedo = trim; s.rough = 0.62; }
    else if (vMat == SOFFIT) { s.albedo = mix(trim, vec3(0.5), 0.2) * 0.9; s.rough = 0.8; }
    else if (vMat == PORCH) {
      // Ceilings of old porches are painted the pale blue that keeps wasps and spirits away.
      bool haint = (gKind <= K_TUDOR || gKind == K_VILLA) && dice(41.0) < 0.42;
      s.albedo = haint ? vec3(0.42, 0.58, 0.60) : trim * 0.9;
      s.rough = 0.7;
      float late = uHour < 12.0 ? uHour + 24.0 : uHour;
      if (dice(21.0) < mix(0.62, 0.33, smoothstep(22.2, 24.5, late))) s.emissive += s.albedo * blackbody(2750.0) * 0.0042 * uNight * powerAt(w.xz);
    } else if (vMat == CONCRETE) { s.albedo = vec3(0.40, 0.385, 0.35) * (0.9 + 0.2 * vnoise(w.xz * 2.0 + w.y * 3.0)); s.rough = 0.9; }
    else if (vMat == COPING) { s.albedo = mix(trim, vec3(0.42, 0.41, 0.39), 0.5 - 0.35 * thin) * (1.0 - 0.45 * thin); s.rough = 0.7; }
    else if (vMat == MACHINE) {
      vec3 c = mix(vec3(0.33, 0.34, 0.33), vec3(0.46, 0.45, 0.41), dice(42.0));
      s.rough = 0.55;
      if (gKind == 27) c = mix(vec3(0.68, 0.67, 0.63), wallC, 0.5);
      else if (N.y > 0.7) {
        // Fans under their guards, seen from the air.
        vec2 g = w.xz / 1.7, i = floor(g), q = (g - i - 0.5) * 1.7;
        float near0 = 1.0 - smoothstep(0.35, 1.0, dist * uPixel);
        float ring = 1.0 - smoothstep(0.52, 0.6, length(q));
        c *= 1.0 - near0 * ring * step(0.45, hash12(i + 3.1)) * (0.62 - 0.3 * (1.0 - smoothstep(0.1, 0.16, length(q))));
      } else {
        // Sheet metal panels, some of them louvres for the air.
        float i = floor(vAlong / 1.15), d = (fract(vAlong / 1.15) - 0.5) * 1.15;
        float louvre = step(0.5, hash12(vec2(i, floor(gSeed * 255.0)))) * stripe(d, 0.45, px.x);
        c *= 1.0 - 0.55 * louvre * mix(0.5, 1.0, stripes(w.y, 0.12, 0.035, px.y) * 1.6);
        c *= 1.0 - 0.4 * stripe(abs(d) - 0.575, 0.012, px.x);
      }
      s.albedo = c * (0.88 + 0.2 * vnoise(vec2(w.x + w.z, w.y) * 0.8));
    } else if (vMat == PLAIN) {
      float rough;
      vec3 T = normalize(vec3(N.z, 0.0, -N.x) + 1e-5); // level undersides, seen mirrored on wet streets, have no such direction
      int mat = int(b3(vA.y));
      if (mat == SIDING || mat == STUCCO || mat == PANEL || mat == SHEER) { mat = gHouse ? BRICK : STUCCO; if (gHouse) wallC = vec3(0.22, 0.11, 0.08); }
      s.albedo = wallMaterial(mat, wallC, trim, accent, vAlong, y, 3.0, 3.0, px, dist, rough);
      s.normal = normalize(N + T * gBend.x + vec3(0.0, gBend.y, 0.0));
      s.rough = rough;
    } else if (vMat == ACCENT) {
      float stripe0 = gKind == K_LOFT || gKind == 11 ? step(0.5, fract(vAlong / 0.5)) * step(dice(43.0), 0.4) : 0.0;
      s.albedo = mix(accent, vec3(0.75, 0.72, 0.66), stripe0);
      s.rough = 0.85;
      s.translucency = 0.35;
      if (gKind == 28) { s.albedo = mix(accent, vec3(0.8), 0.35); s.rough = 0.4; s.translucency = 0.0; s.emissive += s.albedo * 0.012 * uNight * powerAt(w.xz); }
    } else if (vMat == IRON || vMat == BARS) { s.albedo = vec3(0.035, 0.036, 0.036); s.rough = 0.55; }
    else if (vMat == GRATE) { s.albedo = vec3(0.09, 0.09, 0.088) * (0.7 + 0.3 * stripes(w.x + w.z, 0.12, 0.02, max(px.x, 0.01))); s.rough = 0.6; }
    else if (vMat == CANOPY) {
      // Fuel stations are the brightest corners of the city.
      s.albedo = vec3(0.78);
      vec2 q = (fract(w.xz / 3.6) - 0.5) * 3.6;
      float lamp = 1.0 - smoothstep(0.22, 0.3, max(abs(q.x), abs(q.y)));
      s.emissive += (lamp * 2.2 + 0.05) * blackbody(5200.0) * uNight * powerAt(w.xz);
    } else { s.albedo = vec3(0.02); s.rough = 0.08; }
#ifdef CLOSE
    // Slats cover part of a pixel: the samples of the antialiased picture do the rest.
    if (vMat == RAIL || vMat == BARS) alpha = stripes(vAlong, vMat == RAIL ? 0.115 : 0.11, vMat == RAIL ? 0.021 : 0.011, px.x);
#endif
    s.albedo *= 1.0 - 0.3 * uWet * max(N.y, 0.0);
    s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.5, 0.9, N.y));
  }
#ifdef CLOSE
  alpha *= 1.0 - smoothstep(uReach * 0.8, uReach * 0.98, dist);
#endif
  s.emissive += (1.0 - s.metal) * s.albedo * bounced(s.normal, s.ao);
  outColor = vec4(shadeSurface(s, w), alpha);
}
