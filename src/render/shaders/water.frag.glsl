// The Mississippi: turbid, fast, patchy. Four bands of wind waves travel at their own speeds on a
// surface that upwelling and shear keep smoothing and roughening. Reflections come from a mirrored
// render of the city, spread by whatever part of the wave slopes a pixel cannot resolve.
#include <mad_surface>
#include <mad_shore>
uniform sampler2D tWaves;
uniform sampler2D tCurrents; // R silt, G smoothness, BA tilt
uniform vec4 uScroll;        // how far each band has travelled, in tiles
uniform vec4 uBand;          // slope strength of each band
uniform vec2 uWaveDir;       // direction the wind waves run, world xz
uniform sampler2D tReflect;
uniform mat4 uReflectMat;
uniform vec4 uReflect;     // x enabled, y -, z pixel angle, w target distance
uniform highp sampler2D tReflectDepth;
uniform vec3 uReflectDepth; // turns depth back into metres: two terms of the mirror's projection, 1 where depth runs backwards
uniform sampler2D tFlow;   // RG velocity (m/s, biased), B broken water; low water in the lower half, high water in the upper
uniform vec4 uFlowRect;    // minimum east and north, one over width and height
uniform vec4 uFlowInfo;    // x speed scale, y default speed, z maps ready, w share of the high-water field
uniform vec3 uHarbour;     // colour of slack, settled water
uniform float uRain;
uniform sampler2D tWake;      // R turbulence, G foam, B height in three nested squares; the fourth holds cool and warm deck light
uniform vec4 uWakeTiles[4];   // east and north of the middle of each square, half width, 1 when it is used (first: 2 when seen from low and near)

/** Value noise in x, its slope in yz. */
vec3 bumps(vec2 p) {
  vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f), du = 6.0 * f * (1.0 - f);
  float a = hash12(i), b = hash12(i + vec2(1, 0)), c = hash12(i + vec2(0, 1)), k = a - b - c + hash12(i + vec2(1, 1));
  return vec3(a + (b - a) * u.x + (c - a) * u.y + k * u.x * u.y, du * (vec2(b, c) - a + k * u.yx));
}

/** Water beaten by propellers: billows of four sizes. Slope in xy, height in z, 0..1. What is finer than the pixel drops out. */
vec3 chop(vec2 p, float pixel) {
  const vec4 SIZE = vec4(1.9, 0.85, 0.38, 0.17), SHARE = vec4(0.24, 0.29, 0.27, 0.20);
  p += 1.1 * vec2(vnoise(p * 0.45), vnoise(p.yx * 0.45 + 7.0));
  vec3 sum = vec3(0.0);
  for (int i = 0; i < 4; i++) {
    vec3 n = bumps(p / SIZE[i] + float(i) * vec2(7.3, 12.1));
    // Froth has rounded backs: a hard crease along the crests would look like broken ice.
    float s = 2.0 * n.x - 1.0, r = sqrt(s * s + 0.022), keep = saturate(1.6 - pixel / (SIZE[i] * 0.55));
    sum += SHARE[i] * vec3(-2.0 * s / r * n.yz * keep, mix(0.64, 1.09 - r, keep));
  }
  return sum;
}

/** Height of a wash above the river, metres, where one of the two finer squares shows it. */
float swell(vec2 en) {
  for (int k = 0; k < 2; k++) {
    vec2 q = (en - uWakeTiles[k].xy) / uWakeTiles[k].z;
    if (max(abs(q.x), abs(q.y)) < 0.98) return textureLod(tWake, (q * 0.5 + 0.5 + vec2(k, 0)) * 0.5, 0.0).b;
  }
  return 0.0;
}

/**
 * The wash of a line boat stands up to a metre high, so from a low eye its crests hide the water behind them. Follows the line
 * of sight down to a place on the river and returns how many metres before it a crest comes first.
 */
float crestBefore(vec2 en, vec2 back, float climb, float dist) {
  float reach = min(min(1.0 / max(climb, 0.001), 110.0), dist * 0.9);
  int n = int(clamp(reach / 2.4, 2.0, 26.0));
  float stride = reach / float(n), at = reach, clear = reach * climb - swell(en + back * reach), older = clear;
  for (int i = 0; i < n; i++) {
    float next = at - stride, gap = next * climb - swell(en + back * next);
    if (gap < 0.0) {
      // Between the last two looks: one more in the middle of the guess is enough.
      float guess = mix(at, next, saturate(clear / max(clear - gap, 0.0001))), left = guess * climb - swell(en + back * guess);
      return left < 0.0 ? mix(at, guess, saturate(clear / max(clear - left, 0.0001))) : mix(guess, next, saturate(left / max(left - gap, 0.0001)));
    }
    // The top of a crest may fall between two looks: a curve through the last three finds it, or its outline would be dotted.
    float bend = 0.5 * (older + gap) - clear, lean = 0.5 * (gap - older), top = lean * lean - 4.0 * bend * clear;
    if (bend > 0.0 && top > 0.0 && abs(lean) < 2.0 * bend) return at + stride * (lean + sqrt(top)) / (2.0 * bend);
    older = clear; at = next; clear = gap;
  }
  return 0.0;
}

/** Boat wakes at a place, turbulence, foam and slope: the finest square that has it, passing into the next one toward its edge or where it gets too fine. */
vec4 wakeAt(vec2 en, float across, out vec2 glow) {
  vec4 sum = vec4(0.0);
  float left = 1.0;
  glow = vec2(0.0);
  for (int k = 0; k < 4; k++) {
    vec4 t = uWakeTiles[k];
    vec2 q = (en - t.xy) / t.z;
    float e = max(abs(q.x), abs(q.y));
    if (t.w < 0.5 || e > 0.99) continue;
    vec2 uv = (q * 0.5 + 0.5 + vec2(k & 1, k >> 1)) * 0.5;
    vec4 v = textureLod(tWake, uv, 0.0);
    if (k == 3) { glow = v.rg * (1.0 - smoothstep(0.8, 0.99, e)); break; }
    float has = left * (1.0 - smoothstep(0.86, 0.99, e));
    if (k < 2) has *= 1.0 - smoothstep(0.02, 0.06, across / t.z);
    if (v.r + v.g + abs(v.b) > 0.0) {
      float metres = 8.0 * t.z / float(textureSize(tWake, 0).x); // two pixels of the square
      v.ba = vec2(textureLodOffset(tWake, uv, 0.0, ivec2(1, 0)).b - textureLodOffset(tWake, uv, 0.0, ivec2(-1, 0)).b,
                  textureLodOffset(tWake, uv, 0.0, ivec2(0, -1)).b - textureLodOffset(tWake, uv, 0.0, ivec2(0, 1)).b) / metres;
    }
    sum += v * has;
    left -= has;
  }
  return sum;
}
uniform vec3 uMud;
in vec3 vWorld;
out vec4 outColor;

const vec4 TILE = vec4(6.6, 17.0, 44.0, 127.0); // metres covered by one copy of the wave texture, per band

mat2 turn(float a) { float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }

/** Mean slope (xy) and mean squared slope (z) of one band over the pixel. `from` is the corner of the pattern to begin at. */
vec3 band(vec2 p, vec2 dx, vec2 dy, mat2 r, float size, vec2 from, float travel, float gain) {
  vec4 s = textureGrad(tWaves, (p * r) / size + from - vec2(travel, 0.0), (dx * r) / size, (dy * r) / size);
  return vec3(r * s.xy * gain, s.z * gain * gain);
}

/** Two half-offset copies of a pattern carried downstream; fading between them hides each restart. */
float advect(vec2 p, vec2 vel, float period, out vec2 a0, out vec2 a1) {
  float f0 = fract(uTime / period), f1 = fract(uTime / period + 0.5);
  a0 = p - vel * (f0 - 0.5) * period;
  a1 = p - vel * (f1 - 0.5) * period + vec2(371.0, 113.0);
  return 1.0 - abs(2.0 * f0 - 1.0);
}

/** Where in the wave pattern a restart begins (xy) and how far its waves turn aside (z). Eight hours of restarts, then again. */
vec3 cut(float n) { n = mod(n, 3600.0); return vec3(hash12(vec2(n, 3.0)), hash12(vec2(n, 11.0)), hash12(vec2(n, 23.0)) - 0.5); }

void main() {
  vec3 world = vWorld;
  vec2 p = world.xz;
  vec3 toCam = uCam - world;
  float dist = length(toCam);
  vec3 V = toCam / dist;
  vec2 dx = dFdx(p), dy = dFdy(p);

  // Current: direction and speed from the solved flow field.
  vec2 en = vec2(p.x, -p.y);
  vec2 vel = vec2(-0.25, 1.0) * uFlowInfo.y;
  float turb = 0.0, slack = 0.0, overbank = 0.0;
#ifdef STILL
  vel = vec2(0.02, 0.01);
  slack = 1.0;
#else
  if (uFlowInfo.z > 0.5) {
    // Levees and high ground: the river stands here only once it has found a way in.
    // Close by, the ground itself draws the waterline; from afar this map does, on both sides of it.
    float arrival = arrivalAt(en);
    if (!riverShows(en, V, dist, uCam.y - world.y, mapRules(dist))) discard;
    overbank = smoothstep(2.0, 6.0, arrival);
    vec2 fuv = (en - uFlowRect.xy) * uFlowRect.zw;
    vec2 edge = abs(fuv - 0.5);
    float in_ = 1.0 - smoothstep(0.47, 0.5, max(edge.x, edge.y));
    if (in_ > 0.0) {
      vec3 lo = texture(tFlow, vec2(fuv.x, clamp(fuv.y, 0.002, 0.998) * 0.5)).rgb;
      vec3 hi = texture(tFlow, vec2(fuv.x, clamp(fuv.y, 0.002, 0.998) * 0.5 + 0.5)).rgb;
      vec3 f = mix(lo, hi, uFlowInfo.w);
      vec2 v = (f.rg * 255.0 - 128.0) * (4.0 / 127.0);
      vel = mix(vel, vec2(v.x, -v.y) * uFlowInfo.x, in_);
      turb = max(f.b, 0.0) * in_;
    }
    slack = 1.0 - smoothstep(0.08, 0.5, length(vel));
  }
#endif

  vec2 deckLight;
  float across = length(max(abs(dx), abs(dy)));
  if (uWakeTiles[0].w > 1.5 && V.y < 0.35) {
    float run = length(V.xz);
    world += V * (crestBefore(en, vec2(V.x, -V.z) / run, V.y / run, dist) / run);
    p = world.xz;
  }
  // The face of a wave is never seen as slantingly as the level river.
  vec4 wk = wakeAt(vec2(p.x, -p.y), min(across, dist * uPixel / 0.12), deckLight);

  // Upwelling and shear, drawn out along the stream. The larger the pattern, the longer it lasts.
  const vec2 LONG = vec2(1.0, 0.5);
  vec2 a0, a1;
  float w0 = advect(p, vel, 96.0, a0, a1);
  vec4 c0 = mix(texture(tCurrents, a1 * LONG / 170.0), texture(tCurrents, a0 * LONG / 170.0), w0);
  w0 = advect(p, vel, 320.0, a0, a1);
  vec4 c1 = mix(texture(tCurrents, a1.yx * vec2(0.45, 1.0) / 640.0 + 0.37), texture(tCurrents, a0.yx * vec2(0.45, 1.0) / 640.0 + 0.37), w0);
  float smoothness = saturate(c0.g * 0.72 + c1.g * 0.42 - 0.07);
  float ripple = mix(1.32, 0.52, smoothness * smoothness * (3.0 - 2.0 * smoothness)) * (1.0 + turb * 0.9) * (1.0 - 0.35 * slack);
  float beaten = saturate(wk.g * 1.4);
  ripple *= 1.0 - 0.7 * saturate(wk.r) * (1.0 - beaten);

  // Short waves live for seconds. Each stretch of river starts its copies at its own time, and every start takes another cut of
  // the pattern and another direction: moonlight would show the grid if all copies were alike.
  float when = uTime / 8.0 + 3.0 * vnoise(p / 140.0), f0 = fract(when), f1 = fract(when + 0.5);
  a0 = p - vel * (f0 - 0.5) * 8.0;
  a1 = p - vel * (f1 - 0.5) * 8.0 + vec2(371.0, 113.0);
  w0 = 1.0 - abs(2.0 * f0 - 1.0);
  float w1 = 1.0 - w0;
  vec3 k0 = cut(floor(when)), k1 = cut(floor(when + 0.5) + 1800.0);
  float base = atan(uWaveDir.y, uWaveDir.x);
  mat2 r2 = turn(base + 0.18), r3 = turn(base - 0.75);
  vec3 s0 = band(a0, dx, dy, turn(base + 0.35 + 0.7 * k0.z), TILE.x, k0.xy, uScroll.x, uBand.x * ripple) * w0
          + band(a1, dx, dy, turn(base + 0.35 + 0.7 * k1.z), TILE.x, k1.xy, uScroll.x, uBand.x * ripple) * w1;
  vec3 s1 = band(a0, dx, dy, turn(base - 0.42 - 0.6 * k0.z), TILE.y, k0.yx, uScroll.y, uBand.y * ripple) * w0
          + band(a1, dx, dy, turn(base - 0.42 - 0.6 * k1.z), TILE.y, k1.yx, uScroll.y, uBand.y * ripple) * w1;
  vec2 sway = (c1.rg - 0.5) * vec2(26.0, 19.0);
  vec3 s2 = band(p + sway, dx, dy, r2, TILE.z, vec2(0.0), uScroll.z, uBand.z);
  vec3 s3 = band(p - sway.yx, dx, dy, r3, TILE.w, vec2(0.0), uScroll.w, uBand.w);
  // Cross-fading two copies lowers the slopes a little in the middle of the blend; make that up.
  float keep = 1.0 / sqrt(w0 * w0 + w1 * w1);
  s0.xy *= keep; s1.xy *= keep;
  vec2 slope = s0.xy + s1.xy + s2.xy + s3.xy;
  float m2 = s0.z + s1.z + s2.z + s3.z;
  float resolved = dot(s0.xy, s0.xy) + dot(s1.xy, s1.xy) + dot(s2.xy, s2.xy) + dot(s3.xy, s3.xy);
  // What the pixel averages over, plus ripples finer than the texture and rain.
  float var = max(m2 - resolved, 0.0) + 0.0012 * ripple * ripple + uRain * 0.012 + wk.r * 0.003 + beaten * 0.04;
  slope += (c0.ba - 0.5) * 0.05 * (0.15 + min(length(vel), 2.5) * 0.6 + turb) + wk.ba;
  // The far side of a wake crest is hidden from the eye: its rim is seen at a slant, and mirrors what stands beyond it.
  slope -= V.xz * max(dot(slope, V.xz) - 0.5 * V.y, 0.0) * smoothstep(0.02, 0.12, length(wk.ba)) / max(dot(V.xz, V.xz), 1e-4);
  float wash = 0.0;                      // share of the pixel that foam covers
  vec3 beat = vec3(0.0, 0.0, 0.82);      // slope and height of the chop under it
  if (wk.g > 0.004) {
    // White gathers on the crests of the chop and thins out down their sides. With less of it only the highest strings are left.
    float pixel = sqrt(length(dx) * length(dy)), high = 0.95 - 0.70 * pow(max(wk.g, 0.0), 0.9);
    beat = mix(chop(a1, pixel), chop(a0, pixel), w0);
    float web = beat.z * 0.8 + 0.2 * mix(vnoise(a1 * 0.7 + 31.0), vnoise(a0 * 0.7 + 31.0), w0);
    wash = mix(smoothstep(0.1, 1.12, wk.g) * 0.95, pow(smoothstep(high - 0.13, high + 0.25, web), 1.25), saturate(1.6 - pixel / 0.55));
    slope += beat.xy * 0.17 * max(beaten, 0.8 * smoothstep(0.5, 1.0, wk.r));
  }

  vec3 N = normalize(vec3(-slope.x, 1.0, -slope.y));
  float nv = max(dot(N, V), 0.015);
  float sigma = sqrt(var * 0.5); // spread along one axis
  float F = 0.02 + 0.98 * pow(max(1.0 - nv, 0.0), 5.0) / (1.0 + 13.0 * sigma * (1.0 - nv));

  // Reflection: taps spread along the line of sight. Slopes that lean away from the viewer show less of themselves.
  vec2 toward = normalize(V.xz + 1e-5);
  // Waves draw a lamp out into a column: long towards the eye, and the lower one looks the slimmer. Each tap reaches to the next.
  vec2 blur = max(vec2(2.4 * max(V.y, 0.02), 8.0 / float(TAPS)) * sigma / uReflect.z, 1.0);
  vec3 refl = vec3(0.0);
  float wsum = 0.0, here = (uReflectMat * vec4(world, 1.0)).w;
  for (int i = 0; i < TAPS; i++) {
    float g = ((float(i) + 0.5) / float(TAPS) * 2.0 - 1.0) * 2.0;
    vec2 sl = slope - toward * g * sigma;
    vec3 n = normalize(vec3(-sl.x, 1.0, -sl.y));
    float seen = max(dot(n, V), 0.0) / n.y;
    float w = exp(-0.5 * g * g) * seen + 1e-5;
    vec3 r = reflect(-V, n);
    r.y = abs(r.y) + 0.002;
    r = normalize(r);
    vec3 c = throughFog(envRadiance(r, 0.06 + sigma * 1.2), r);
#ifndef STILL
    if (uReflect.x > 0.5) {
      vec4 q = uReflectMat * vec4(world + r * uReflect.w, 1.0);
      vec2 uv = q.xy / q.w * 0.5 + 0.5;
      vec2 ed = abs(uv - 0.5);
      float inside = (1.0 - smoothstep(0.46, 0.5, ed.x)) * (1.0 - smoothstep(0.46, 0.5, ed.y)) * step(0.0, q.w);
      if (inside > 0.0) {
        // What stands nearer than this spot, a boat in front of it, cannot be mirrored here.
        float d = textureLod(tReflectDepth, uv, 0.0).r;
        float metres = uReflectDepth.y / ((uReflectDepth.z > 0.5 ? d : d * 2.0 - 1.0) + uReflectDepth.x);
        inside *= smoothstep(0.9, 1.0, metres / here);
        vec2 texel = blur / vec2(textureSize(tReflect, 0));
        c = mix(c, textureGrad(tReflect, uv, vec2(texel.x, 0.0), vec2(0.0, texel.y)).rgb, inside);
      }
    }
#endif
    refl += c * w; wsum += w;
  }
  refl /= wsum;

  // Direct sun or moon glitter, Beckmann slopes.
  vec3 H = normalize(V + uKeyDir);
  float sh = uKeyDir.y > 0.0 ? keyShadow(world, vec3(0.0, 1.0, 0.0)) * uCloudShadow : 0.0;
  float glint = 0.0;
  if (sh > 0.0) {
    vec2 dS = vec2(H.x / H.y, H.z / H.y) - vec2(N.x / N.y, N.z / N.y);
    float v2 = max(var, 0.0009);
    float D = exp(-dot(dS, dS) / v2) / (PI * v2 * squared(H.y * H.y));
    float Fh = 0.02 + 0.98 * pow(1.0 - saturate(dot(V, H)), 5.0);
    glint = D * Fh / (4.0 * max(nv, 0.08));
  }
  vec3 spec = uKeyColor * glint * sh * uExposure;

  // Light scattered back out of the silt, a little lighter where the river wells up.
  vec3 E = skyIrradiance(vec3(0.0, 1.0, 0.0)) + uKeyColor * max(uKeyDir.y, 0.0) * sh * uExposure;
  vec4 lamps = lightTexel(p);
  E += (lampLight(lamps) + warmLight(lamps) * vec3(1.0, 0.78, 0.52)) * uExposure * powerAt(p);
  E += (deckLight.x * vec3(0.92, 1.0, 1.02) + deckLight.y * vec3(1.0, 0.72, 0.42)) * uExposure;
  for (int i = 0; i < 2; i++) {
    if (uBeamAt[i].w <= 0.0) continue; // searchlights of tows
    vec3 to = uBeamAt[i].xyz - world;
    float r2 = dot(to, to);
    to /= sqrt(r2);
    E += vec3(0.86, 0.95, 1.10) * uBeamAt[i].w * smoothstep(uBeamTo[i].w, 1.0, dot(-to, uBeamTo[i].xyz)) / r2 * max(to.y, 0.0) * uExposure;
  }
  float silt = ((c0.r - 0.5) * 0.22 + (c1.r - 0.5) * 0.26) * (1.0 - slack);
  vec3 body = mix(uMud, mix(uHarbour, uMud * 0.8, overbank * 0.75), slack) * (1.0 + silt + 0.25 * wk.r + 0.2 * turb) * mix(vec3(1.0), vec3(1.05, 1.0, 0.93), saturate(silt * 2.0 + 0.5)) * E / PI;
  // Air beaten into the water lightens it, and the troughs of the chop lie in their own shade.
  float milk = saturate(wk.g * 1.2), shade = 0.36 + 0.78 * beat.z;
  body = mix(body, vec3(0.33, 0.285, 0.215) * E / PI, 0.8 * milk) * mix(1.0, shade, milk);
  float foam = saturate(wash + turb * 0.22 * smoothstep(0.62, 0.95, c0.r + (c1.g - 0.5) * 0.3));
  float white = max(foam * 0.7, wash * 0.95);
  vec3 crest = normalize(vec3(-slope.x - beat.x * 0.36, 1.0, -slope.y - beat.y * 0.36));
  vec3 Ef = E * (0.72 + 0.28 * crest.y) + uKeyColor * (max(dot(crest, uKeyDir), 0.0) - max(uKeyDir.y, 0.0)) * sh * uExposure;
  vec3 col = mix(body, mix(vec3(0.42, 0.365, 0.28), vec3(0.70, 0.665, 0.59), wash) * max(Ef, E * 0.2) / PI * shade, white);
  // Bubbles and their film break the mirror up between the flecks, too.
  F *= 1.0 - 0.8 * milk;
  col = col * (1.0 - F * (1.0 - wash)) + refl * F * (1.0 - white) + spec * (1.0 - foam) * (1.0 - 0.8 * milk);
  outColor = vec4(applyAtmosphere(col, world), 1.0);
}
