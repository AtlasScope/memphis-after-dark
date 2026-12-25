#ifndef MAD_FACADE
#define MAD_FACADE
// Windows with depth, bars, blinds and rooms that people light on their own schedules. Shared by the
// generated buildings and the hand-modelled landmarks. Needs mad_surface.
#include <mad_occupancy>

struct Glazing {
  vec2 size;      // one bay by one storey, metres
  vec2 hw;        // half width and half height of the opening
  float lift;     // centre of the opening above the middle of the cell
  float recess;   // how far the glass sits behind the wall face
  vec2 mull;      // spacing of upright and level bars, 0 for none
  float bar;      // half width of a bar
  vec3 frame;     // linear colours
  vec3 glass;
  float mirror;   // 0 clear glass, 1 coated and mirror-like
  float blinds;   // share of panes with blinds or curtains
  float arch;     // 0 flat head, 1 round arch
  float level;    // luminance of a fully lit pane, kcd/m2
  float cool;     // 0 household lamps, 1 office light
  int use;
  bool shop;
  bool deck;      // open parking deck instead of glass
  float seed;
};

/** Light that sunlit ground and the walls across the street throw back into the shade, per unit of albedo, kcd/m2. The probe of the sky knows a dark average ground only. */
vec3 bounced(vec3 N, float ao) { return uKeyColor * uCloudShadow * max(uKeyDir.y, 0.0) * 0.15 * (0.5 - 0.5 * N.y) * mix(0.35, 1.0, ao) / PI; }

float band(float x, float a, float b, float w) { return smoothstep(a - w, a + w, x) * (1.0 - smoothstep(b - w, b + w, x)); }

/** Light from a simple furnished room behind the glass, relative to a fully lit pane. */
vec3 room(vec2 p, vec2 size, vec3 v, vec3 rnd, vec3 tint, bool office) {
  // p: position on the glass in metres from the cell centre; v: view direction into the wall.
  float depth = office ? 7.0 : 4.2;
  vec3 dir = vec3(v.xy, max(v.z, 0.05));
  vec2 lim = (sign(dir.xy) * size * 0.5 - p) / (abs(dir.xy) + 1e-4) * sign(dir.xy);
  float tx = lim.x, ty = lim.y, tz = depth / dir.z;
  float t = min(min(tx, ty), tz);
  vec3 q = vec3(p, 0.0) + dir * t;
  float h = q.y / size.y + 0.5;
  vec3 wall = mix(vec3(0.62, 0.55, 0.44), vec3(0.66, 0.66, 0.62), rnd.x);
  vec3 c = wall * (0.55 + 0.45 * h);
  if (t == ty && dir.y > 0.0) {
    c = vec3(0.7);
    if (office) c += 5.0 * band(fract(q.x / 1.8 + rnd.y), 0.3, 0.62, 0.03) * band(fract(q.z / 2.4), 0.25, 0.75, 0.03);
    else c += 4.0 * exp(-dot(q.xz - vec2(0.0, 2.0), q.xz - vec2(0.0, 2.0)) * 5.0);
  } else if (t == ty) c = mix(vec3(0.18, 0.13, 0.09), vec3(0.3), rnd.z) * 0.8;
  else if (t == tz) c *= 0.8 - 0.5 * band(q.y, -size.y, -size.y * 0.18, 0.05) * step(0.4, hash12(floor(vec2(q.x * 1.3, rnd.y * 90.0))));
  c *= mix(1.0, 0.35, saturate(q.z / depth));
  return c * tint;
}

/** Lit share of a block of windows as wide as a pixel: distant towers keep their sparkle instead of going flat. */
float clusterShare(vec2 cell, vec2 level, float share, float lumpy, float s) {
  vec2 n = exp2(level);
  vec2 id = floor(cell / n);
  float count = max(n.x * n.y / lumpy, 1.0);
  float r = hash13(vec3(id + level * 17.3 + 0.5, s * 311.0));
  float spread = sqrt(share * (1.0 - share) / count);
  // A right-skewed spread with mean 0 and variance 1: most blocks are dim, a few are bright.
  float z = (r * r * (1.0 + 2.2 * r) - 0.883) / 0.919;
  return max(share + z * spread, 0.0);
}
float distantLit(vec2 cell, vec2 perPixel, float share, float lumpy, float s) {
  vec2 lod = max(log2(perPixel * 1.6), 0.0);
  vec2 l0 = floor(lod);
  vec2 f = lod - l0;
  float a = clusterShare(cell, l0, share, lumpy, s);
  float b = clusterShare(cell, l0 + 1.0, share, lumpy, s);
  return mix(a, b, max(f.x, f.y));
}

/** Coverage of the opening at q (metres from its centre); a is the filter width. */
float opening(vec2 q, vec2 hw, float arch, vec2 a) {
  float flatHead = (1.0 - smoothstep(-a.x, a.x, abs(q.x) - hw.x)) * (1.0 - smoothstep(-a.y, a.y, abs(q.y) - hw.y));
  if (arch < 0.5) return flatHead;
  float spring = hw.y - hw.x;
  float r = length(vec2(q.x, max(q.y - spring, 0.0)));
  float round_ = (1.0 - smoothstep(-a.x, a.x, r - hw.x)) * (1.0 - smoothstep(-a.y, a.y, -q.y - hw.y));
  return round_;
}

/** Direction of the wall seen from outside, pointing right, and the view direction in wall space. */
vec3 wallView(vec3 V, vec3 N, out vec3 T) {
  T = normalize(vec3(N.z, 0.0, -N.x) + vec3(1e-5, 0.0, 0.0));
  return vec3(dot(V, T), V.y, max(-dot(V, N), 0.03));
}

/** Average of a stripe over a pixel: d from its middle, h half its width, a the pixel's width. */
float stripe(float d, float h, float a) { return (clamp(d + a * 0.5, -h, h) - clamp(d - a * 0.5, -h, h)) / a; }
/** The same for stripes that repeat every `every` metres. */
float stripes(float x, float every, float h, float a) {
  float d = (fract(x / every + 0.5) - 0.5) * every;
  return mix(stripe(d, h, a), 2.0 * h / every, smoothstep(0.35, 0.9, a / every));
}
float rect(vec2 q, vec2 h, vec2 a) { return stripe(q.x, h.x, a.x) * stripe(q.y, h.y, a.y); }

// Ways to divide a window. 0 leaves it to the spacing in Glazing.mull.
const int PANES_SPACED = 0, PANES_SASH = 1, PANES_SASH2 = 2, PANES_SASH6 = 3, PANES_STEEL = 4, PANES_CASEMENT = 5, PANES_PICTURE = 6, PANES_RIBBON = 7, PANES_CURTAIN = 8,
  PANES_FIXED = 9, PANES_SLIDER = 10, PANES_DECK = 11, PANES_STAINED = 12, PANES_LOFT = 13, PANES_SLIT = 14, PANES_PAIR = 15, PANES_SHOP = 16, PANES_DOORS = 17, PANES_OVER1 = 18;

/** Share of a pixel covered by the bars of a window. q: metres from its centre, h: its half size. */
float paneBars(int panes, vec2 q, vec2 h, vec2 a, float bar) {
  float b = 0.0;
  float rail = stripe(q.y, 0.032, a.y); // where the two sashes meet
  if (panes == PANES_SASH) b = rail;
  else if (panes == PANES_SASH2) b = max(rail, stripe(q.x, 0.016, a.x));
  else if (panes == PANES_SASH6) b = max(rail, max(stripe(abs(q.x) - h.x / 3.0, 0.012, a.x), stripe(abs(q.y) - h.y * 0.5, 0.012, a.y)));
  else if (panes == PANES_OVER1) b = max(rail, step(0.0, q.y) * max(stripe(abs(q.x) - h.x / 3.0, 0.012, a.x), stripe(q.y - h.y * 0.5, 0.012, a.y)));
  else if (panes == PANES_STEEL) b = max(stripes(q.x, 2.0 * h.x / max(floor(h.x * 4.2), 1.0), 0.015, a.x), stripes(q.y + h.y, 2.0 * h.y / max(floor(h.y * 3.6), 1.0), 0.015, a.y));
  else if (panes == PANES_CASEMENT) b = max(stripe(q.x, 0.03, a.x), max(stripe(abs(q.x) - h.x * 0.5, 0.012, a.x), stripes(q.y + h.y, h.y * 0.5, 0.012, a.y)));
  else if (panes == PANES_PICTURE) b = max(stripe(abs(q.x) - h.x * 0.52, 0.035, a.x), stripe(q.y, 0.025, a.y) * step(h.x * 0.52, abs(q.x)));
  else if (panes == PANES_RIBBON) b = stripes(q.x + h.x, 2.0 * h.x / max(round(h.x * 1.4), 1.0), 0.03, a.x);
  else if (panes == PANES_FIXED) b = max(stripe(q.x + h.x * 0.3, 0.03, a.x), stripe(q.y + h.y * 0.45, 0.03, a.y));
  else if (panes == PANES_SLIDER) b = stripe(q.x, 0.03, a.x);
  else if (panes == PANES_STAINED) b = max(stripes(q.x, 0.34, 0.014, a.x), stripes(q.y, 0.46, 0.014, a.y));
  else if (panes == PANES_LOFT) b = max(stripe(abs(q.x) - h.x * 0.5, 0.045, a.x), max(stripe(q.y - h.y * 0.42, 0.035, a.y), stripe(q.y + h.y * 0.18, 0.025, a.y) * step(h.x * 0.5, abs(q.x))));
  else if (panes == PANES_PAIR) b = max(rail, stripe(q.x, 0.07, a.x));
  else if (panes == PANES_SHOP) b = max(stripes(q.x + h.x, 2.0 * h.x / max(round(h.x * 1.1), 1.0), 0.028, a.x), 0.0);
  else if (panes == PANES_DOORS) b = max(max(stripe(q.x, 0.05, a.x), stripe(abs(q.x) - h.x, 0.09, a.x)), max(stripe(q.y + h.y, 0.2, a.y), stripe(q.y - h.y, 0.09, a.y)));
  // The frame itself.
  float frame = 1.0 - stripe(q.x, h.x - bar, a.x) * stripe(q.y, h.y - bar, a.y);
  return max(b, frame);
}

/**
 * What stands right behind a shop window, where daylight still reaches it: goods on a low stage, figures, a curtain on a
 * rod, or paper on the glass of an empty shop. gp: metres from the middle of the pane. Returns the colour as seen from
 * outside by day and how much of the view it takes.
 */
vec4 shopWindow(vec2 gp, vec2 hw, vec3 v, float shop, float pane, vec2 px) {
  vec3 h = hash32(vec2(shop * 61.7, 3.0)), hue = hash32(vec2(shop * 37.3, 5.0));
  float a = max(px.x, px.y) * 1.2;
  if (h.x < 0.14) {
    float edge = min(2.05, hw.y * 1.7) + 0.08 * sin(gp.x * 2.3 + shop * 40.0);
    vec3 paper = hue.x < 0.6 ? vec3(0.30, 0.23, 0.15) : vec3(0.42, 0.42, 0.40);
    return vec4(paper * (0.88 + 0.12 * sin(gp.x * 5.0 + gp.y * 1.7)), 0.92 * stripe(gp.y + hw.y - edge * 0.5, edge * 0.5, a));
  }
  vec2 q = gp + v.xy / max(v.z, 0.25) * 0.7;
  float y = q.y + hw.y;
  if (h.x < 0.34) {
    float fold = mix(0.8, 0.8 + 0.2 * sin(q.x * 38.0 + 2.0 * sin(q.x * 5.0 + shop * 20.0)), 1.0 - smoothstep(0.02, 0.09, a));
    return vec4(mix(vec3(0.60, 0.57, 0.50), hue * 0.45, 0.35) * fold * 0.45, 0.95 * stripe(y - 0.6, 0.6, a));
  }
  bool figures = h.x > 0.72;
  float w = figures ? 0.9 : 0.45 + 0.5 * hue.x, i = floor(q.x / w), x = (fract(q.x / w) - 0.5) * w, z = y - 0.24;
  vec3 r = hash32(vec2(i + pane * 17.0, shop * 91.0)), dye = 0.03 + 0.5 * pow(hash32(vec2(i * 3.1 + pane * 11.0, shop * 53.0)), vec3(1.8));
  // Most goods are white, wood or dark; a few have a colour.
  dye = mix(vec3(1.0, 0.92, 0.80) * dot(dye, vec3(0.4)), dye, r.z < 0.22 ? 0.75 : 0.15);
  float body;
  if (figures) {
    body = max(rect(vec2(x, z - 1.15), vec2(0.19, 0.31), vec2(a)), rect(vec2(x, z - 0.44), vec2(0.12, 0.44), vec2(a)));
    body = max(body, 1.0 - smoothstep(0.09, 0.09 + a, length(vec2(x, z - 1.6)))) * step(r.x, 0.72);
    dye = z > 1.47 ? vec3(0.5, 0.42, 0.36) : z > 0.86 ? dye : dye.zxy * 0.4;
  } else {
    float tall = 0.2 + 0.8 * r.x * r.x;
    body = rect(vec2(x + (r.y - 0.5) * 0.15, z - tall * 0.5), vec2(w * (0.18 + 0.2 * r.z), tall * 0.5), vec2(a));
  }
  float stage = stripe(y - 0.12, 0.12, a);
  return vec4(mix(vec3(0.24, 0.20, 0.15), dye, body) * 0.45, max(stage, body));
}

/**
 * Puts one window cell into a wall. p: metres from the cell centre, px: metres per pixel, V: from eye to surface,
 * right: +1 when p.x grows to the viewer's right, -1 otherwise. Returns the share of the pixel that is opening.
 */
float glaze(inout Surface s, Glazing g, int panes, vec2 cell, vec2 p, vec2 px, vec3 V, float right, float dist, float grid) {
  vec3 N = s.normal, T;
  vec3 vt = wallView(V, N, T);
  vt.x *= right;
  vec3 rnd = hash32(cell * vec2(7.13, 3.71) + vec2(g.seed * 91.7, dot(floor(N.xz * 4.0), vec2(3.0, 7.0))));
  // How much of a cell fits in a pixel decides between drawing windows and averaging them.
  vec2 cellPx = px / g.size;
  float average = smoothstep(0.42, 1.1, max(cellPx.x, cellPx.y));
  float share = min(4.0 * g.hw.x * g.hw.y * (g.arch > 0.5 ? 0.9 : 1.0) / (g.size.x * g.size.y), 1.0);
  vec2 a = px * 0.6;
  vec2 off = p - vec2(0.0, g.lift);
  float hole = opening(off, g.hw, g.arch, a);

  // Where the sight line meets the recessed glass.
  vec2 gp = off + vt.xy / vt.z * g.recess;
  float glass = mix(opening(gp, g.hw, g.arch, a), 1.0, smoothstep(0.15, 0.5, cellPx.x)) * hole;

  float bars = 0.0;
  if (panes == PANES_SPACED) {
    if (g.mull.x > 0.0) bars = 1.0 - smoothstep(g.bar, g.bar + a.x * 1.5, abs(fract(gp.x / g.mull.x + 0.5) - 0.5) * g.mull.x);
    if (g.mull.y > 0.0) bars = max(bars, 1.0 - smoothstep(g.bar, g.bar + a.y * 1.5, abs(fract((gp.y + g.hw.y) / g.mull.y + 0.5) - 0.5) * g.mull.y));
    bars = max(bars, 1.0 - smoothstep(g.bar, g.bar + a.x * 1.5, g.hw.x - abs(gp.x)));
    bars = max(bars, 1.0 - smoothstep(g.bar, g.bar + a.y * 1.5, g.hw.y - abs(gp.y)));
    bars *= 1.0 - smoothstep(0.7, 2.5, max(px.x, px.y) / g.bar * 0.5);
  } else bars = paneBars(panes, gp, g.hw, px, g.bar);

  // Glass: a dark pane that mirrors its surroundings, never quite flat.
  vec3 tilt = (rnd - 0.5) * mix(0.035, 0.014, g.mirror);
  vec3 GN = normalize(N + T * tilt.x + vec3(0.0, tilt.y, 0.0));
  float edge = g.hw.y * (1.6 * rnd.z - 0.9);
  float blind = step(1.0 - g.blinds, rnd.y) * smoothstep(edge, edge + 0.05, gp.y);
  // Homes have curtains as well, drawn to the sides.
  if (panes != PANES_SPACED && g.cool < 0.5 && !g.shop && rnd.x < 0.55) blind = max(blind, smoothstep(g.hw.x * (0.35 + rnd.z * 0.5), g.hw.x * (0.4 + rnd.z * 0.5), abs(gp.x)) * 0.9);
  vec3 pane = mix(g.glass, vec3(0.34, 0.32, 0.28), blind * mix(0.55, 0.15, g.mirror));

  vec4 goods = vec4(0.0);
  if (g.shop && panes != PANES_DOORS && dist < 140.0) {
    goods = shopWindow(gp, g.hw, vt, g.seed, cell.x, px);
    goods.a *= 1.0 - smoothstep(90.0, 140.0, dist);
    pane = mix(pane, goods.rgb, goods.a);
  }

  // Lamps inside.
  vec2 lit = occupancy(g.use, g.shop, cell, g.seed, rnd);
  bool office = g.cool > 0.5;
  vec3 tint = office ? mix(blackbody(3500.0), blackbody(4600.0), rnd.z) : mix(blackbody(2500.0), blackbody(3300.0), rnd.z);
  float full = g.level * uWindowLevel * grid;
  float level = lit.x * full * mix(0.35, 1.5, rnd.x * rnd.x);
  vec3 inside = tint * 0.55;
  if (g.deck) {
    // Open deck: columns, a dark void and strip lights under each slab.
    inside = blackbody(4300.0) * (0.10 + 0.9 * exp(-pow((gp.y - g.hw.y * 0.8) / 0.25, 2.0)) * (0.35 + 0.65 * band(fract(gp.x / 6.0 + rnd.x), 0.2, 0.5, 0.05)));
    level = full * mix(0.45, 1.0, uNight);
    pane = vec3(0.03);
  } else {
    if (dist < 420.0) inside = mix(room(gp, g.size, vt, rnd, tint, office), inside, smoothstep(250.0, 420.0, dist));
    inside = mix(inside, tint * vec3(0.62, 0.56, 0.46), blind * 0.8);
    inside = mix(inside, tint * goods.rgb * 2.4, goods.a);
  }
  vec3 emit = inside * level * mix(1.0, 0.6, g.mirror);
  if (average > 0.0) {
    vec3 far = mix(blackbody(office ? 4000.0 : 2850.0), tint, 0.4);
    float lumps = g.use == 1 && !g.shop ? 3.0 : 1.3;
    float k = g.deck ? 0.35 : distantLit(cell, cellPx, lit.y, lumps, g.seed + dot(floor(N.xz * 4.0), vec2(0.13, 0.37)));
    emit = mix(emit, far * full * 0.5 * k, average);
  }

  float open = mix(glass, share, average);
  float jamb = mix(hole - glass, 0.0, average);
  s.albedo = mix(s.albedo, s.albedo * 0.72, jamb);
  s.ao *= 1.0 - 0.35 * jamb;
  float barred = open * bars * (1.0 - average);
  s.albedo = mix(s.albedo, g.frame, barred);
  float g0 = open - barred;
  s.albedo = mix(s.albedo, pane, g0);
  s.rough = mix(s.rough, g.deck ? 0.9 : 0.05 + 0.06 * rnd.x * (1.0 - g.mirror), g0);
  s.metal = max(s.metal, g0 * g.mirror * 0.55);
  if (g.mirror > 0.0) s.albedo = mix(s.albedo, max(g.glass * 5.0, vec3(0.18)), g0 * g.mirror * 0.8);
  s.normal = normalize(mix(N, GN, g0 * (1.0 - average)));
  s.emissive += emit * g0;
  return open;
}
float glaze(inout Surface s, Glazing g, vec2 cell, vec2 p, vec2 px, vec3 V, float right, float dist, float grid) {
  return glaze(s, g, PANES_SPACED, cell, p, px, V, right, dist, grid);
}
#endif
