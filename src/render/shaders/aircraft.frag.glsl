#include <mad_surface>
uniform sampler2D tPaint;             // sixteen colours for each scheme, see src/world/air/liveries.ts
uniform sampler2D tWords;             // distance field of the lettering
uniform highp sampler2D tJoints;
uniform vec4 uWord[WORDS];            // left, baseline, width in texels, change of colour
uniform float uLampOn;
in vec3 vWorld, vNormal, vModel;
in vec2 vUv, vShine;
flat in vec3 vColor;
flat in ivec4 vKind;
flat in vec4 vLook, vState, vTurn, vMastE, vMastS;
out vec4 outColor;

const float REACH = 7.0;

vec3 slotColor(int k) { return texelFetch(tPaint, ivec2(k, int(vLook.x + 0.5)), 0).rgb; }

/** Share of a pixel covered by the letters of a word; q in texels from the left end of its baseline. */
float ink(int k, vec2 q, float grain) {
  vec4 r = uWord[k];
  if (q.x < -REACH || q.x > r.z + REACH) return 0.0;
  vec2 size = vec2(textureSize(tWords, 0));
  vec2 at = vec2(r.x + q.x, r.y - q.y) / size, dx = dFdx(vUv) * vec2(1.0, -1.0) / size, dy = dFdy(vUv) * vec2(1.0, -1.0) / size;
  float d = (textureGrad(tWords, at, dx, dy).r * 255.0 - 128.0) / 127.0 * REACH;
  return saturate(0.5 + d / (2.0 * clamp(grain * 0.7, 0.35, REACH)));
}

/** A line of the given half width around zero, never thinner than a pixel but fainter instead. */
float hair(float d, float half_, float grain) {
  float w = max(half_, grain * 0.6);
  return (1.0 - smoothstep(w * 0.6, w * 1.4, abs(d))) * half_ / w;
}
float every(float x, float step_) { return (fract(x / step_ + 0.5) - 0.5) * step_; }
float roundBox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }

/**
 * The lamps of the masts around a stand, mirrored in paint and metal: seen from the ramp they draw bright lines along a body.
 * `lit`: light on this surface against that on the ground beneath it, and how much of all light there comes from these masts.
 */
vec3 mastGlint(vec3 w, vec3 n, float rough, vec3 f0, out vec2 lit) {
  vec3 v = normalize(uCam - w), sum = vec3(0.0);
  vec2 all = vec2(0.0);
  // The cluster of lamps on a mast is a metre and a half wide, which blurs its image a little.
  float a = rough * rough + 0.018, a2 = a * a;
  for (int i = 0; i < 4; i++) {
    vec3 l = vec3(vMastE[i], vState.w + 25.2, vMastS[i]) - w;
    float d2 = dot(l, l), near = 1.0 - smoothstep(55.0, 92.0, length(l.xz));
    l /= sqrt(d2);
    float nl = dot(n, l), share = near * max(l.y, 0.0) / d2;
    all += share * vec2(max(nl, 0.0) / max(l.y, 0.2), 1.0);
    if (near <= 0.0 || nl <= 0.0) continue;
    vec3 h = normalize(l + v);
    float nh = max(dot(n, h), 0.0), vh = max(dot(v, h), 0.1), q = nh * nh * (a2 - 1.0) + 1.0;
    float shine = a2 / (PI * q * q) * 0.25 / (vh * vh);
    sum += (f0 + (1.0 - f0) * pow(max(1.0 - vh, 0.0), 5.0)) * shine * nl * near * 42.0 / d2;
  }
  lit = vec2(all.x / max(all.y, 1e-7), all.y / (all.y + 1e-4));
  return sum;
}

/** Colours on the fin: x runs from the leading edge to the trailing edge, y from foot to top. */
vec3 finColor(vec3 base, int pattern, vec2 f) {
  float w = fwidth(f.y) + 1e-4, u = fwidth(f.x) + 1e-4;
  vec3 a = slotColor(13), b = slotColor(14), c = slotColor(15);
  if (pattern == 1) {
    // Slanted stripes: red below and behind, blue above and in front, on silver.
    float s = f.y + f.x * 0.10, k = s * 11.0;
    float gap = smoothstep(0.30 - 11.0 * w, 0.30 + 11.0 * w, abs(fract(k) - 0.5));
    vec3 band = mix(a, b, smoothstep(-w, w, f.y - 0.18 - 0.75 * f.x));
    return mix(band, c, gap);
  }
  if (pattern == 2) {
    // Two reds over navy, cut along the diagonals.
    float d = f.y - 0.30 - 0.46 * f.x, e = f.y - 0.62 + 0.30 * f.x;
    vec3 k = mix(c, b, smoothstep(-w, w, d));
    return mix(k, a, smoothstep(-w, w, d) * smoothstep(-w, w, e));
  }
  if (pattern == 3) {
    float s = f.x + (1.0 - f.y) * 0.55;
    vec3 k = mix(base, a, smoothstep(-u, u, s - 0.62));
    k = mix(k, b, smoothstep(-u, u, s - 1.02));
    return mix(k, c, smoothstep(-u, u, s - 1.18));
  }
  if (pattern == 4) {
    // Lines of a globe rising from the foot of the fin.
    vec2 g = (f - vec2(0.35, -0.12)) * vec2(1.0, 1.15);
    float r = length(g) / 0.86;
    float line = 0.0;
    for (int i = 1; i < 5; i++) {
      line = max(line, 1.0 - smoothstep(0.006, 0.012 + u, abs(length(g / vec2(1.0, float(i) * 0.21)) - 0.80)));
      line = max(line, 1.0 - smoothstep(0.006, 0.012 + u, abs(length(g / vec2(float(i) * 0.23, 1.0)) - 0.80)));
    }
    return mix(mix(base, b, 0.35 * step(1.0, r)), a, line * 0.8 * step(r, 0.95));
  }
  if (pattern == 6) return mix(base, a, smoothstep(-w, w, f.y - 0.10 - 0.16 * f.x) * (1.0 - smoothstep(-w, w, f.y - 0.17 - 0.16 * f.x)));
  if (pattern == 7) {
    float r = length((f - vec2(0.9, 0.05)) * vec2(0.8, 1.0));
    vec3 k = mix(a, b, smoothstep(-w, w, r - 0.42));
    return mix(k, base, smoothstep(-w, w, r - 0.72));
  }
  if (pattern == 5) {
    float s = f.y - 0.35 - 0.3 * f.x;
    return mix(base, a, (smoothstep(-w, w, s) - smoothstep(-w, w, s - 0.16)) + (smoothstep(-w, w, s - 0.21) - smoothstep(-w, w, s - 0.25)));
  }
  return base;
}

void main() {
  if (vTurn.w < 0.999 && hash12(gl_FragCoord.xy) >= vTurn.w) discard;
  vec3 w = vWorld;
  int mat = vKind.x, slot = vKind.y, model = int(vTurn.z + 0.5);
  float dist = distance(w, uCam), seed = vLook.y;
  vec2 px = fwidth(vUv);
  float grain = max(px.x, px.y);
  float fine = saturate(1.4 - grain / 0.03);
  vec4 flags = texelFetch(tPaint, ivec2(0, int(vLook.x + 0.5)), 0) * 255.0;
  int pattern = int(flags.g + 0.5);
  float skinUp = vUv.y - 40.0;                    // height along the skin of the body
  bool body = vUv.y > 32.0;                       // the chart of the body, not that of the fin or a cowl
  Surface s;
  s.normal = normalize(vNormal);
  vec3 paint = slot > 0 ? slotColor(slot) : vColor;
  s.rough = 0.30; s.metal = 0.0; s.emissive = vec3(0.0); s.ao = vShine.y; s.translucency = 0.0;
  // Ramp masts stand three times as high as street lamps, so their light reaches higher up.
  s.height = max(w.y - vState.w, 0.0) * 0.42;
  vec4 size = texelFetch(tJoints, ivec2(0, model), 0);
  bool fin = false;
  if (mat == 20 || mat == 21 || mat == 27) {
    if (mat != 27 && body && slot == 1 && flags.b > 0.5) {
      float line = (flags.b - 128.0) / 40.0;
      paint = mix(slotColor(3), paint, smoothstep(-px.y, px.y, skinUp - line));
    }
    if (slot == 1 && pattern == 5 && body && mat == 20) {
      float h = skinUp / size.w;
      float e = px.y / size.w;
      paint = mix(paint, slotColor(13), smoothstep(-e, e, h + 0.42) - smoothstep(-e, e, h + 0.24));
      paint = mix(paint, slotColor(14), smoothstep(-e, e, h + 0.19) - smoothstep(-e, e, h + 0.13));
    }
    // The bulge over the wing root shares the line along which the belly changes colour.
    if (mat == 20 && slot == 3 && body && flags.b > 0.5) paint = mix(paint, slotColor(1), smoothstep(-px.y, px.y, skinUp - (flags.b - 128.0) / 40.0));
    if (slot == 2 && !body && mat == 20) {
      vec4 a = texelFetch(tJoints, ivec2(1, model), 0), b = texelFetch(tJoints, ivec2(2, model), 0);
      float y = (vModel.y - a.x) / (a.w - a.x), lead = mix(a.y, b.x, y), trail = mix(a.z, b.y, y);
      vec2 f = vec2((vModel.z - lead) / max(trail - lead, 0.1), y);
      fin = abs(vModel.x) < 0.9;
      if (fin) {
        if (pattern > 0) paint = finColor(paint, pattern, f);
        paint *= 1.0 - 0.45 * hair((f.x - 0.70) * (trail - lead), 0.02, px.x) * step(0.03, y);
      }
    }
  }
  if (mat == 24) {
    int k = vKind.z == 255 ? int(flags.r + 0.5) - 1 : flags.a > 0.5 ? vKind.z : -1;
    if (flags.b > 0.5 && slot == 1) paint = slotColor(1);
    if (k >= 0) {
      vec2 q = vUv - 256.0;
      if (vKind.z == 255 && vModel.x > 0.0) q.x -= 334.4 - uWord[k].z;
      float cover = ink(k, q, grain);
      bool second = q.x > uWord[k].w;
      vec3 tone = vKind.z == 255 ? slotColor(10) : vKind.z == 1 ? slotColor(11) : slot == 2 ? (second ? slotColor(9) : slotColor(8)) : (second ? slotColor(7) : slotColor(6));
      paint = mix(paint, tone, cover);
    }
    fin = slot == 2;
  } else if (mat == 27) {
    // A door: the gap around it, and a handle.
    vec2 half_ = vColor.rg * 255.0 / 40.0, q = vUv - 1.0 - half_;
    float edge = roundBox(q, half_, vColor.b * 2.55);
    paint = mix(paint, vec3(0.32, 0.33, 0.35), 0.85 * hair(edge, 0.013, grain));
    paint = mix(paint, vec3(0.36), 0.7 * (1.0 - smoothstep(-grain, grain, roundBox(q - vec2(half_.x * 0.45, -0.1), vec2(0.13, 0.035), 0.03))) * step(half_.y, 1.4));
  }
  s.albedo = srgbToLinear(paint);

  if (mat == 20 || mat == 24) {
    if (body && fine > 0.0 && mat == 20 && (slot == 1 || slot == 2)) {
      // Seams between barrels and along the laps of the skin.
      float seam = max(hair(every(vUv.x, 5.33), 0.005, px.x), 0.6 * hair(every(skinUp + 0.7, 1.9), 0.004, px.y));
      s.albedo *= 1.0 - 0.32 * seam;
    }
    // Traffic film: a little grey where rain runs back along the belly.
    float film = fbm(vUv * vec2(0.35, 2.2) + seed * 31.0);
    s.albedo *= 1.0 - 0.10 * smoothstep(0.4, 0.8, film) * (1.0 - smoothstep(-0.7, 0.3, s.normal.y));
    s.rough = 0.17 + 0.10 * film;
  } else if (mat == 21) {
    // The row of cabin windows.
    float unit = max(vShine.x / 0.02, 0.4), pitch = 0.508 * unit * unit;
    float k = floor(vUv.x / pitch);
    vec2 q = vec2((fract(vUv.x / pitch) - 0.5) * pitch, vUv.y - 40.0 - 0.32 * unit);
    float d = roundBox(q, vec2(0.125, 0.185) * unit, 0.10 * unit);
    float pane = 1.0 - smoothstep(-grain * 0.7, grain * 0.7, d);
    // Far away the row becomes an even band with the same share of glass.
    pane = mix(pane, 0.27, smoothstep(0.22, 0.5, grain / unit));
    float who = hash12(vec2(k, seed * 53.0 + (vModel.x > 0.0 ? 7.0 : 0.0)));
    float shade = step(who, 0.38);
    s.albedo = mix(s.albedo, mix(vec3(0.012, 0.014, 0.017), vec3(0.55), shade * 0.8), pane);
    s.rough = mix(s.rough, 0.07, pane * (1.0 - shade));
    float glow = vLook.z * mix(0.030 * (0.6 + 0.8 * fract(who * 17.0)), 0.007, shade);
    s.emissive += vec3(1.0, 0.86, 0.68) * glow * pane;
  } else if (mat == 22) {
    s.rough = 0.42;
    if (fine > 0.0) s.albedo *= 1.0 - 0.22 * max(hair(every(vUv.x, 1.7), 0.005, px.x), hair(every(vUv.y + 0.4, 1.25), 0.005, px.y));
    s.albedo *= 0.93 + 0.12 * fbm(vUv * vec2(0.5, 1.6) + seed * 17.0);
  } else if (mat == 23) {
    // Fan: twisted blades, a dark gap between them and the painted swirl on the spinner.
    float r = vUv.x / 32.0, turn_ = vUv.y / 32.0, a = turn_ - vState.z / (2.0 * PI);
    float blades = 24.0, e = fract(a * blades + 1.1 * r * r);
    float spun = saturate(vState.y * 1.2), blur = max(spun, smoothstep(0.25, 0.6, fwidth(turn_) * blades));
    float blade = mix(smoothstep(0.0, 0.25, e) * (0.35 + 0.65 * e), 0.42, blur);
    s.albedo = mix(vec3(0.02), vec3(0.20, 0.21, 0.23), blade);
    s.metal = 0.7; s.rough = 0.34;
    if (r < 0.29) {
      s.albedo = vec3(0.035); s.metal = 0.2;
      float curl = abs(fract(a + r * 2.4) - 0.5);
      s.albedo = mix(s.albedo, vec3(0.75), (1.0 - spun * 0.8) * (1.0 - smoothstep(0.03, 0.06, curl)) * step(0.05, r));
    }
    s.ao *= 0.55;
  } else if (mat == 25) {
    s.metal = 0.85; s.rough = 0.46;
    s.albedo *= mix(vec3(1.0), vec3(0.86, 0.74, 0.62), fbm(vUv * 2.0));
  } else if (mat == 26) {
    // The hold behind the open cargo door: floor with rollers, white lining, a row of lamps, and what daylight gets in.
    vec3 v = w - uCam;
    vec3 d = normalize(vec3(v.x * vTurn.x + v.z * vTurn.y, v.y, -v.x * vTurn.y + v.z * vTurn.x));
    float back = 4.4 / max(d.x, 1e-3), up = d.y > 0.0 ? (2.62 - vUv.y) / d.y : -vUv.y / min(d.y, -1e-3);
    float far = min(back, up);
    vec2 at = vec2(vUv.x + d.z * far, vUv.y + d.y * far);
    float depth = d.x * far;
    vec3 c = vec3(0.62, 0.61, 0.56);
    float light = 0.016;
    if (up < back) {
      if (d.y > 0.0) light *= 1.0 + 9.0 * (1.0 - smoothstep(0.12, 0.2, abs(depth - 2.2)));
      else { c = vec3(0.22) * (0.7 + 0.5 * step(0.5, fract(depth / 0.5))) * (0.8 + 0.4 * step(0.4, fract(at.x / 0.25))); }
    } else c *= 0.9 - 0.25 * hair(every(at.x, 0.55), 0.03, 0.02);
    // Containers stand on both sides of the door once loading is under way.
    if (at.x < -0.4 || at.x > 4.0) c = mix(c, vec3(0.42, 0.44, 0.46), 0.7);
    s.albedo = vec3(0.02);
    s.emissive = c * step(0.03, vState.x) * (light * vec3(1.0, 0.95, 0.86) + skyIrradiance(s.normal) / uExposure * 0.3 / (1.0 + depth * depth * 0.5));
    s.rough = 0.9;
  } else if (mat == 3) {
    s.albedo = vec3(0.010, 0.012, 0.014); s.rough = 0.05;
    // Pilots keep the light low: the panes only shimmer.
    s.emissive += vec3(1.0, 0.8, 0.55) * vShine.x * 0.05 * vLook.z;
  } else if (mat == 4) {
    s.rough = 0.1;
    float on = vKind.z == 1 ? step(0.5, fract(uTime + seed)) : uLampOn;
    s.emissive += srgbToLinear(vColor) * vShine.x * on;
  } else if (mat == 2) { s.metal = 0.9; s.rough = 0.24; }
  // Bare aluminium on the leading edges: brushed by rain and dust, so it is satin and never a mirror.
  else if (mat == 30) { s.metal = 0.5; s.rough = 0.36; }
  else if (mat == 6) { s.rough = 0.88; s.albedo *= 0.75 + 0.4 * fbm(vUv * 6.0); }
  else if (mat == 28) s.rough = 0.5;
  else s.rough = 0.45;

  // Lamps in the tailplane light the fin of airliners and freighters at night.
  if (fin && vLook.w > 0.0) {
    vec4 a = texelFetch(tJoints, ivec2(1, model), 0);
    float y = saturate((vModel.y - a.x) / (a.w - a.x));
    s.emissive += s.albedo / PI * vec3(1.0, 0.95, 0.86) * vLook.w * 0.013 * mix(1.0, 0.25, smoothstep(0.1, 1.0, y));
  }
  if (uLampOn > 0.0 && mat != 26) {
    vec4 flood = gateLight(w, vState.w);
    s.emissive += s.albedo * (1.0 - 0.8 * s.metal) * s.ao / PI * flood.w * (0.3 + 0.7 * max(dot(s.normal, flood.xyz), 0.0)) * uLampOn * powerAt(w.xz) * vec3(1.0, 0.97, 0.90);
  }
  if (uLampOn > 0.0 && mat != 26 && mat != 4) {
    vec3 f0 = mix(vec3(mat == 3 ? 0.05 : 0.04), s.albedo, s.metal);
    vec2 lit;
    s.emissive += mastGlint(w, s.normal, s.rough, f0, lit) * s.ao * uLampOn * powerAt(w.xz) * vec3(1.0, 0.98, 0.93);
    // The light map knows how bright the ramp is but not where the light comes from. Close by it is dealt out again from the
    // true directions, which gives a fuselage its volume: a bright side, a softer crown and a belly in the dark.
    float known = lit.y * (1.0 - smoothstep(900.0, 1080.0, dist));
    if (known > 0.0) {
      s.emissive += s.albedo * (1.0 - s.metal) / PI * lightMapAt(w.xz).r * uLampLevel * uLampColor * powerAt(w.xz) * s.ao * lit.x * known * (1.0 - smoothstep(16.0, 24.0, w.y - vState.w));
      s.height = mix(s.height, 14.0, known);
    }
  }
  if (uWet > 0.0 && mat != 3) { float flat_ = smoothstep(0.1, 0.8, s.normal.y); s.rough = mix(s.rough, 0.10, uWet * flat_); s.albedo *= mix(1.0, 0.86, uWet * flat_); }
  if (uSnow > 0.0 && vState.y < 0.5) s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.6, 0.9, s.normal.y) * 0.8);
  outColor = vec4(shadeSurface(s, w), 1.0);
}
