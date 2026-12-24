// Facades and roofs. Each building carries its own proportions, materials and habits; windows are
// computed here with real recesses, individual panes and rooms that light up on their own schedules.
#include <mad_surface>
#include <mad_ortho>
uniform highp sampler2D tBld;
uniform vec4 uSeason;
in vec3 vWorld;
flat in vec3 vNormal;
in vec2 vWall;
flat in ivec2 vIds;
out vec4 outColor;

#include <mad_facade>

const int HOUSE = 0, MASONRY = 1, FRAME = 2, CURTAIN = 3, RIBBON = 4, SHED = 5, GARAGE = 6, BLANK = 7, FLATS = 8;

vec4 bld(int k) { int i = vIds.x * 4 + k; return texelFetch(tBld, ivec2(i & 1023, i >> 10), 0) * 255.0; }
void main() {
  vec3 w = vWorld;
  vec3 N = vNormal;
  int kind = vIds.y;
  vec4 b0 = bld(0), b1 = bld(1), b2 = bld(2), b3 = bld(3);
  float base = (b0.x + b0.y * 256.0) * 0.02 - 40.0;
  float top = (b0.z + b0.w * 256.0) * 0.02 - 40.0;
  float dist = length(uCam - w);
  float seed = fract(float(vIds.x) * 0.61803 + base * 0.137);
  Surface s;
  s.metal = 0.0; s.emissive = vec3(0.0); s.translucency = 0.0; s.ao = 1.0;
  s.normal = N;
  s.height = w.y - base;

  if (kind == 1 || kind == 2) {
    vec4 o = orthoAt(vec2(w.x, -w.z));
    vec3 c = o.rgb;
    float close = 1.0 - smoothstep(40.0, 260.0, dist);
    if (kind == 2) {
      // Shingle courses.
      float course = fract(w.y * 5.5 + hash12(floor(w.xz * 2.0)) * 0.12);
      c *= 1.0 - close * (0.16 * smoothstep(0.75, 1.0, course) - 0.1 * (hash12(floor(vec2(w.y * 5.5, (w.x + w.z) * 3.0))) - 0.5));
      s.rough = 0.9;
    } else {
      c *= 1.0 + close * 0.18 * (vnoise(w.xz * 14.0) - 0.5);
      s.rough = 0.88;
    }
    float wet = uWet * step(0.35, fbm(w.xz * 0.12)) * (kind == 1 ? 1.0 : 0.4);
    s.albedo = mix(c, c * 0.6, uWet * 0.7);
    s.rough = mix(s.rough, 0.12, wet);
    s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.3, 0.7, N.y));
    outColor = vec4(shadeSurface(s, w), 1.0);
    return;
  }

  vec3 wall = srgbToLinear(b1.rgb / 255.0);
  int style = int(b1.w + 0.5);
  if (kind == 3) {
    s.albedo = wall * 0.85; s.rough = 0.9;
    outColor = vec4(shadeSurface(s, w), 1.0);
    return;
  }

  float floorH = b2.x * 0.1, bay = b2.y * 0.1, winW = b2.z / 255.0, winH = b2.w / 255.0;
  int use = int(b3.x + 0.5), ground = int(b3.y + 0.5), flags = int(b3.z + 0.5);
  float trimL = srgbToLinear(vec3(b3.w / 255.0)).r;
  float u = vWall.x, len = vWall.y, y = w.y - base;
  float H = max(top - base, 2.5);

  // Storeys: a taller ground floor for shops and lobbies, the rest shared evenly.
  float g = ground > 0 ? min(4.6, H * 0.8) : 0.0;
  float floors = max(1.0, floor((H - g) / floorH + 0.35));
  float fh = (H - g - 0.6) / floors;
  float fy = (y - g) / fh;
  float story = floor(fy);
  float cols = floor((len - 0.8) / bay + 0.3);
  float bayW = cols > 0.5 ? (len - 0.8) / cols : 1e3;
  float fx = (u - 0.4) / bayW;
  vec2 cell = vec2(floor(fx), story);
  vec2 p = vec2((fract(fx) - 0.5) * bayW, (fract(fy) - 0.5) * fh); // metres from the cell centre
  vec2 px = vec2(fwidth(u), fwidth(y)) + 1e-4;
  bool shop = ground > 0 && y < g;
  vec2 size = vec2(bayW, fh);
  vec2 hw = vec2(bayW * winW, fh * winH) * 0.5;
  float recess = style == CURTAIN ? 0.04 : style == RIBBON ? 0.1 : style == FRAME ? 0.55 : style == GARAGE ? 0.35 : 0.16;
  if (shop) {
    size = vec2(max(bayW, 3.0), g);
    float n = max(1.0, floor((len - 0.8) / max(bay * 1.5, 4.2)));
    float bw = (len - 0.8) / n;
    fx = (u - 0.4) / bw;
    cell = vec2(floor(fx), -1.0);
    p = vec2((fract(fx) - 0.5) * bw, y - g * 0.5);
    size = vec2(bw, g);
    hw = ground == 1 ? vec2(bw * 0.43, g * 0.33) : vec2(bw * 0.30, g * 0.28);
    recess = 0.35;
  }
  bool rows = shop || (y > g && y < H - 0.5 && story < floors);
  bool colsOk = shop ? len > 4.0 : cols > 0.5 && fx > 0.0 && fx < cols;
  bool windows = rows && colsOk && style != BLANK;
  float pick = hash12(cell * vec2(7.13, 3.71) + vec2(seed * 91.7, dot(floor(N.xz * 4.0), vec2(3.0, 7.0))));
  if (style == HOUSE && pick > 0.62) windows = false;
  if (style == SHED) windows = windows && shop && pick < 0.4;

  // Wall material.
  float near = 1.0 - smoothstep(25.0, 90.0, dist);
  float mid = 1.0 - smoothstep(150.0, 700.0, dist);
  vec3 c = wall;
  c *= 1.0 + 0.10 * mid * (fbm(vec2(u * 0.35 + seed * 50.0, y * 0.22)) - 0.5) * 2.0;
  float streak = fbm(vec2(u * 2.3 + seed * 20.0, y * 0.08));
  c *= 1.0 - 0.14 * mid * smoothstep(0.45, 0.8, streak) * smoothstep(0.0, H, y);
  if (near > 0.0) {
    if (style == HOUSE && trimL > 0.35) c *= 1.0 - near * 0.22 * smoothstep(0.82, 1.0, fract(y / 0.17));
    else if (style == MASONRY || style == HOUSE || style == FLATS) {
      vec2 br = vec2(u / 0.215, y / 0.075);
      br.x += 0.5 * mod(floor(br.y), 2.0);
      vec2 bf = fract(br);
      float aa = saturate(1.0 - max(px.x / 0.1, px.y / 0.035));
      float mortar = max(smoothstep(0.94, 0.98, bf.x), smoothstep(0.86, 0.94, bf.y));
      c *= 1.0 + near * aa * (0.22 * (hash12(floor(br)) - 0.5) + mortar * 0.35 * (trimL > 0.2 ? 1.0 : -0.4));
    } else if (style == SHED) {
      c *= 1.0 - near * 0.18 * smoothstep(0.6, 1.0, abs(fract(u / 0.3) - 0.5) * 2.0);
    } else {
      float jx = abs(fract(fx) - 0.5) * bayW, jy = abs(fract(fy) - 0.5) * fh;
      c *= 1.0 - near * 0.2 * max(1.0 - smoothstep(0.0, 0.02 + px.x, abs(jx - bayW * 0.5)), 1.0 - smoothstep(0.0, 0.02 + px.y, abs(jy - fh * 0.5)));
    }
  }
  // Trim: belt course above the shops, cornice at the top, coping.
  float belts = 0.0;
  if (ground > 0) belts = band(y, g - 0.05, g + 0.35, px.y);
  if ((flags & 1) != 0) belts = max(belts, band(y, H - 0.75, H + 0.5, px.y));
  c = mix(c, vec3(trimL) * vec3(1.02, 1.0, 0.95), belts * 0.85);
  s.albedo = c;
  s.rough = 0.86;
  s.ao = mix(0.72, 1.0, smoothstep(0.0, 3.5, y));

  if (windows) {
    bool office = use == 1 || use == 4 || use == 6 || use == 10 || shop;
    bool sheer = style == CURTAIN || style == RIBBON;
    Glazing g;
    g.size = size; g.hw = hw; g.recess = recess; g.seed = seed; g.use = use; g.shop = shop;
    g.lift = shop ? 0.0 : fh * 0.02;
    g.mull = vec2(sheer || shop ? 1.55 : hw.x > 0.75 ? hw.x : 0.0, shop ? hw.y * 1.45 : !sheer && hw.y > 0.5 ? hw.y : 0.0);
    g.bar = 0.035;
    g.frame = sheer ? vec3(0.10) : vec3(0.42, 0.41, 0.38);
    g.glass = vec3(0.012, 0.014, 0.016);
    g.mirror = style == CURTAIN ? 0.35 : 0.0;
    g.blinds = style == CURTAIN ? 0.2 : 0.45;
    g.arch = 0.0;
    g.deck = style == GARAGE;
    g.cool = office || g.deck ? 1.0 : 0.0;
    g.level = g.deck ? 0.013 : shop ? 0.030 : office ? 0.019 : 0.0095;
    if (style == MASONRY || style == HOUSE) {
      // Stone or painted sills catch the light under each window.
      vec2 off = p - vec2(0.0, g.lift);
      vec2 a = px * 0.6;
      float ledge = band(off.y, -hw.y - 0.14, -hw.y, a.y) * (1.0 - smoothstep(-a.x, a.x, abs(off.x) - hw.x - 0.08)) * (1.0 - smoothstep(0.3, 0.8, px.y / size.y * 2.0));
      s.albedo = mix(s.albedo, vec3(trimL), ledge * 0.8);
    }
    float grid = use == 6 ? 1.0 : powerAt(w.xz); // hospitals run on their own generators
    // vWall.x runs along the ring, which is to the viewer's right on an outer wall.
    float open = glaze(s, g, cell, p, px, normalize(w - uCam), 1.0, dist, grid);
    if (style == CURTAIN) {
      // Spandrel panels of curtain walls are glass too.
      s.albedo = mix(s.albedo, wall * 0.5, (1.0 - open) * 0.6);
      s.rough = mix(s.rough, 0.14, 1.0 - open);
    }
  }
  outColor = vec4(shadeSurface(s, w), 1.0);
}
