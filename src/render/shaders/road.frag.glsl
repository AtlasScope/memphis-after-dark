// Asphalt, concrete, brick and paint, worn as they are in Memphis. Close up the material is made here;
// far away it hands over to the aerial picture underneath, whose colours it was tuned to.
#include <mad_surface>
#include <mad_ortho>
#include <mad_detail>
uniform vec4 uSeason;
uniform vec4 uFade;      // metres: near set ends (start, end), picture takes over (start, end)
uniform float uFar;      // 1 for the flat strips
uniform sampler2D tMarks; // arrows, words and lids as distance fields
in vec3 vWorld;
in vec3 vNormal;
in vec2 vUv;
in vec4 vTone;
flat in int vKind;
out vec4 outColor;

/** Share of a pixel of width f around x that lies on stripes w wide, one every p. */
float stripes(float x, float p, float w, float f) {
  f = max(f, 1e-4);
  vec2 u = vec2(x + 0.5 * f, x - 0.5 * f);
  vec2 i = floor(u / p) * w + min(mod(u, p), vec2(w));
  return clamp((i.x - i.y) / f, 0.0, 1.0);
}
/** Share of a pixel of width f that lies between -h and h. */
float bar(float x, float h, float f) {
  f = max(f, 1e-4);
  return clamp((min(x + 0.5 * f, h) - max(x - 0.5 * f, -h)) / f, 0.0, 1.0);
}
/** Distance to the edges of irregular cells: x to the nearest edge, y a number of the cell. */
vec2 cells(vec2 p) {
  vec2 n = floor(p), f = p - n, mr = vec2(0.0), mg = vec2(0.0);
  float md = 8.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 g = vec2(i, j), r = g + 0.1 + 0.8 * hash22(n + g) - f;
    float d = dot(r, r);
    if (d < md) { md = d; mr = r; mg = g; }
  }
  float e = 8.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 g = vec2(i, j), r = g + 0.1 + 0.8 * hash22(n + g) - f, d = r - mr;
    if (dot(d, d) > 1e-4) e = min(e, dot(0.5 * (mr + r), normalize(d)));
  }
  return vec2(e, hash12(n + mg));
}
mat2 turn(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }

/** Bricks in running bond: x tone, y joint, zw id. */
vec4 bond(vec2 p, vec2 size, float joint, vec2 f) {
  float row = floor(p.y / size.y);
  p.x += mod(row, 2.0) * size.x * 0.5;
  vec2 id = vec2(floor(p.x / size.x), row);
  float gap = max(stripes(p.x, size.x, joint, f.x), stripes(p.y, size.y, joint, f.y));
  return vec4(hash12(id), gap, id);
}

void main() {
  vec3 w = vWorld;
  vec2 en = vec2(w.x, -w.z);
  vec2 ex = dFdx(en), ey = dFdy(en);
  vec2 ux = dFdx(vUv), uy = dFdy(vUv);
  float foot = max(length(ex), length(ey));
  float dist = length(uCam - w);
  float grain = hash12(gl_FragCoord.xy);
  // The two sets of meshes trade places through a dither.
  float inner = smoothstep(uFade.x, uFade.y, dist);
  if (uFar < 0.5 ? inner > grain : inner <= grain) discard;

  vec3 tone = vTone.rgb * vTone.rgb;
  vec3 N = normalize(vNormal);
  vec3 albedo = tone;
  float rough = 0.92, cavity = 1.0, alpha = 1.0, wetness = 1.0, snowy = 1.0;
  float close = 1.0 - smoothstep(0.012, 0.05, foot);   // single stones and cracks can be told apart
  float mid = 1.0 - smoothstep(0.08, 0.5, foot);
  float big = vnoise(en * 0.045) - 0.5, mottle = vnoise(en * 0.7 + 3.0) - 0.5;
  bool paint = vKind >= 32;

  if (vKind == 0 || vKind == 1) {
    bool slab = vKind == 1;
    float lanes = floor(vTone.a * 255.0 + 0.5);
    albedo *= 1.0 + 0.16 * big + 0.12 * mottle * mid;
    float s = vUv.x, t = vUv.y;
    bool inLane = lanes > 0.5 && t > 0.0 && t < lanes;
    if (lanes > 0.5) {
      // Tyres polish two tracks per lane, oil drips between them, grit gathers along the edges.
      float f = fract(t) - 0.5, soft = max(fwidth(t), 0.02);
      float show = 1.0 - smoothstep(0.25, 0.9, fwidth(t));
      float worn = 0.75 + 0.5 * vnoise(vec2(s * 0.03, floor(t) * 7.0));
      if (inLane) {
        float oil = exp(-f * f / 0.0085) * (0.7 + 0.6 * vnoise(vec2(s * 0.35, t * 3.0)));
        float wheel = exp(-pow(abs(f) - 0.265, 2.0) / 0.006);
        albedo *= 1.0 + show * worn * (slab ? -0.20 * oil - 0.10 * wheel : -0.15 * oil + 0.07 * wheel);
        rough -= 0.10 * wheel * show;
        snowy = 1.0 - 0.75 * wheel - 0.35 * oil;
      } else albedo *= 1.0 + 0.10 * show;
    }
    if (slab) {
      float j = max(stripes(s + 0.4, 4.57, 0.02, length(vec2(ux.x, uy.x))), lanes > 0.5 ? stripes(t + 0.003, 1.0, 0.006, length(vec2(ux.y, uy.y))) : 0.0);
      float id = hash12(floor(vec2(s / 4.57 + 0.0875, t)));
      albedo *= (1.0 + 0.10 * (id - 0.5) * mid) * (1.0 - 0.55 * j);
      cavity = 1.0 - 0.5 * j;
    } else if (mid > 0.0) {
      // Trenches cut for pipes and closed again: straight edged, darker or paler, sealed with tar.
      vec2 q = lanes > 0.5 ? vec2(s, t * 3.3) : turn(0.31) * en;
      vec2 c = vec2(17.0, 4.1), k = floor(q / c);
      vec3 r = hash32(k + 11.0);
      if (r.x < 0.2) {
        vec2 h = vec2(mix(0.6, 5.5, r.y * r.y), mix(0.45, 1.5, r.z)), m = (k + 0.5) * c + (hash22(k) - 0.5) * (c - 2.0 * h) * 0.9;
        vec2 d = abs(q - m) - h;
        float e = max(d.x, d.y), f = max(foot, 0.01);
        float in_ = smoothstep(f, -f, e), seal = bar(e, 0.04, f);
        float shade = r.z > 0.35 ? -0.22 - 0.12 * r.y : 0.16;
        albedo *= 1.0 + mid * (in_ * shade - seal * 0.35);
        rough -= 0.25 * seal * mid;
      }
    }
    if (close > 0.0) {
      vec2 warp = en + 0.55 * vec2(vnoise(en * 0.9), vnoise(en * 0.9 + 17.0));
      if (!slab) {
        // Cracks, most of them sealed with a wandering bead of tar.
        float tired = smoothstep(0.42, 0.68, vnoise(en * 0.05 + 40.0) + 0.25 * mottle);
        if (tired > 0.0) {
          vec2 v = cells(warp * 0.24);
          float d = v.x / 0.24;
          float bead = bar(d, 0.035 + 0.02 * mottle, foot) * step(0.35, v.y), crack = bar(d, 0.006, foot);
          albedo *= 1.0 - tired * close * (0.42 * bead + 0.5 * crack);
          rough -= 0.3 * bead * tired * close;
        }
      }
      vec4 d = detailLayer(slab ? 9 : 8, en, ex, ey);
      albedo *= mix(1.0, 2.0 * d.b, close * 0.9);
      N = normalize(N + vec3(-(d.r - 0.5), 0.0, d.g - 0.5) * 2.2 * close);
      cavity *= mix(1.0, saturate(0.5 + d.a), close * 0.6);
    }
  } else if (vKind == 2 || vKind == 9 || vKind == 10) {
    // Cast concrete: walks with a tooled joint every five feet, kerbs and gutters every ten.
    vec2 q = vKind == 2 ? turn(-vTone.a * PI * 255.0 / 254.0) * en : vec2(vUv.x, vUv.y);
    vec2 f = vKind == 2 ? vec2(foot) : vec2(length(vec2(ux.x, uy.x)), length(vec2(ux.y, uy.y)));
    vec2 size = vKind == 2 ? vec2(1.524) : vec2(3.05, 100.0);
    vec2 id = floor(q / size);
    float j = max(stripes(q.x, size.x, 0.012, f.x), vKind == 2 ? stripes(q.y, size.y, 0.012, f.y) : 0.0);
    if (vKind != 2) albedo = vKind == 9 ? vec3(0.36, 0.345, 0.31) : vec3(0.27, 0.262, 0.24);
    float age = hash12(id + 3.0);
    albedo *= 1.0 + mid * (0.16 * (age - 0.5) + 0.10 * mottle) + 0.10 * big;
    albedo *= mix(vec3(1.0), vec3(0.93, 0.92, 0.88), step(0.72, age) * mid);
    // Grime in the gutter and soot low on the kerb.
    if (vKind == 10) albedo *= mix(0.62, 1.0, smoothstep(0.0, 0.26, -vUv.y + 0.06 * mottle)) * (1.0 - 0.12 * big);
    if (vKind == 9) albedo *= mix(0.72, 1.0, smoothstep(0.0, 0.14, vUv.y + 0.03 * mottle));
    albedo *= 1.0 - 0.5 * j * mid;
    cavity = 1.0 - 0.45 * j;
    rough = 0.88;
    if (close > 0.0) {
      vec4 d = detailLayer(9, en, ex, ey);
      albedo *= mix(1.0, 2.0 * d.b, close * 0.7);
      N = normalize(N + vec3(-(d.r - 0.5), 0.0, d.g - 0.5) * 1.2 * close);
      // Gum and drips
      float gum = smoothstep(0.86, 0.9, vnoise(en * 9.0)) * step(0.55, vnoise(en * 0.6));
      albedo *= 1.0 - 0.28 * gum * close;
    }
  } else if (vKind == 3 || vKind == 4) {
    vec2 q = turn(-vTone.a * PI * 255.0 / 254.0) * en;
    vec2 size = vKind == 3 ? vec2(0.203, 0.102) : vec2(0.305, 0.152);
    vec4 b = bond(q, size, vKind == 3 ? 0.008 : 0.005, vec2(foot));
    float fine = 1.0 - smoothstep(0.02, 0.12, foot);
    vec3 own = vKind == 3 ? mix(vec3(0.175, 0.078, 0.052), vec3(0.24, 0.125, 0.085), b.x) : mix(vec3(0.20, 0.155, 0.13), vec3(0.27, 0.215, 0.18), b.x);
    own *= mix(1.0, 0.82, step(0.86, hash12(b.zw + 5.0)));
    vec3 mean = vKind == 3 ? vec3(0.205, 0.10, 0.068) : vec3(0.232, 0.183, 0.153);
    float l = clamp(luma(tone) / luma(mean), 0.65, 1.5);
    albedo = mix(mean, own, fine) * mix(1.0, l, 0.55) * (1.0 + 0.12 * big + 0.10 * mottle);
    albedo *= 1.0 - 0.45 * b.y * fine;
    cavity = 1.0 - 0.4 * b.y * fine;
    rough = 0.86;
  } else if (vKind == 5) {
    vec2 v = cells(en * 5.5);
    float gap = 1.0 - smoothstep(0.03, 0.12, v.x);
    float fine = 1.0 - smoothstep(0.03, 0.15, foot);
    albedo = tone * mix(1.0, (0.75 + 0.5 * v.y) * (1.0 - 0.6 * gap), fine);
    cavity = 1.0 - 0.5 * gap * fine;
  } else if (vKind == 6 || vKind == 13 || vKind == 15) {
    albedo *= vKind == 13 ? 1.0 + 0.25 * mottle : 1.0 + 0.2 * mottle * mid + 0.2 * big;
    if (close > 0.0) {
      vec4 d = detailLayer(vKind == 15 ? 3 : 10, en, ex, ey);
      albedo *= mix(1.0, 2.0 * d.b, close);
      N = normalize(N + vec3(-(d.r - 0.5), 0.0, d.g - 0.5) * 3.0 * close);
      cavity = mix(1.0, saturate(0.4 + d.a), close * 0.7);
    }
  } else if (vKind == 7 || vKind == 8) {
    // Lawn beside the walk: the same ground as the terrain, so that no edge shows.
    vec4 o = orthoGrad(en, ex, ey);
    albedo = o.rgb;
    float veg = o.a;
    float lawn = fbm(en * 0.011) * 0.65 + fbm(en * 0.045 + 9.0) * 0.35;
    float dormant = uSeason.x * veg * smoothstep(0.30, 0.52, lawn);
    albedo = mix(albedo, vec3(1.42, 1.12, 0.66) * mix(luma(albedo), 0.105, 0.55), dormant * 0.85);
    albedo = mix(albedo, albedo * vec3(0.86, 1.10, 0.80), uSeason.w * veg);
    float near = 1.0 - smoothstep(110.0, 260.0, dist);
    if (near > 0.0) {
      bool grass = veg > 0.24 + vnoise(en * 2.3) * 0.25;
      vec4 d = detailLayer(grass ? (lawn > 0.52 ? 1 : 0) : o.r > o.b * 1.55 ? 3 : 8, en, ex, ey);
      if (!grass && o.r <= o.b * 1.55) albedo = mix(albedo, pavingColour(albedo), near);
      albedo *= mix(vec3(1.0), 2.0 * d.b * (grass ? mix(vec3(0.84, 0.70, 0.52), vec3(1.04, 1.07, 0.97), saturate(d.a * 1.3)) : vec3(1.0)), near);
      N = normalize(N + vec3(-(d.r - 0.5), 0.0, d.g - 0.5) * 2.0 * near);
      cavity = mix(1.0, saturate(0.45 + d.a), near * 0.7);
    }
    rough = 0.96;
    wetness = 1.0 - 0.7 * veg;
    if (vKind == 8 && vUv.y > 0.97) alpha = 1.0;
  } else if (vKind == 11) {
    albedo = vec3(0.34, 0.328, 0.30) * (1.0 + 0.2 * big + 0.12 * mottle);
  } else if (vKind == 14) {
    albedo = vec3(0.35, 0.30, 0.26);
    rough = 0.35;
  } else if (vKind == 16) {
    float b = stripes(vUv.x, 0.26, 0.012, length(vec2(ux.x, uy.x)));
    albedo = vec3(0.19, 0.155, 0.115) * (0.8 + 0.4 * hash11(floor(vUv.x / 0.26))) * (1.0 - 0.6 * b);
  } else if (paint) {
    int k = vKind - 32;
    float h = vTone.r * vTone.r * 8.0, p = vTone.g * 255.0;
    float s = vUv.x, t = vUv.y;
    vec2 g = vec2(length(vec2(ux.x, uy.x)), length(vec2(ux.y, uy.y)));
    vec3 white = vec3(0.60, 0.60, 0.575), yellow = vec3(0.56, 0.335, 0.045);
    albedo = white;
    float c = 0.0;
    if (k == 1) c = bar(t, h, g.y);
    else if (k == 2) c = bar(t, h, g.y) * stripes(s, 12.19, 3.05, g.x);
    else if (k == 8) c = bar(t, h, g.y) * stripes(s, 1.83, 0.61, g.x);
    else if (k == 7) c = bar(t, h, g.y);
    else if (k == 3) { c = bar(abs(t) - 0.11, 0.055, g.y); albedo = yellow; }
    else if (k == 4) { c = bar(t, h, g.y); albedo = yellow; }
    else if (k == 9) { c = bar(t, h, g.y) * stripes(s, 12.19, 3.05, g.x); albedo = yellow; }
    else if (k == 5 || k == 6) {
      float o = k == 5 ? -1.0 : 1.0; // the solid line lies on the side of the through lanes
      c = max(bar(t - 0.11 * o, 0.055, g.y), bar(t + 0.11 * o, 0.055, g.y) * stripes(s, 12.19, 3.05, g.x));
      albedo = yellow;
    } else if (k == 16) c = bar(t, h, g.y);                                             // stop bar
    else if (k == 17) c = bar(t, h, g.y) * stripes(s + 0.3, 1.22, 0.61, g.x);           // bars along the walk
    else if (k == 18) c = max(bar(t, h, g.y) * stripes(s + 0.3, 1.22, 0.40, g.x), bar(abs(t) - h + 0.15, 0.15, g.y)); // ladder
    else if (k == 19) c = bar(abs(t) - h + 0.15, 0.15, g.y);                            // two lines
    else if (k == 20) { c = bar(abs(t) - h + 0.05, 0.05, g.y); }
    else if (k == 21) {                                                                  // hatching
      float a = p < 127.5 ? 1.0 : -1.0;
      c = bar(t, h, g.y) * stripes(s + a * t, 6.1, 0.43, g.x + g.y);
      if (mod(p, 2.0) > 0.5) albedo = yellow;
    } else if (k == 24) {                                                                // a row of stalls
      float pitch = 2.3 + mod(p, 16.0) * 0.05, lean = floor(p / 16.0) * 0.1;
      c = bar(t, h, g.y) * stripes(s + lean * (t + h) + 0.05, pitch, 0.1, g.x + lean * g.y);
    } else if (k >= 28) {
      // Symbols from the sheet: s runs with the traffic, t across it
      float n = p, len = k == 28 ? 2.44 : k == 29 ? 2.6 : k == 30 ? 0.9 : 6.1;
      vec2 cell = vec2(mod(n, 4.0), floor(n / 4.0));
      vec2 q = vec2(saturate(0.5 + 0.5 * t / h), saturate(s / len));
      float d = textureLod(tMarks, (cell + clamp(q, 0.01, 0.99)) / 4.0, 0.0).r - 0.5;
      float f = max(max(g.x / len, g.y / (2.0 * h)), 0.004) * 1.4;
      c = clamp(d * 4.0 / (f * 16.0) + 0.5, 0.0, 1.0) * step(abs(t), h);
    }
    // Paint flakes off the high stones first and wears away under the tyres.
    float fresh = 0.55 + 0.45 * vnoise(en * 0.02 + 7.0);
    float flake = mix(0.5, vnoise(en * 26.0) * 0.6 + vnoise(en * 7.0) * 0.4, close);
    c *= mix(mix(0.72, 0.92, fresh), smoothstep(0.12, 0.42, flake + (fresh - 0.62)), close);
    alpha = c;
    albedo *= 0.86 + 0.14 * fresh + 0.10 * mottle;
    rough = 0.62;
    if (alpha < 0.004) discard;
  }

  // Everything turns into the picture before it ends.
  float away = smoothstep(uFade.z * 0.45, uFade.z, dist);
  if (away > 0.0) {
    if (paint) alpha *= 1.0 - 0.85 * away;
    else albedo = mix(albedo, orthoGrad(en, ex, ey).rgb, away);
  }
  alpha *= 1.0 - smoothstep(uFade.z, uFade.w, dist);

  float wet = uWet * wetness;
  if (wet > 0.0) {
    // Water stands in the low spots; elsewhere it only darkens the stone.
    float pool = smoothstep(0.56, 0.68, vnoise(en * 0.23) * 0.7 + vnoise(en * 1.1) * 0.3 + 0.12 * (wet - 0.6)) * smoothstep(0.35, 0.8, wet) * step(0.985, vNormal.y) * (paint ? 0.0 : 1.0);
    albedo *= mix(1.0, vKind == 2 ? 0.66 : 0.58, wet);
    rough = mix(rough, mix(0.30, 0.05, pool), wet);
    N = normalize(mix(N, vec3(0.0, 1.0, 0.0), max(pool, 0.4 * wet)));
  }
  if (uSnow > 0.0) {
    float lie = uSnow * saturate(snowy * 1.15 - 0.35 * (1.0 - uSnow)) * smoothstep(0.4, 0.8, N.y - 0.2 * fbm(en * 0.5));
    albedo = mix(albedo, vec3(0.78, 0.80, 0.84) * (vKind < 2 ? 0.8 : 1.0), lie);
    rough = mix(rough, 0.9, lie);
    if (paint) alpha *= 1.0 - lie;
  }

  Surface s;
  s.albedo = albedo;
  s.normal = N;
  s.rough = clamp(rough, 0.04, 1.0);
  s.metal = 0.0;
  s.emissive = vec3(0.0);
  s.ao = cavity;
  s.translucency = 0.0;
  s.height = 0.0;
  outColor = vec4(shadeSurface(s, w), alpha);
}
