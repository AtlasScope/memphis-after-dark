// Fireflies over the grass, moths round the lamps, and by day dragonflies at the water's edge and monarchs on their way.
// Two quads for each, placed by the time alone: whoever comes back to this minute finds them where they were.
#define MAD_NO_SHADE
#include <mad_common>
#include <mad_vertex>
#include <mad_lightmap>
#include <mad_ortho>
#include <mad_detail>
uniform highp sampler2D tLand; // height of the ground round the viewer, one texel for 4 m, wrapping round
uniform float uPixel, uFall;
uniform vec3 uKeyDir, uKeyColor;
uniform vec4 uMuch;            // fireflies, moths, dragonflies, monarchs: 0 to 1
uniform ivec4 uMany;           // moths, dragonflies, monarchs; fireflies along one side of each of two grids
uniform vec4 uBulbs[8];        // the lamps near by: place, and how strongly they burn
uniform vec4 uFlyers[42];      // dragonflies, then monarchs: place and heading, clockwise from north; all zero for none
out vec2 vP;                   // place in the quad
out vec3 vTint;                // exposed colour
flat out vec4 vForm;           // 0 light, 1 its glow on the ground, 2 body and 3 wings of a dragonfly, 4 wing of a butterfly; measures
const vec3 GLOW = vec3(0.88, 1.15, 0.03); // light of 562 nm, as far as a screen can show it
const float FLASH = 2.5e-5;               // kcd at the height of a flash, the brightest that was measured

float landAt(vec2 xz) {
  vec2 p = xz * 0.25;
  ivec2 i = ivec2(floor(p));
  vec2 f = p - vec2(i);
  float a = texelFetch(tLand, i & 63, 0).r, b = texelFetch(tLand, (i + ivec2(1, 0)) & 63, 0).r;
  float c = texelFetch(tLand, (i + ivec2(0, 1)) & 63, 0).r, d = texelFetch(tLand, (i + 1) & 63, 0).r;
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
void nothing() { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }
/** What fog and the x-ray leave of a small light. */
float through(vec3 w, float d) {
  return exp(-layerDepth(uCam.y - uFog.x, w.y - uFog.x, uHaze.w, d) * uHaze.z) * mix(1.0, mix(0.03, 1.6, uBelong), uLens.a);
}
/** A light that went from a to b while the eye looked. Returns the area it is spread over. */
float streak(vec3 a, vec3 b, float r) {
  vec3 m = 0.5 * (a + b), v = normalize(uCam - m), run = b - a;
  run -= v * dot(run, v);
  float l = length(run);
  vec3 x = l > 1e-4 ? run / l : normalize(cross(vec3(0.0, 1.0, 0.0), v)), y = cross(v, x);
  float half_ = 0.5 * l / r;
  vP = vec2(position.x * (half_ + 1.0), position.y);
  vForm = vec4(0.0, half_, 0.0, 0.0);
  gl_Position = toClip(m + (x * vP.x + y * vP.y) * r);
  return r * r * (0.296 + 1.01 * half_);
}
/** Light on something small and thin, seen from either side; exposed. */
vec3 lit(vec3 n, vec3 w) {
  float s = dot(n, uKeyDir);
  return uKeyColor * cloudShadeAt(w.xz) * uExposure * (max(s, 0.0) + 0.45 * max(-s, 0.0)) + skyIrradiance(n) * 0.75 + skyIrradiance(-n) * 0.25;
}

// ---- fireflies

/** Where one of them wanders: slowly, and never far from its patch of grass. */
vec2 stroll(float t, vec3 h) {
  return 2.1 * vec2(sin(t * (0.16 + 0.08 * h.x) + h.y * 40.0), sin(t * (0.14 + 0.09 * h.y) + h.z * 40.0)) + 0.7 * vec2(sin(t * 0.53 + h.z * 40.0), sin(t * 0.47 + h.x * 40.0));
}

void firefly(int i) {
  int near = uMany.w * uMany.w, ring = i < near ? 0 : 1, side = uMany.w;
  i -= ring * near;
  float space = ring == 0 ? 2.3 : 4.7, reach = float(side) * space * 0.5;
  vec2 cell = floor(uBendCenter.xz / space) + vec2(i % side, i / side) - float(side / 2), seed = cell + float(ring) * 977.0;
  vec3 h = hash32(seed + 0.5), g = hash32(seed + 171.5);
  // About one in seven is a female: she sits in the grass and answers the male next door two seconds after his flash
  bool female = g.x > 0.86;
  vec3 beat = female ? hash32(seed + vec2(1.5, 0.5)) : h;
  float every = 5.2 + 1.5 * beat.z, turn = (uTime - (female ? 2.1 : 0.0)) / every + beat.x * 7.0, slot = floor(turn), s = (turn - slot) * every;
  float lasts = female ? 0.35 : 0.48 + 0.14 * g.y;
  if (s > lasts + 0.42 || hash12(vec2(slot, beat.y * 91.0)) > 0.92) return;

  vec2 home = (cell + 0.15 + 0.7 * h.xy) * space, xz = home;
  float t = uTime, high = 0.14, before = max(s - 0.09, 0.0);
  vec3 a, b;
  if (!female) {
    // He dips, lights up, and climbs again while he shines: a J written in the air
    float t0 = t - s;
    vec2 step_ = stroll(t0 + 0.3, h) - stroll(t0 - 0.3, h), way = normalize(step_ + vec2(1e-3, 0.0));
    xz = home + stroll(t0, h);
    high = 0.42 + 0.75 * g.z * g.z;
    float x0 = min(before / lasts, 1.25), x1 = min(s / lasts, 1.25);
    a = vec3(way * 0.34 * sin(min(x0, 1.0) * 1.4), high - 0.2 * sin(min(x0 * 2.4, 3.14159)) * (1.0 - 0.5 * x0) + 0.46 * x0 * x0).xzy;
    b = vec3(way * 0.34 * sin(min(x1, 1.0) * 1.4), high - 0.2 * sin(min(x1 * 2.4, 3.14159)) * (1.0 - 0.5 * x1) + 0.46 * x1 * x1).xzy;
  } else a = b = vec3(0.0, high, 0.0);
  vec2 at = xz - uBendCenter.xz;
  float d = length(at), share = ring == 0 ? 1.0 - smoothstep(reach * 0.55, reach * 0.95, d) : smoothstep(30.0, 54.0, d) * (1.0 - smoothstep(reach * 0.75, reach * 0.97, d));
  if (share <= 0.0) return;

  vec2 en = vec2(xz.x, -xz.y);
  float y = landAt(xz);
  int code = groundCode(en);
  if (y < uWaterLevel + uFall + 0.4 || code == 4 || code > 7) return;
  if (code == 0 && orthoGrad(en, vec2(2.0, 0.0), vec2(0.0, 2.0)).a < 0.4) return;
  // Damp grass beside trees suits them best, and where lamps shine they do not find each other
  vec4 m = lightTexel(xz);
  float trees = smoothstep(0.04, 0.35, 1.0 - m.a), dark = 1.0 / (1.0 + luma(lampLight(m)) / 0.006);
  float chance = uMuch.x * dark * (code == 3 ? 0.55 : code == 2 ? 0.95 : 0.6 + 0.3 * trees) * (0.55 + 0.9 * vnoise(en * 0.035 + 7.0));
  share *= 1.0 - smoothstep(chance - 0.08, chance, g.y * 0.999);
  if (share <= 0.0) return;

  float shine = smoothstep(0.0, 0.1, s) * pow(1.0 - smoothstep(lasts - 0.2, lasts + 0.4, s), 1.6) * share * (female ? 0.45 : 0.7 + 0.5 * h.z);
  vec3 base = vec3(xz.x, y, xz.y), w = base + b;
  float away = max(distance(w, uCam), 0.3), px = away * uPixel, clear = through(w, away) * uExposure;
  if (position.z < 0.5) {
    // A dark eye finds a spark at a hundred metres that measures a hundredth of a pixel
    float area = streak(base + a, w, max(0.012, 3.0 * px));
    vTint = GLOW * min(FLASH * (1.0 + min(away / 30.0, 3.0)) * shine / area * clear, 14.0);
  } else {
    // Its light on the grass below. Fifty times what a meter would find: eyes used to the dark see it, the exposure of a city does not
    float r = 1.5;
    vec2 q = position.xy * r;
    vP = q;
    vForm = vec4(1.0, b.y, r, 0.0);
    vTint = GLOW * vec3(0.075, 0.115, 0.04) / PI * FLASH * 50.0 * shine * clear;
    if (away > 45.0) return;
    vec2 p = w.xz + q;
    gl_Position = toClip(vec3(p.x, landAt(p) + 0.05, p.y));
  }
}

// ---- moths

vec3 circling(float t, float r, vec3 h) {
  float w = 1.7 / r * (0.8 + 0.5 * h.y);
  w *= h.z < 0.5 ? -1.0 : 1.0;
  return r * vec3(sin(w * t + h.x * 40.0) + 0.45 * sin(2.3 * w * t + h.y * 40.0), 0.55 * sin(1.43 * w * t + h.z * 40.0) + 0.3 * sin(3.1 * w * t + h.x * 9.0) - 0.45, cos(w * t + h.x * 40.0) + 0.45 * sin(1.87 * w * t + h.z * 17.0));
}
void moth(int i) {
  int k = i % uMany.x;
  vec4 bulb = uBulbs[i / uMany.x];
  if (bulb.w <= 0.0) return;
  float own = hash12(bulb.xz * 0.37), away = distance(bulb.xyz, uCam);
  if (float(k) + 0.5 > float(uMany.x) * uMuch.y * (0.25 + 0.95 * own)) return;
  vec3 h = hash32(vec2(float(k) + 1.5, own * 997.0));
  float r = 0.16 + 0.75 * h.x * h.y;
  vec3 b = bulb.xyz + circling(uTime, r, h), a = bulb.xyz + circling(uTime - 0.03, r, h);
  float px = away * uPixel, size = 0.008 + 0.006 * h.z, gap = max(distance(b, bulb.xyz), 0.1);
  if (position.z > 0.5) return;
  float area = streak(a, b, max(size * 1.8, 2.4 * px));
  vec3 L = vec3(0.34, 0.30, 0.24) / PI * uLampColor * bulb.w / (gap * gap) * uExposure;
  L *= min(1.0, 5.0 / max(L.r, 1e-3)) * (0.7 + 0.3 * sin(uTime * 150.0 + h.x * 40.0));
  vTint = L * min(size * size * 2.2 / area, 1.0) * through(b, away) * powerAt(bulb.xz) * (1.0 - smoothstep(26.0, 38.0, away));
}

// ---- by day: where they are is worked out in Fireflies.ts

void dragonfly(int i) {
  vec4 one = uFlyers[i];
  float d = length(one.xz - uBendCenter.xz), fade = 1.0 - smoothstep(16.0, 22.0, d), h = hash11(float(i) * 1.7 + 0.3);
  if (one.w == 0.0 || fade <= 0.0) return;
  vec3 w = one.xyz, ahead_ = vec3(sin(one.w), 0.0, -cos(one.w)), right = vec3(cos(one.w), 0.0, sin(one.w)), v = uCam - w;
  float px = length(v) * uPixel;
  vP = position.xy;
  if (position.z < 0.5) {
    vec3 side = normalize(cross(ahead_, v));
    float wide = max(0.0036, 0.8 * px);
    vForm = vec4(2.0, fade * min(0.0036 / wide, 1.0), h, 0.0);
    // Powder blue skimmers and dark ones
    vTint = applyAtmosphere(mix(vec3(0.14, 0.27, 0.42), vec3(0.10, 0.09, 0.05), step(0.55, h)) / PI * lit(vec3(0.0, 1.0, 0.0), w), w);
    gl_Position = toClip(w + ahead_ * position.x * 0.035 + side * position.y * wide);
  } else {
    vForm = vec4(3.0, fade * 0.24, 0.0, 0.0);
    vTint = applyAtmosphere(vec3(0.5) / PI * lit(vec3(0.0, 1.0, 0.0), w), w);
    gl_Position = toClip(w + ahead_ * (0.012 - position.y * 0.026) + right * position.x * 0.048 + vec3(0.0, 0.004, 0.0));
  }
}

void monarch(int i) {
  vec4 one = uFlyers[uMany.y + i];
  vec3 h = hash32(vec2(float(i) + 11.5, 3.5));
  float t = uTime, fade = 1.0 - smoothstep(75.0, 110.0, length(one.xz - uBendCenter.xz));
  vec2 f = vec2(sin(one.w), -cos(one.w));
  if (one.w == 0.0 || fade <= 0.0) return;
  // A few beats, then it sails with its wings held up in a shallow V
  float sail = smoothstep(-0.1, 0.3, sin(t * 0.83 + h.x * 40.0) + 0.4 * sin(t * 1.9 + h.z * 40.0)), beat = sin(t * 56.0 + h.y * 40.0), up = mix(0.45 + 0.85 * beat, 0.36, sail);
  vec3 w = one.xyz - vec3(0.0, 0.05 * beat * (1.0 - sail), 0.0);
  float away = distance(w, uCam), px = away * uPixel, wide = max(1.0, 1.1 * px / 0.05), hand = position.z * 2.0 - 1.0;
  float bank = 0.25 * sin(t * 0.61 + h.y * 40.0);
  vec3 ahead_ = vec3(f.x, 0.0, f.y), right = normalize(vec3(-f.y, bank, f.x)), top = cross(right, ahead_);
  vec3 out_ = right * hand * cos(up) + top * sin(up), n = top * cos(up) - right * hand * sin(up);
  vP = vec2(position.x * 0.5 + 0.5, position.y);
  vForm = vec4(4.0, fade / (wide * wide), 0.0, 0.0);
  vTint = applyAtmosphere(lit(dot(n, uCam - w) > 0.0 ? n : -n, w) / PI, w);
  gl_Position = toClip(w + (out_ * vP.x * 0.05 - ahead_ * vP.y * 0.036) * wide);
}

void main() {
  nothing();
  vP = vec2(0.0);
  vTint = vec3(0.0);
  vForm = vec4(0.0);
  int i = gl_InstanceID;
  if (i < uMany.x * 8) { moth(i); return; }
  i -= uMany.x * 8;
  if (i < uMany.y) { dragonfly(i); return; }
  i -= uMany.y;
  if (i < uMany.z) { monarch(i); return; }
  firefly(i - uMany.z);
}
