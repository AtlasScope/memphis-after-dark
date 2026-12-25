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
  int use;        // see mad_occupancy; 16 more behind shop panes: a known room instead of one drawn by lot, see glaze()
  bool shop;
  bool deck;      // open parking deck instead of glass
  float seed;
};

/** Light that sunlit ground and the walls across the street throw back into the shade, per unit of albedo, kcd/m2. The probe of the sky knows a dark average ground only. */
vec3 bounced(vec3 N, float ao) { return uKeyColor * uCloudShadow * max(uKeyDir.y, 0.0) * 0.15 * (0.5 - 0.5 * N.y) * mix(0.35, 1.0, ao) / PI; }

/** Height of the pane's lower edge above the street, metres: goods are only set out where people walk past. */
float gFoot = 0.0;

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
/** The same for stripes that repeat every `every` metres. With fewer than two pixels to a repeat they would break into false patterns, so by then only their mean is left. */
float stripes(float x, float every, float h, float a) {
  float d = (fract(x / every + 0.5) - 0.5) * every;
  return mix(stripe(d, h, a), 2.0 * h / every, smoothstep(0.18, 0.42, a / every));
}
float rect(vec2 q, vec2 h, vec2 a) { return stripe(q.x, h.x, a.x) * stripe(q.y, h.y, a.y); }

// Ways to divide a window. 0 leaves it to the spacing in Glazing.mull.
const int PANES_SPACED = 0, PANES_SASH = 1, PANES_SASH2 = 2, PANES_SASH6 = 3, PANES_STEEL = 4, PANES_CASEMENT = 5, PANES_PICTURE = 6, PANES_RIBBON = 7, PANES_CURTAIN = 8,
  PANES_FIXED = 9, PANES_SLIDER = 10, PANES_DECK = 11, PANES_STAINED = 12, PANES_LOFT = 13, PANES_SLIT = 14, PANES_PAIR = 15, PANES_SHOP = 16, PANES_DOORS = 17, PANES_OVER1 = 18, PANES_OLD_SHOP = 19;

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
  else if (panes == PANES_OLD_SHOP) {
    // Plate glass, and a row of small lights above the bar that carries the awning
    float up = q.y + h.y - 2.02;
    b = up > 0.0 ? stripes(q.x + h.x, 2.0 * h.x / max(round(h.x * 4.4), 1.0), 0.014, a.x) : stripes(q.x + h.x, 2.0 * h.x / max(round(h.x * 1.1), 1.0), 0.028, a.x);
    b = max(b, stripe(up, 0.07, a.y));
  }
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
  float w = figures ? 1.15 : 0.45 + 0.5 * hue.x, i = floor(q.x / w), x = (fract(q.x / w) - 0.5) * w, z = y - 0.24;
  vec3 r = hash32(vec2(i + pane * 17.0, shop * 91.0)), dye = 0.03 + 0.5 * pow(hash32(vec2(i * 3.1 + pane * 11.0, shop * 53.0)), vec3(1.8));
  // Most goods are white, wood or dark; a few have a colour.
  dye = mix(vec3(1.0, 0.92, 0.80) * dot(dye, vec3(0.4)), dye, r.z < 0.22 ? 0.75 : 0.15);
  float body;
  if (figures) {
    // A figure with shoulders, waist and hips in a coat or a dress; every other one stops at the neck
    x += 0.2 * (r.y - 0.5);
    float skirt = step(0.5, r.y) * step(r.z, 0.7), hip = 0.155 + skirt * 0.13 * (1.0 - smoothstep(0.55, 0.95, z));
    float wide = mix(hip, 0.125, smoothstep(0.88, 1.06, z));
    wide = mix(wide, 0.205, smoothstep(1.08, 1.33, z));
    wide = mix(wide, 0.05, smoothstep(1.38, 1.47, z));
    body = stripe(x, wide, a) * stripe(z - 1.02, 0.5, a);
    float leg = stripe(abs(x) - 0.075, 0.052 - 0.018 * (1.0 - smoothstep(0.0, 0.5, z)), a) * stripe(z - 0.28, 0.28, a);
    if (r.z < 0.55) body = max(body, 1.0 - smoothstep(1.0, 1.0 + a / 0.08, length(vec2(x / 0.075, (z - 1.61) / 0.11))));
    body = max(body, leg) * step(r.x, 0.72);
    float round_ = 0.6 + 0.5 * saturate(1.0 - abs(x) / max(wide, 0.05)) + 0.12 * sin(x * 60.0 + z * 3.0) * step(z, 1.3) * skirt;
    dye = (z > 1.46 || (z < 0.53 && skirt > 0.5) ? vec3(0.27, 0.24, 0.21) : z > 0.98 || skirt > 0.5 ? dye : dye.zxy * 0.4) * round_;
  } else {
    // Boxes, jars and lamps on stands
    float tall = 0.2 + 0.8 * r.x * r.x, half_ = w * (0.18 + 0.2 * r.z), k = saturate(z / tall);
    x += (r.y - 0.5) * 0.15;
    float jar = half_ * (0.35 + 0.65 * sin(PI * min(k * 0.85 + 0.12, 1.0))), stand = k < 0.55 ? 0.03 + 0.09 * step(k, 0.06) : half_ * (1.35 - k * 0.6);
    float wide = r.y < 0.4 ? half_ : r.y < 0.72 ? jar : stand;
    body = stripe(x, wide, a) * stripe(z - tall * 0.5, tall * 0.5, a);
    dye *= (0.62 + 0.5 * saturate(1.0 - abs(x) / max(wide, 0.02))) * (r.y < 0.4 ? 1.0 - 0.4 * stripe(z - tall * 0.78, 0.006, a) : 1.0);
  }
  float stage = stripe(y - 0.12, 0.12, a);
  return vec4(mix(vec3(0.24, 0.20, 0.15), dye, body) * 0.45, max(stage, body));
}

/** Goods on shelves: u along the wall and y above the floor, metres. */
vec3 shelves(float u, float y, float seed, float a) {
  const float ROW = 0.42;
  float j = floor(y / ROW), up = y - j * ROW, w = 0.15 + 0.2 * hash12(vec2(j, seed * 7.0)), i = floor(u / w);
  vec3 r = hash32(vec2(i + j * 37.0, seed * 91.0)), dye = 0.03 + 0.5 * pow(hash32(vec2(i * 3.1 + j * 11.0, seed * 53.0)), vec3(2.0));
  float tall = ROW * (0.4 + 0.45 * r.x);
  dye = mix(vec3(0.50, 0.44, 0.35) * (0.15 + 0.85 * r.y * r.y), dye, r.z < 0.3 ? 0.6 : 0.15);
  vec3 c = mix(vec3(0.075, 0.065, 0.052), dye, rect(vec2((fract(u / w) - 0.5) * w, up - tall * 0.5), vec2(w * 0.43, tall * 0.5), vec2(a)));
  c *= 1.0 - 0.5 * smoothstep(0.55, 1.0, up / ROW); // the shelf above throws its shadow
  return mix(c, vec3(0.40, 0.36, 0.30), max(stripe(up, 0.018, a), stripe(up - ROW, 0.018, a)));
}

/** Clothes on a rail: shirts and coats side by side, most of them dark or white. */
vec3 rail(float u, float y, float seed, float a, out float cover) {
  float i = floor(u / 0.075);
  vec3 r = hash32(vec2(i, seed * 91.0)), dye = pow(hash32(vec2(floor(i / 7.0) * 3.1, seed * 53.0)), vec3(2.0)) * 0.5;
  float hem = 0.62 + 0.25 * hash12(vec2(floor(i / 7.0), seed)) + 0.05 * r.x, x = fract(u / 0.075) - 0.5;
  cover = max(stripe(y - (hem + 1.42) * 0.5, (1.42 - hem) * 0.5, a), stripe(y - 1.5, 0.014, a));
  return y > 1.47 ? vec3(0.35) : mix(vec3(0.55, 0.52, 0.48) * r.y * r.y, dye, r.z < 0.5 ? 0.75 : 0.25) * (0.55 + 0.6 * (0.5 - abs(x)) + 0.25 * (y - 1.0));
}

/** Somebody seen across a room, standing or on a chair. p: metres from the middle and above the floor. Colour, and in a how much they cover. */
vec4 somebody(vec2 p, vec3 r, bool sits, float a) {
  float drop = sits ? 0.36 : 0.0;
  p.y += drop;
  p.x += 0.05 * (r.y - 0.5) * smoothstep(0.8, 1.6, p.y);
  float head = 1.0 - smoothstep(0.1, 0.1 + a, length((p - vec2(0.0, 1.6)) * vec2(1.15, 0.95)));
  float slope = 0.225 - 0.10 * smoothstep(1.32, 1.46, p.y) - 0.05 * (1.0 - smoothstep(0.95, 1.2, p.y));
  float body = stripe(p.x, slope, a) * stripe(p.y - 1.14, 0.32, a), legs = stripe(p.x, 0.15, a) * stripe(p.y - 0.42, 0.42, a);
  vec3 skin = mix(vec3(0.075, 0.042, 0.028), vec3(0.42, 0.28, 0.20), r.x * r.x), cloth = 0.022 + 0.2 * pow(hash32(vec2(r.z * 91.0, r.y * 57.0)), vec3(2.4));
  cloth = mix(vec3(luma(cloth)), cloth, 0.45);
  vec3 c = p.y > 1.47 ? mix(skin, vec3(0.02), step(0.66 + 0.3 * r.y, p.y - 0.93)) : p.y > 0.83 ? cloth : cloth.zxy * 0.35;
  return vec4(c, max(head, max(body, legs)));
}

float segment(vec2 p, vec2 a, vec2 b) { p -= a; b -= a; return length(p - b * saturate(dot(p, b) / dot(b, b))); }
/** The little sign in the window that says OPEN, red in a blue ring. q: metres from its middle. */
vec3 openSign(vec2 q, float a) {
  if (abs(q.x) > 0.42 || abs(q.y) > 0.24) return vec3(0.0);
  float ring = abs(length(q / vec2(0.36, 0.18)) - 1.0) * 0.2, d = abs(length((q - vec2(-0.20, 0.0)) / vec2(0.05, 0.075)) - 1.0) * 0.06;
  vec2 p = q + vec2(0.07, 0.0), e = q - vec2(0.06, 0.0), n = q - vec2(0.19, 0.0);
  d = min(d, min(segment(p, vec2(-0.045, -0.075), vec2(-0.045, 0.075)), min(segment(p, vec2(-0.045, 0.075), vec2(0.025, 0.065)), min(segment(p, vec2(0.035, 0.055), vec2(0.03, 0.01)), segment(p, vec2(0.025, 0.0), vec2(-0.045, 0.0))))));
  d = min(d, min(segment(e, vec2(-0.045, -0.075), vec2(-0.045, 0.075)), min(segment(e, vec2(-0.045, 0.075), vec2(0.035, 0.075)), min(segment(e, vec2(-0.045, 0.0), vec2(0.025, 0.0)), segment(e, vec2(-0.045, -0.075), vec2(0.035, -0.075))))));
  d = min(d, min(segment(n, vec2(-0.045, -0.075), vec2(-0.045, 0.075)), min(segment(n, vec2(-0.045, 0.075), vec2(0.04, -0.075)), segment(n, vec2(0.04, -0.075), vec2(0.04, 0.075)))));
  float w = 0.007, k = w / (w + a * 0.5);
  return k * (vec3(9.0, 0.7, 0.35) * (1.0 - smoothstep(w, w + a, d)) + vec3(0.5, 1.6, 9.0) * (1.0 - smoothstep(w, w + a, ring))) + 0.25 * exp(-d * 30.0) * vec3(1.0, 0.08, 0.04);
}

/**
 * A bar, a store or a lobby behind its window. gp: metres from the middle of the pane, x: metres from the left wall of the shop,
 * `wide` its width, top and low: ceiling and floor from the middle of the pane, v: direction into the building, h: what kind of
 * shop it is, busy: share of the places taken. Light relative to a fully lit pane.
 */
vec3 shopInside(vec2 gp, float x, float wide, float top, float low, vec3 v, vec3 h, float busy, vec2 px) {
  bool bar = h.x < 0.42, store = !bar && h.x < 0.76, clothes = store && h.x > 0.60, hall = h.x > 0.93;
  float deep = bar ? 8.0 + 5.0 * h.y : store ? 9.0 + 6.0 * h.y : hall ? 11.0 : 6.0 + 3.0 * h.y, seed = h.z * 7.0 + h.y;
  vec3 d = vec3(abs(v.x) < 1e-3 ? 1e-3 : v.x, abs(v.y) < 1e-3 ? 1e-3 : v.y, max(v.z, 0.06));
  float tx = ((d.x > 0.0 ? wide : 0.0) - x) / d.x, ty = ((d.y > 0.0 ? top : low) - gp.y) / d.y, tz = deep / d.z, t = min(min(tx, ty), tz);
  vec3 q = vec3(x, gp.y - low, 0.0) + d * t;
  float high = top - low, a = 0.012 + 2.0 * max(px.x, px.y) + 0.004 * t;
  vec3 paint = mix(vec3(0.5, 0.47, 0.41), hash32(vec2(seed * 31.0, 8.0)) * 0.55, bar ? 0.6 : 0.2), c;
  // Lamps hang over the tables of a bar and in rows along a store; a lobby has panels in its ceiling.
  vec2 cell = bar ? vec2(1.9, 2.3) : store ? vec2(2.4, 1.5) : vec2(1.8, 2.4), off = (fract(q.xz / cell) - 0.5) * cell;
  float pool = exp(-dot(off, off) * 1.3), dusk = bar ? 0.10 : 0.42;
  if (t == ty && d.y > 0.0) {
    c = paint * (bar ? 0.10 : 0.30);
    if (store) c += 7.0 * stripe(off.x, 0.06, a);
    else if (!bar) c += 3.5 * rect(off, vec2(0.3, 0.6), vec2(a));
  } else if (t == ty) {
    vec3 boards = bar ? vec3(0.13, 0.08, 0.05) * (0.7 + 0.6 * hash12(vec2(floor(q.x / 0.13), seed))) : mix(vec3(0.20, 0.19, 0.175), vec3(0.24, 0.17, 0.11), step(0.5, h.y));
    c = boards * (dusk + (bar ? 1.5 : 0.6) * pool);
  } else {
    bool back = t == tz;
    float u = back ? q.x : q.z + (d.x > 0.0 ? 50.0 : 0.0);
    c = paint * (dusk * 1.6 + 0.35 * (1.0 - smoothstep(high * 0.4, high, q.y)));
    if (clothes) {
      float hung;
      vec3 cloth = rail(u, q.y, seed, a, hung);
      c = mix(c * 0.8, cloth, hung * step(0.25, hash12(vec2(floor(u / 2.1), seed * 5.0))));
    } else if (store && q.y < 2.3) c = shelves(u, q.y, seed, a) * (0.7 + 0.5 * q.y / 2.3);
    else if (bar && back) {
      // Bottles in front of a lit mirror, the counter below them.
      float y = q.y - 1.25, j = floor(y / 0.42), i = floor(q.x / 0.09);
      vec3 r = hash32(vec2(i + j * 19.0, seed * 17.0));
      if (y > 0.0 && y < 1.26 && abs(q.x - wide * 0.5) < min(wide * 0.36, 6.5)) {
        float bottle = rect(vec2((fract(q.x / 0.09) - 0.5) * 0.09, fract(y / 0.42) * 0.42 - 0.13), vec2(0.032, 0.11 + 0.05 * r.x), vec2(a)) * step(r.y, 0.86);
        c = mix(vec3(1.5, 1.15, 0.7), mix(vec3(0.35, 0.14, 0.03), vec3(0.10, 0.22, 0.09), step(0.6, r.z)) * (0.6 + 1.4 * r.z), bottle) * (0.5 + 0.5 * exp(-fract(y / 0.42) * 2.5));
        c = mix(c, vec3(0.05), stripe(fract(y / 0.42) * 0.42, 0.02, a));
      } else if (q.y < 1.08) c = vec3(0.16, 0.085, 0.045) * (0.35 + 0.8 * smoothstep(0.98, 1.06, q.y));
    } else {
      // Pictures on the wall, each with its own small light.
      float w = bar ? 1.7 : 2.6, k = floor(u / w), m = (fract(u / w) - 0.5) * w;
      vec3 r = hash32(vec2(k, seed * 23.0));
      float frame = rect(vec2(m, q.y - 1.65), vec2(0.26 + 0.3 * r.x, 0.24 + 0.2 * r.y), vec2(a)) * step(0.3, r.z), art = rect(vec2(m, q.y - 1.65), vec2(0.21 + 0.3 * r.x, 0.19 + 0.2 * r.y), vec2(a)) * step(0.3, r.z);
      c *= 1.0 + 1.2 * exp(-dot(vec2(m, q.y - 1.9), vec2(m, q.y - 1.9)) * 2.0) * step(0.3, r.z);
      c = mix(mix(c, vec3(0.05), frame), mix(vec3(0.16), 0.03 + 0.4 * hash32(vec2(k * 5.0 + floor(m * 4.0), seed * 3.0 + floor(q.y * 5.0))), 0.5), art);
    }
  }
  // Less light where two walls meet: the middle one of the distances to walls, floor and back.
  vec3 rim = vec3(min(q.x, wide - q.x), min(q.y, high - q.y), deep - q.z);
  c *= 1.0 - 0.4 * exp(-3.0 * (rim.x + rim.y + rim.z - max(rim.x, max(rim.y, rim.z)) - min(rim.x, min(rim.y, rim.z))));
  // What stands in the room, in three rows one behind the other.
  for (int i = 0; i < 3; i++) {
    float z = bar ? 1.15 + 2.3 * float(i) : 2.0 + 2.5 * float(i), tp = z / d.z;
    if (tp >= t) break;
    vec2 p = vec2(x + d.x * tp, gp.y + d.y * tp - low);
    float w = bar ? 1.9 : store ? 3.2 : 2.7, k = floor(p.x / w), m = (p.x / w - k - 0.5) * w, light = bar ? 0.32 + 0.8 * exp(-pow(p.y - 0.95, 2.0) * 2.0 - m * m * 0.7) : 0.7;
    vec3 r = hash32(vec2(k * 3.0 + float(i) * 29.0, seed * 41.0)), r2 = hash32(vec2(k * 5.0 + float(i) * 13.0, seed * 67.0));
    vec4 it = vec4(0.0);
    if (bar) {
      // A table for two, the lamp over it, and whoever sits there
      it = vec4(vec3(0.17, 0.10, 0.06) * 1.6, max(rect(vec2(m, p.y - 0.735), vec2(0.40, 0.022), vec2(a)), rect(vec2(m, p.y - 0.36), vec2(0.03, 0.36), vec2(a))));
      for (int j = 0; j < 2; j++) {
        float side = j == 0 ? -0.62 : 0.62;
        float seat = max(rect(vec2(m - side * 1.28, p.y - 0.66), vec2(0.02, 0.26), vec2(a)), rect(vec2(m - side, p.y - 0.44), vec2(0.2, 0.02), vec2(a)));
        it = mix(it, vec4(0.07, 0.045, 0.03, 1.0), seat * (1.0 - it.a));
        vec3 who = j == 0 ? r : r2;
        if (who.z < busy) { vec4 one = somebody(vec2(m - side, p.y), who.yxz, true, a); it = mix(it, vec4(one.rgb, 1.0), one.a); }
      }
      float lampY = min(high - 0.5, 2.05), shade = rect(vec2(m, p.y - lampY), vec2(0.13 - 0.5 * (p.y - lampY), 0.075), vec2(a)), wire = rect(vec2(m, (p.y + high) * 0.5 - (lampY + high) * 0.5), vec2(0.008, (high - lampY) * 0.25), vec2(a));
      c = mix(c, vec3(0.03), 0.6 * wire);
      it = mix(it, vec4(vec3(9.0, 7.6, 5.4) / light, 1.0), shade);
    } else if (store) {
      float gap = step(abs(m), 1.12), tall = 1.05 + 0.4 * r.x;
      if (clothes) {
        float hung;
        vec3 cloth = rail(p.x + 7.0 * float(i), p.y, seed + float(i), a, hung);
        it = vec4(mix(vec3(0.3), cloth, hung), max(hung * gap, stripe(abs(m) - 1.12, 0.014, a) * step(p.y, 1.5)));
      } else if (gap > 0.0 && p.y < tall + a) it = vec4(shelves(p.x + 7.0 * float(i), p.y, seed + float(i), a), stripe(p.y - tall * 0.5, tall * 0.5, a));
      if (r2.z < busy * 0.6) { vec4 one = somebody(vec2(m - (r2.x < 0.5 ? -1.0 : 1.0) * (0.9 + 0.5 * r2.y), p.y), r2.yxz, false, a); it = mix(it, vec4(one.rgb, 1.0), one.a); }
    } else if (hall) {
      // People stand about in twos and threes
      for (int j = 0; j < 3; j++) {
        vec3 who = j == 0 ? r : j == 1 ? r2 : fract(r + r2);
        if (who.z < busy) { vec4 one = somebody(vec2(m - 0.8 + 0.8 * float(j) + 0.5 * (who.x - 0.5), p.y), who.yxz, false, a); it = mix(it, vec4(one.rgb, 1.0), one.a); }
      }
    } else if (i == 0 || r.z < 0.4) {
      // A sofa, a plant in a pot, a desk further in
      if (r.x < 0.5) it = vec4(mix(vec3(0.09, 0.085, 0.08), r2 * r2 * 0.3, 0.4), max(rect(vec2(m, p.y - 0.42), vec2(0.85, 0.2), vec2(a)), max(rect(vec2(m, p.y - 0.6), vec2(0.78, 0.24), vec2(a)), rect(vec2(abs(m) - 0.86, p.y - 0.42), vec2(0.09, 0.26), vec2(a)))));
      else {
        float leaf = fbm(vec2(m * 5.0 + r.y * 40.0, p.y * 4.0)), crown = length(vec2(m, (p.y - 1.25) * 0.62));
        it = vec4(vec3(0.045, 0.085, 0.03) * (0.6 + leaf), smoothstep(0.50, 0.62, leaf + 0.42 - crown) * step(0.5, p.y));
        it = mix(it, vec4(0.35, 0.33, 0.30, 1.0), rect(vec2(m, p.y - 0.25), vec2(0.17, 0.25), vec2(a)));
      }
      if (r2.z < busy * 0.35) { vec4 one = somebody(vec2(m - 0.9 + r2.x * 0.6, p.y), r2.yxz, false, a); it = mix(it, vec4(one.rgb, 1.0), one.a); }
    }
    c = mix(c, it.rgb * light, it.a);
    if (it.a > 0.98) break;
  }
  vec3 mean = bar ? vec3(0.20, 0.17, 0.13) : store ? vec3(0.27, 0.25, 0.22) : vec3(0.34, 0.32, 0.29);
  c = mix(c, mean, smoothstep(0.05, 0.22, max(px.x, px.y)));
  if (h.y > 0.45) c += openSign(vec2(x + d.x * 0.12 / d.z - wide * 0.27, gp.y + d.y * 0.12 / d.z - low - 1.75), max(px.x, px.y) * 1.5) * step(0.02, busy);
  return c * (bar ? blackbody(2450.0 + 350.0 * h.y) : store ? blackbody(3400.0 + 1300.0 * h.y) : blackbody((hall ? 4000.0 : h.x > 0.91 ? 3400.0 : 3000.0) + 900.0 * h.y));
}

/**
 * An open parking level behind its opening: slabs, columns, lamps in a row over the lane and the cars on both sides of it.
 * gp: metres from the middle of the opening, at: metres along the wall, top and low: heights of the two slabs, v: direction
 * into the building, px: metres per pixel. Returns the light of the lamps, `day` how much daylight comes back out.
 */
vec3 parkingLevel(vec2 gp, float at, float top, float low, vec3 v, float seed, vec2 px, out vec3 day) {
  const float LANE = 8.7, DEEP = 17.4, APART = 7.6, STALL = 2.75;
  vec3 d = vec3(v.xy, max(v.z, 0.06)), slab = vec3(0.30, 0.29, 0.27), c;
  float rise = abs(d.y) < 1e-3 ? 1e-3 : d.y, ty = ((rise > 0.0 ? top : low) - gp.y) / rise, tz = DEEP / d.z, t = min(ty, tz);
  vec3 q = vec3(at, gp.y, 0.0) + d * t;
  vec2 lamp = vec2((fract(q.x / APART + seed * 9.0) - 0.5) * APART, q.z - LANE);
  float near = exp(-dot(lamp, lamp) * 0.22), a = 0.02 + 2.5 * max(px.x, px.y) + 0.01 * t;
  day = slab;
  if (tz < ty) c = q.y < low + 1.05 ? slab * 0.35 : vec3(0.012); // the parapet across, and the night above it
  else if (rise > 0.0) c = slab * (0.14 + 0.5 * near) + 13.0 * stripe(lamp.y, 0.09, a) * stripe(lamp.x, 0.6, a);
  else c = slab * (0.24 + 0.9 * near) * mix(1.0, 0.6, stripes(q.x, STALL, 0.05, a) * step(3.2, abs(lamp.y)));
  // Cars that stand with their noses to the edge, a column between every three of them, and the row across the lane
  float full = mix(0.28, 0.82, gate(uHour, 7.6, 17.4, 1.2));
  for (int i = 0; i < 3; i++) {
    float z = i == 0 ? 1.7 : i == 1 ? 5.9 : 12.6, tp = z / d.z;
    if (tp >= t) break;
    vec2 p = vec2(at + d.x * tp, gp.y + d.y * tp - low);
    float stall = floor(p.x / STALL), x = (p.x / STALL - stall - 0.5) * STALL;
    if (i == 1) {
      if (abs(p.x / (3.0 * STALL) - round(p.x / (3.0 * STALL))) * 3.0 * STALL > 0.26) continue;
      c = slab * 0.4;
    } else {
      vec3 h = hash32(vec2(stall * 1.7 + 40.0 * float(i), seed * 71.0 + low));
      float tall = h.y < 0.45 ? 1.45 : 1.8, belt = tall * 0.62, up = (p.y - belt) / (tall - belt);
      // The body with its shoulders, and the cabin that leans in towards the roof
      float side = up > 0.0 ? 0.80 - 0.17 * up - 0.12 * up * up * up * up : 0.91 - 0.10 * smoothstep(-0.25, 0.0, up);
      if (h.x > full || p.y > tall || p.y < 0.17 || abs(x) > side) continue;
      vec3 dye = h.z < 0.86 ? vec3(0.02 + 0.5 * step(0.3, h.z) * fract(h.z * 7.0) * fract(h.z * 7.0)) : h.z < 0.93 ? vec3(0.16, 0.025, 0.022) : vec3(0.035, 0.055, 0.11);
      if (up > 0.12 && up < 0.86 && abs(x) < side - 0.07) dye = vec3(0.02);
      else if (p.y < 0.42) dye = vec3(0.025);
      else if (abs(abs(x) - 0.72) < 0.13 && abs(up + 0.18) < 0.11) dye = h.y < 0.7 ? vec3(0.22, 0.01, 0.01) : vec3(0.5);
      day = dye * 0.6;
      c = dye * (i == 0 ? 0.05 + 0.45 * smoothstep(tall - 0.09, tall, p.y) : 0.7);
      q.z = z;
    }
    break;
  }
  float fine = 1.0 - smoothstep(0.12, 0.4, max(px.x, px.y));
  day = mix(vec3(0.1), day * exp(-0.3 * q.z), fine) * 0.6;
  return mix(vec3(0.15), c, fine) * (fract(seed * 7.3) < 0.75 ? blackbody(4300.0) : blackbody(2300.0));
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

  // A use raised by 16 names the room behind shop panes: one long room along the whole wall, a restaurant where the use is 2,
  // a hall with people standing about where it is 4, a lobby else. It has no goods in the window, and never stands empty.
  bool known = g.use > 15;
  if (known) g.use -= 16;
  // A shop is one room behind two or three panes, lit or dark as a whole, and what it is shows in its window: paper on the
  // glass where nobody rents it, a curtain in a bar, goods or dressed figures in a store. Offices and hotels have a lobby.
  float panesWide = g.size.x > 3.4 ? 2.0 : 3.0, unit = floor(cell.x / panesWide), front = fract(g.seed + unit * 0.377);
  float shown = hash32(vec2(front * 61.7, 3.0)).x;
  vec3 trade = hash32(vec2(unit * 7.7 + 3.0, g.seed * 173.0 + dot(floor(N.xz * 4.0), vec2(5.0, 11.0))));
  bool vacant = !known && shown < 0.14, lobby = known ? g.use != 2 : !vacant && trade.x > 0.45 && (g.use == 1 || (g.use > 3 && g.use != 9));
  if (known) { unit = 0.0; trade = vec3(0.2, 0.4 * fract(g.seed * 3.7), fract(g.seed * 7.3)); }
  trade.x = known && lobby ? (g.use == 4 ? 0.95 : 0.92) : lobby ? 0.9 : known ? trade.x : shown < 0.34 ? 0.41 * trade.x : shown < 0.72 ? 0.42 + 0.18 * trade.x : 0.60 + 0.15 * trade.x;
  vec4 goods = vec4(0.0);
  if (g.shop && panes != PANES_DOORS && !lobby && !known && gFoot < 1.3 && dist < 140.0) {
    goods = shopWindow(gp, g.hw, vt, front, cell.x, px);
    goods.a *= 1.0 - smoothstep(90.0, 140.0, dist);
    pane = mix(pane, goods.rgb, goods.a);
  }

  // Lamps inside.
  vec2 lit = occupancy(g.use, g.shop, g.shop ? vec2(unit, 5.0) : cell, g.seed, rnd);
  if (known) lit.x = saturate(lit.y * 1.3);
  bool office = g.cool > 0.5;
  vec3 tint = office ? mix(blackbody(3500.0), blackbody(4600.0), rnd.z) : mix(blackbody(2500.0), blackbody(3300.0), rnd.z);
  float full = g.level * uWindowLevel * grid;
  float level = lit.x * full * mix(0.35, 1.5, rnd.x * rnd.x);
  vec3 inside = tint * 0.55;
  if (g.deck) {
    float storey = max(g.size.y, 2.6);
    inside = parkingLevel(gp, (cell.x + 0.5) * g.size.x + gp.x, storey * 0.5 - g.lift - 0.35, -storey * 0.5 - g.lift, vt, g.seed, px, pane);
    level = full * mix(0.45, 1.0, uNight);
  } else if (g.shop && dist < 260.0) {
    // After closing time a single lamp is left on at the back.
    float low = gFoot < 3.4 ? -g.hw.y - max(gFoot, 0.0) : max(-g.size.y * 0.5, -g.hw.y - g.lift - 0.7) - g.lift, late = uHour < 12.0 ? uHour + 24.0 : uHour;
    float high = max(max(g.size.y * 0.5 - g.lift - 0.4, g.hw.y + 0.15), low + 3.1);
    float busy = vacant ? 0.0 : lit.x * (trade.x < 0.42 ? 0.12 + 0.6 * gate(late, 17.6, 25.0, 1.2) : trade.x > 0.93 ? 0.7 * grid * grid * gate(late, 9.5, 23.0, 1.0) : 0.5 * gate(late, 9.5, 20.0, 1.0));
    float left = known ? 500.0 : 0.0; // no side walls in a long room
    inside = shopInside(gp, left + (cell.x + 0.5 - unit * panesWide) * g.size.x + gp.x, known ? 1000.0 : panesWide * g.size.x, high, low, vt, trade, busy, px);
    inside = mix(inside, blackbody(3000.0) * goods.rgb * 1.3, goods.a);
    level = vacant ? full * 0.01 : full * mix(0.06, 0.65 + 0.6 * trade.z, lit.x);
  } else {
    if (dist < 420.0) inside = mix(room(gp, g.size, vt, rnd, tint, office), inside, smoothstep(250.0, 420.0, dist));
    inside = mix(inside, tint * vec3(0.62, 0.56, 0.46), blind * 0.8);
    inside = mix(inside, tint * goods.rgb * 2.4, goods.a);
  }
  // By day the lamps are hardly noticed, but the sky lights the front of every room a little.
  level += (1.0 - uNight) * (g.deck ? 0.0 : (g.shop ? 1.0 : 0.45) * (0.05 + 0.02 * luma(skyIrradiance(N)) * s.ao / max(uExposure, 1e-6)));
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
  if (!g.deck) gPane = g0;
  s.emissive += emit * g0;
  if (g.shop && panes == PANES_DOORS && jamb > 0.0) {
    // The way in lies between slanting show windows, lit from inside as well
    float post = stripe(abs(off.x) - g.hw.x, 0.06, a.x);
    s.albedo = mix(s.albedo, mix(vec3(0.02), g.frame, post), jamb);
    s.emissive += emit * jamb * 0.8 * (1.0 - post) * smoothstep(-g.hw.y + 0.35, -g.hw.y + 0.4, off.y);
  }
  return open;
}
float glaze(inout Surface s, Glazing g, vec2 cell, vec2 p, vec2 px, vec3 V, float right, float dist, float grid) {
  return glaze(s, g, PANES_SPACED, cell, p, px, V, right, dist, grid);
}
#endif
