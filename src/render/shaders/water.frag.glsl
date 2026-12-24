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
uniform vec4 uReflect;     // x enabled, y mip count, z pixel angle, w target distance
uniform sampler2D tFlow;   // RG velocity (m/s, biased), B broken water; low water in the lower half, high water in the upper
uniform vec4 uFlowRect;    // minimum east and north, one over width and height
uniform vec4 uFlowInfo;    // x speed scale, y default speed, z maps ready, w share of the high-water field
uniform vec3 uHarbour;     // colour of slack, settled water
uniform float uRain;
uniform sampler2D tWake;   // R turbulence, G foam, BA slope
uniform vec4 uWakeRect;
uniform vec3 uMud;
in vec3 vWorld;
out vec4 outColor;

const vec4 TILE = vec4(4.3, 11.0, 29.0, 83.0); // metres covered by one copy of the wave texture, per band

mat2 turn(float a) { float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }

/** Mean slope (xy) and mean squared slope (z) of one band over the pixel. */
vec3 band(vec2 p, vec2 dx, vec2 dy, mat2 r, float size, float travel, float gain) {
  vec4 s = textureGrad(tWaves, (p * r) / size - vec2(travel, 0.0), (dx * r) / size, (dy * r) / size);
  return vec3(r * s.xy * gain, s.z * gain * gain);
}

/** Two half-offset copies of a pattern carried downstream; fading between them hides each restart. */
float advect(vec2 p, vec2 vel, float period, out vec2 a0, out vec2 a1) {
  float f0 = fract(uTime / period), f1 = fract(uTime / period + 0.5);
  a0 = p - vel * (f0 - 0.5) * period;
  a1 = p - vel * (f1 - 0.5) * period + vec2(371.0, 113.0);
  return 1.0 - abs(2.0 * f0 - 1.0);
}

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
    if (arrival > uWaterLevel + (dist * uPixel > mix(0.18, 0.34, hash12(gl_FragCoord.xy)) ? 0.0 : 1.0)) discard;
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

  vec4 wk = vec4(0.0);
  vec2 wuv = (vec2(p.x, -p.y) - uWakeRect.xy) * uWakeRect.zw;
  float wedge = max(abs(wuv.x - 0.5), abs(wuv.y - 0.5));
  if (wedge < 0.5) wk = texture(tWake, wuv) * (1.0 - smoothstep(0.46, 0.5, wedge));

  // Upwelling and shear, drawn out along the stream. The larger the pattern, the longer it lasts.
  const vec2 LONG = vec2(1.0, 0.5);
  vec2 a0, a1;
  float w0 = advect(p, vel, 96.0, a0, a1);
  vec4 c0 = mix(texture(tCurrents, a1 * LONG / 170.0), texture(tCurrents, a0 * LONG / 170.0), w0);
  w0 = advect(p, vel, 320.0, a0, a1);
  vec4 c1 = mix(texture(tCurrents, a1.yx * vec2(0.45, 1.0) / 640.0 + 0.37), texture(tCurrents, a0.yx * vec2(0.45, 1.0) / 640.0 + 0.37), w0);
  float smoothness = saturate(c0.g * 0.72 + c1.g * 0.42 - 0.07);
  float ripple = mix(1.32, 0.52, smoothness * smoothness * (3.0 - 2.0 * smoothness)) * (1.0 + turb * 0.9) * (1.0 - 0.35 * slack);
  ripple *= 1.0 - 0.7 * saturate(wk.r);

  w0 = advect(p, vel, 16.0, a0, a1);
  float w1 = 1.0 - w0;
  float base = atan(uWaveDir.y, uWaveDir.x);
  mat2 r0 = turn(base + 0.35), r1 = turn(base - 0.42), r2 = turn(base + 0.18), r3 = turn(base - 0.75);
  vec3 s0 = band(a0, dx, dy, r0, TILE.x, uScroll.x, uBand.x * ripple) * w0 + band(a1, dx, dy, r0, TILE.x, uScroll.x, uBand.x * ripple) * w1;
  vec3 s1 = band(a0, dx, dy, r1, TILE.y, uScroll.y, uBand.y * ripple) * w0 + band(a1, dx, dy, r1, TILE.y, uScroll.y, uBand.y * ripple) * w1;
  vec3 s2 = band(p, dx, dy, r2, TILE.z, uScroll.z, uBand.z);
  vec3 s3 = band(p, dx, dy, r3, TILE.w, uScroll.w, uBand.w);
  // Cross-fading two copies lowers the slopes a little in the middle of the blend; make that up.
  float keep = 1.0 / sqrt(w0 * w0 + w1 * w1);
  s0.xy *= keep; s1.xy *= keep;
  vec2 slope = s0.xy + s1.xy + s2.xy + s3.xy;
  float m2 = s0.z + s1.z + s2.z + s3.z;
  float resolved = dot(s0.xy, s0.xy) + dot(s1.xy, s1.xy) + dot(s2.xy, s2.xy) + dot(s3.xy, s3.xy);
  // What the pixel averages over, plus ripples finer than the texture and rain.
  float var = max(m2 - resolved, 0.0) + 0.0012 * ripple * ripple + uRain * 0.012 + wk.r * 0.003;
  slope += (c0.ba - 0.5) * 0.05 * (0.15 + min(length(vel), 2.5) * 0.6 + turb) + wk.ba;

  vec3 N = normalize(vec3(-slope.x, 1.0, -slope.y));
  float nv = max(dot(N, V), 0.015);
  float sigma = sqrt(var * 0.5); // spread along one axis
  float F = 0.02 + 0.98 * pow(1.0 - nv, 5.0) / (1.0 + 13.0 * sigma * (1.0 - nv));

  // Reflection: taps spread along the line of sight. Slopes that lean away from the viewer show less of themselves.
  vec2 toward = normalize(V.xz + 1e-5);
  float jitter = fract(s0.x * 37.0 + s1.y * 23.0) - 0.5;
  vec3 refl = vec3(0.0);
  float wsum = 0.0;
  for (int i = 0; i < TAPS; i++) {
    float g = ((float(i) + 0.5 + jitter * 0.9) / float(TAPS) * 2.0 - 1.0) * 2.0;
    vec2 sl = slope - toward * g * sigma;
    vec3 n = normalize(vec3(-sl.x, 1.0, -sl.y));
    float seen = max(dot(n, V), 0.0) / n.y;
    float w = exp(-0.5 * g * g) * seen + 1e-5;
    vec3 r = reflect(-V, n);
    r.y = abs(r.y) + 0.002;
    r = normalize(r);
    vec3 c = envRadiance(r, 0.06 + sigma * 1.2);
#ifndef STILL
    if (uReflect.x > 0.5) {
      vec4 q = uReflectMat * vec4(world + r * uReflect.w, 1.0);
      vec2 uv = q.xy / q.w * 0.5 + 0.5;
      vec2 ed = abs(uv - 0.5);
      float inside = (1.0 - smoothstep(0.46, 0.5, ed.x)) * (1.0 - smoothstep(0.46, 0.5, ed.y)) * step(0.0, q.w);
      if (inside > 0.0) {
        float spread = sigma * 2.0 * 2.0 / float(TAPS) * 1.2;
        float lod = clamp(log2(max(spread / uReflect.z, 1.0)), 0.0, uReflect.y);
        c = mix(c, textureLod(tReflect, uv, lod).rgb, inside);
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
    float D = exp(-dot(dS, dS) / v2) / (PI * v2 * pow(H.y, 4.0));
    float Fh = 0.02 + 0.98 * pow(1.0 - max(dot(V, H), 0.0), 5.0);
    glint = D * Fh / (4.0 * max(nv, 0.08));
  }
  vec3 spec = uKeyColor * glint * sh * uExposure;

  // Light scattered back out of the silt, a little lighter where the river wells up.
  vec3 E = skyIrradiance(vec3(0.0, 1.0, 0.0)) + uKeyColor * max(uKeyDir.y, 0.0) * sh * uExposure;
  vec3 lm = lightMapAt(p);
  E += (lm.r * uLampLevel * uLampColor + lm.g * uWarmLevel * vec3(1.0, 0.78, 0.52)) * uExposure * powerAt(p);
  float silt = ((c0.r - 0.5) * 0.22 + (c1.r - 0.5) * 0.26) * (1.0 - slack);
  vec3 body = mix(uMud, mix(uHarbour, uMud * 0.8, overbank * 0.75), slack) * (1.0 + silt + 0.25 * wk.r + 0.2 * turb) * mix(vec3(1.0), vec3(1.05, 1.0, 0.93), saturate(silt * 2.0 + 0.5)) * E / PI;
  float foam = saturate(wk.g + turb * 0.22 * smoothstep(0.62, 0.95, c0.r + (c1.g - 0.5) * 0.3));
  vec3 col = mix(body, vec3(0.62, 0.58, 0.50) * E / PI, foam * 0.7);
  col = col * (1.0 - F) + refl * F * (1.0 - foam * 0.7) + spec * (1.0 - foam);
  outColor = vec4(applyAtmosphere(col, world), 1.0);
}
