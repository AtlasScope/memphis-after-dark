// Asphalt, concrete, brick and paint, worn as they are in Memphis. Close up the material is made here;
// far away it hands over to the aerial picture underneath, whose colours it was tuned to.
#define WET_GROUND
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
float sq(float x) { return x * x; }
mat2 turn(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }

/** Bricks in running bond: x tone, y joint, zw id. */
vec4 bond(vec2 p, vec2 size, float joint, vec2 f) {
  float row = floor(p.y / size.y);
  p.x += mod(row, 2.0) * size.x * 0.5;
  vec2 id = vec2(floor(p.x / size.x), row);
  float gap = max(stripes(p.x, size.x, joint, f.x), stripes(p.y, size.y, joint, f.y));
  return vec4(hash12(id), gap, id);
}

/** Bricks laid in a herringbone, twice as long as wide: x tone, y joint, zw id. */
vec4 herring(vec2 p, float wide, float joint, float f) {
  p /= wide;
  vec2 c = floor(p), q = p - c;
  float k = mod(c.x - c.y, 4.0); // 0, 1: a brick lying along x; 2, 3: one standing along y
  bool lying = k < 1.5;
  vec2 id = lying ? c - vec2(k, 0.0) : c - vec2(0.0, 3.0 - k);
  vec2 d = min(q, 1.0 - q);
  if (lying) d.x = k < 0.5 ? q.x : 1.0 - q.x;
  else d.y = k > 2.5 ? q.y : 1.0 - q.y;
  float e = min(d.x, d.y) * wide;
  return vec4(hash12(id + (lying ? 0.0 : 71.0)), 1.0 - smoothstep(joint * 0.5 - f * 0.5, joint * 0.5 + f * 0.5 + 1e-4, e), id);
}

/**
 * Grain of cast concrete. The slabs of the shared sheet are five feet wide and have joints of their own, square to the
 * compass; only the inside of one of its four slabs is used, mirrored where ours are larger, and ours have their joints.
 */
vec4 concrete(vec2 p, float id, vec2 dx, vec2 dy) {
  vec2 k = 0.04 + 1.42 * abs(fract(p / 2.84) * 2.0 - 1.0);
  return detailLayer(9, k + 1.5 * vec2(step(0.5, id), step(0.5, fract(id * 7.0))), dx, dy);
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
  float rough = 0.92, cavity = 1.0, alpha = 1.0, wetness = 1.0, snowy = 1.0, metal = 0.0;
  float close = 1.0 - smoothstep(0.012, 0.05, foot);   // single stones and cracks can be told apart
  float mid = 1.0 - smoothstep(0.08, 0.5, foot);
  float big = vnoise(en * 0.045) - 0.5, mottle = vnoise(en * 0.7 + 3.0) - 0.5;
  bool paint = vKind >= 32;
  bool road = vKind == 0 || vKind == 1 || vKind == 17;

  if (road) {
    bool slab = vKind == 1, stamped = vKind == 17;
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
        float wheel = exp(-sq(abs(f) - 0.265) / 0.006);
        albedo *= 1.0 + show * worn * (slab ? -0.20 * oil - 0.10 * wheel : -0.15 * oil + 0.07 * wheel);
        rough -= 0.10 * wheel * show;
        // In snow the tracks wander, and lanes that few use stay white.
        float drift = (vnoise(vec2(s * 0.06, floor(t) * 5.0)) - 0.5) * 0.22, used = smoothstep(0.15, 0.75, vnoise(vec2(s * 0.011, floor(t) * 3.0 + 60.0)));
        snowy = 1.0 - (0.62 * exp(-sq(abs(f - drift) - 0.265) / 0.011) + 0.22 * exp(-sq(f - drift) / 0.03)) * used * (0.7 + 0.6 * vnoise(vec2(s * 0.5, t * 6.0)));
      } else albedo *= 1.0 + 0.10 * show;
    }
    float id = 0.0;
    if (slab) {
      float j = max(stripes(s + 0.4, 4.57, 0.02, length(vec2(ux.x, uy.x))), lanes > 0.5 ? stripes(t + 0.003, 1.0, 0.006, length(vec2(ux.y, uy.y))) : 0.0);
      id = hash12(floor(vec2(s / 4.57 + 0.0875, t)));
      albedo *= (1.0 + 0.10 * (id - 0.5) * mid) * (1.0 - 0.55 * j);
      cavity = 1.0 - 0.5 * j;
    } else if (stamped) {
      // Beale Street: asphalt pressed into a herringbone of bricks and stained; the stain wears off the
      // wheel tracks and pale grit fills the joints.
      vec4 b = herring(turn(0.24 + 0.785398) * en, 0.1016, 0.011, foot);
      float fine = 1.0 - smoothstep(0.02, 0.09, foot);
      float bare = smoothstep(0.35, 0.8, vnoise(en * 0.33) + 0.25 * mottle);
      albedo *= mix(vec3(1.0), mix(vec3(1.10, 0.96, 0.92), vec3(1.05, 1.04, 1.02), bare), 0.8);
      albedo *= 1.0 + fine * (0.22 * (b.x - 0.5) * (1.0 - 0.6 * bare) + b.y * mix(0.42, 0.16, bare));
      cavity = 1.0 - 0.25 * b.y * fine;
    } else if (mid > 0.0) {
      // Trenches cut for pipes and closed again: straight edged, darker or paler, sealed with tar.
      vec2 q = lanes > 0.5 ? vec2(s, t * 3.3) : turn(0.31) * en;
      vec2 c = vec2(17.0, 4.1), k = floor(q / c);
      vec3 r = hash32(k + 11.0);
      if (r.x < 0.2) {
        vec2 h = vec2(mix(0.6, 5.5, r.y * r.y), mix(0.45, 1.5, r.z)), m = (k + 0.5) * c + (hash22(k) - 0.5) * (c - 2.0 * h) * 0.9;
        vec2 d = abs(q - m) - h + 0.10 * (vnoise(en * 2.3) - 0.5);
        float e = max(d.x, d.y), f = max(foot, 0.01);
        // The tar along the cut is a hand wide and broken; from a few storeys up only the patch itself is left.
        float in_ = 1.0 - smoothstep(-f - 0.03, f + 0.03, e), seal = bar(e, 0.03, f) * close * step(0.3, vnoise(en * 1.7 + 5.0));
        float shade = (r.z > 0.35 ? -0.13 - 0.10 * r.y : 0.09) * (0.75 + 0.5 * vnoise(en * 0.8 + 9.0));
        albedo *= 1.0 + mid * (in_ * shade - seal * 0.3);
        rough -= 0.25 * seal;
      }
    }
    if (close > 0.0) {
      vec2 warp = en + 0.55 * vec2(vnoise(en * 0.9), vnoise(en * 0.9 + 17.0));
      if (!slab && !stamped) {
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
      vec4 d = slab ? concrete(en, id, ex, ey) : detailLayer(8, en, ex, ey);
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
      // The face of a kerb stands upright: seen in plan its grain would run down it in streaks.
      vec4 d = vKind == 2 ? concrete(fract(q / size) * 1.42, age, ex, ey) : concrete(vUv + vec2(0.0, 0.6), age, ux, uy);
      albedo *= mix(1.0, 2.0 * d.b, close * 0.7);
      N = normalize(N + vec3(-(d.r - 0.5), 0.0, d.g - 0.5) * 1.2 * close);
      // Gum and drips
      float gum = smoothstep(0.86, 0.9, vnoise(en * 9.0)) * step(0.55, vnoise(en * 0.6));
      if (vKind == 2) albedo *= 1.0 - 0.28 * gum * close;
    }
  } else if (vKind == 3 || vKind == 4) {
    vec2 q = turn(-vTone.a * PI * 255.0 / 254.0) * en;
    vec2 size = vKind == 3 ? vec2(0.203, 0.102) : vec2(0.305, 0.152);
    vec4 b = bond(q, size, vKind == 3 ? 0.008 : 0.005, vec2(foot));
    float fine = 1.0 - smoothstep(0.02, 0.12, foot);
    // The brick of the mall is weathered: salmon red and grey tan side by side.
    vec3 own = vKind == 4 ? mix(vec3(0.20, 0.155, 0.13), vec3(0.27, 0.215, 0.18), b.x)
      : step(0.45, hash12(b.zw + 11.0)) > 0.5 ? mix(vec3(0.165, 0.092, 0.074), vec3(0.245, 0.150, 0.122), b.x)
      : mix(vec3(0.170, 0.135, 0.105), vec3(0.235, 0.190, 0.150), b.x);
    own *= mix(1.0, 0.82, step(0.86, hash12(b.zw + 5.0)));
    vec3 mean = vKind == 3 ? vec3(0.200, 0.137, 0.109) : vec3(0.232, 0.183, 0.153);
    float l = clamp(luma(tone) / luma(mean), 0.75, 1.12);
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
    albedo = winterGrass(albedo, veg, lawn, uSeason.x);
    albedo = underTrees(albedo, o, uSeason.y, dist).rgb;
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
  } else if (vKind == 12) {
    // Painted steel: poles, shelters and girders
    albedo *= 1.0 + 0.10 * mottle;
    rough = 0.48;
  } else if (vKind == 18) {
    // The trolley's bed on the mall: pale blocks laid across the rails, a cast slab every dozen metres, and
    // along both edges two rows of granite with a gutter between them. Eight is the middle, in metres.
    float s = vUv.x, o = vUv.y - 8.0, u = abs(o) - 3.54;
    vec2 f = vec2(length(vec2(ux.x, uy.x)), length(vec2(ux.y, uy.y)));
    float fine = 1.0 - smoothstep(0.02, 0.12, foot);
    float slab = bar(mod(s, 12.19) - 1.2, 0.86, f.x);
    vec4 b = bond(vec2(o + 8.0, s), vec2(0.254, 0.152), 0.010, f.yx);
    vec3 block = mix(vec3(0.262, 0.242, 0.212), mix(vec3(0.205, 0.183, 0.158), vec3(0.318, 0.300, 0.268), b.x) * (1.0 - 0.62 * b.y), fine);
    vec3 flat_ = vec3(0.275, 0.262, 0.236) * (1.0 - 0.5 * mid * stripes(s + 0.34, 12.19, 0.02, f.x));
    albedo = mix(block, flat_, slab);
    cavity = 1.0 - 0.4 * b.y * fine * (1.0 - slab);
    float edge = bar(u - 0.455, 0.455, f.y), gutter = bar(u - 0.455, 0.150, f.y);
    float joint = max(stripes(s, 1.22, 0.012, f.x), stripes(u, 0.303, 0.010, f.y));
    vec3 stone = mix(vec3(0.345, 0.335, 0.310), vec3(0.235, 0.228, 0.208), gutter) * (1.0 + mid * 0.14 * (hash12(vec2(floor(s / 1.22), floor(u / 0.303) + 9.0)) - 0.5)) * (1.0 - 0.5 * joint * mid);
    albedo = mix(albedo, stone, edge);
    albedo *= mix(1.0, clamp(luma(tone) / 0.27, 0.75, 1.3), 0.5) * (1.0 + 0.12 * big + 0.10 * mottle);
    rough = 0.84;
  } else if (vKind == 14) {
    // The wheels keep the head bright, the rest rusts.
    bool head = vNormal.y > 0.7;
    albedo = head ? vec3(0.50, 0.48, 0.45) : vec3(0.150, 0.082, 0.050) * (1.0 + 0.3 * mottle);
    metal = head ? 1.0 : 0.0;
    rough = head ? 0.30 : 0.88;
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
    } else if (k == 22) {                                                                // concrete bands in stamped asphalt
      c = bar(t, h, g.y);
      albedo = vec3(0.27, 0.268, 0.245) * (1.0 + 0.25 * mottle) * (1.0 - 0.5 * mid * stripes(s, 1.52, 0.02, g.x));
      rough = 0.88;
    } else if (k == 23) {                                                                // warning pads at kerb ramps
      c = bar(t, h, g.y);
      vec2 q = fract(vec2(s, t) / 0.06) - 0.5;
      float dome = close * (1.0 - smoothstep(0.22, 0.34, length(q)));
      albedo = vec3(0.185, 0.066, 0.050) * (1.0 + 0.25 * mottle) * (1.0 + 0.35 * dome);
      rough = 0.8;
    } else if (k == 24) {                                                                // a row of stalls
      c = bar(t, h, g.y) * stripes(s, 2.75, 0.1, g.x);
      if (p > 127.5) { c = max(c, bar(t - h, 0.1, g.y)); p -= 128.0; }                   // lines along the heads
      if (p > 63.5) c = max(c, bar(t + h, 0.1, g.y));
    } else if (k == 40) {
      // Timber ties, one every 19.5 inches, flush with the ballast; oil and rust gather around the rails
      float id = floor(s / 0.495), r = hash11(id * 1.37 + 0.5);
      c = bar(t + (hash11(id + 7.0) - 0.5) * 0.09, 1.295, g.y) * stripes(s, 0.495, 0.229, g.x);
      albedo = mix(vec3(0.075, 0.060, 0.048), vec3(0.19, 0.165, 0.14), r * r) * (1.0 + 0.3 * mottle);
      albedo *= mix(1.0, 0.7 + 0.6 * vnoise(vec2(t * 3.0, s * 60.0)), close);
      albedo *= 1.0 - 0.35 * exp(-sq(abs(t) - 0.7535) / 0.012);
      rough = 0.9;
    } else if (k == 41) {
      c = bar(abs(t) - 0.7535, 0.06, g.y);
      albedo = vec3(0.26, 0.21, 0.17);
      rough = 0.6;
    } else if (k == 42) {
      // Rails set into the street: bright head, flangeway beside it, concrete panels at grade crossings
      float u = abs(t), head = bar(u - 0.7535, 0.036, g.y), groove = bar(u - 0.690, 0.027, g.y);
      float slab = p > 0.5 ? max(bar(t, h, g.y) - head - groove, 0.0) : 0.0;
      float joint = stripes(s, 2.44, 0.02, g.x);
      c = slab + head + groove;
      albedo = (vec3(0.25, 0.24, 0.22) * (1.0 + 0.2 * mottle) * (1.0 - 0.6 * joint) * slab + vec3(0.012) * groove + vec3(0.50, 0.48, 0.45) * head) / max(c, 1e-3);
      metal = head / max(c, 1e-3);
      rough = mix(0.86, 0.30, metal);
    } else if (k >= 28) {
      // Symbols from the sheet: s runs with the traffic, t across it
      float n = p, len = k == 28 ? 2.44 : k == 29 ? 2.6 : k == 30 ? 0.9 : 6.1;
      vec2 cell = vec2(mod(n, 4.0), floor(n / 4.0));
      vec2 q = vec2(saturate(0.5 + 0.5 * t / h), saturate(1.0 - s / len)); // the first row of the sheet is its top
      float d = textureLod(tMarks, (cell + clamp(q, 0.01, 0.99)) / 4.0, 0.0).r - 0.5;
      float f = max(max(g.x / len, g.y / (2.0 * h)), 0.004) * 1.4;
      c = clamp(d * 4.0 / (f * 16.0) + 0.5, 0.0, 1.0) * step(abs(t), h);
      if (k == 30) { // cast iron, polished by tyres
        albedo = mix(vec3(0.060, 0.055, 0.050), vec3(0.13, 0.125, 0.12), smoothstep(0.3, 0.7, vnoise(en * 5.0)));
        rough = 0.5;
        metal = 0.35;
      }
    }
    if (k < 40 && k != 22 && k != 23 && k != 30) {
      // Paint flakes off the high stones first and wears away under the tyres.
      float fresh = 0.55 + 0.45 * vnoise(en * 0.02 + 7.0);
      float flake = mix(0.5, vnoise(en * 26.0) * 0.6 + vnoise(en * 7.0) * 0.4, close);
      c *= mix(mix(0.72, 0.92, fresh), smoothstep(0.12, 0.42, flake + (fresh - 0.62)), close);
      albedo *= 0.86 + 0.14 * fresh + 0.10 * mottle;
      rough = 0.62;
    }
    alpha = c;
    if (alpha < 0.004) discard;
  }

  // Everything turns into the picture before it ends.
  float away = smoothstep(uFade.z * 0.45, uFade.z, dist);
  // The picture is a little brown, as if seen through summer haze; standing on the street one sees plain grey.
  if (road) albedo = mix(albedo, luma(albedo) * vec3(1.015, 1.0, 0.965), 0.85 * (1.0 - away));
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
  s.metal = metal;
  s.emissive = vec3(0.0);
  s.ao = cavity;
  s.translucency = 0.0;
  s.height = 0.0;
  outColor = vec4(shadeSurface(s, w), alpha);
}
