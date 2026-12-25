// One material for everything modelled by hand. Material ids and switch programs match pipeline/mesh_format.py.
#include <mad_surface>
#ifdef GLAZED
#include <mad_facade>
uniform highp sampler2D tGlazing; // one row of six texels per pattern
#endif
#ifdef FADED
uniform float uFade; // 1 near, 0 where this detail ends
#endif
uniform float uLampOn;
uniform vec4 uShow; // current colour and level of the light programme this object follows
uniform vec4 uSeason; // x dormant grass
in vec3 vWorld;
in vec3 vNormal;
in vec3 vColor;
in vec2 vUv;
in float vHeight;
in vec2 vShine;
flat in ivec3 vKind;
flat in vec4 vInst;
flat in int vState;
out vec4 outColor;

float on(int program) {
  if (program == 0) return uLampOn * powerAt(vWorld.xz);
  if (program == 1) return 1.0;
  if (program == 2) return uWindowLevel * powerAt(vWorld.xz);
  if (program == 3) return powerAt(vWorld.xz); // its level is in uShow
  if (program == 9) return uLampOn * powerAt(vWorld.xz); // steel in the light of sodium lamps
  if (program == 10) return uLampOn * powerAt(vWorld.xz); // walls and ceilings in the light of warm lamps
  bool lamps = (vState & 1) != 0;
  if (program == 4) return lamps ? 1.0 : 0.0;
  if (program == 5) return (vState & 2) != 0 ? 1.0 : lamps ? 0.12 : 0.0;
  if (program == 6) return lamps ? 1.0 : 0.0;
  float blink = step(0.5, fract(uTime * 1.5 + vInst.a));
  if (program == 7) return (vState & 4) != 0 ? blink : 0.0;
  if (program == 8) return (vState & 8) != 0 ? blink : 0.0;
  return 1.0;
}

vec3 hsv(vec3 c) {
  vec3 p = abs(fract(c.xxx + vec3(1.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0);
  return c.z * mix(vec3(1.0), saturate(p - 1.0), c.y);
}

/** A folded leaf of a clipped shrub, one to a cell at any angle: its shade, the way it leans, how much of it is here. bare: share of empty cells. */
vec4 leafAt(vec2 q, float bare) {
  vec3 h = hash32(floor(q));
  vec2 d = fract(q) - 0.5 - 0.36 * (h.yz - 0.5);
  float c = cos(h.x * 6.2832), n = sin(h.x * 6.2832);
  d = vec2(c * d.x + n * d.y, c * d.y - n * d.x);
  vec2 e = abs(d) / (vec2(0.6, 0.33) * (0.84 + 0.32 * fract(h.x * 7.0)));
  float here = step(bare, fract(h.x * 13.0)) * (1.0 - smoothstep(0.75, 1.0, pow(e.x, 1.6) + pow(e.y, 1.3)));
  return vec4((0.72 + 0.6 * h.y) * (1.0 + 0.22 * clamp(60.0 * d.y, -1.0, 1.0)), h.yz - 0.5, here);
}

void main() {
#ifdef FADED
  if (uFade < 1.0 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= uFade) discard;
#endif
  vec3 w = vWorld;
  float dist = length(uCam - w);
  int mat = vKind.x;
  Surface s;
  s.albedo = srgbToLinear(vColor);
  s.normal = normalize(gl_FrontFacing ? vNormal : -vNormal);
  s.rough = 0.88; s.metal = 0.0; s.ao = 1.0; s.translucency = 0.0; s.height = vHeight; s.emissive = vec3(0.0);
  float near = 1.0 - smoothstep(30.0, 140.0, dist);
  float paint = 0.0; // white lines on a deck
  vec2 px = fwidth(vUv) + 1e-4;
  float grime = fbm(w.xz * 0.7 + w.y * 0.45);

  if (mat == 1) { s.rough = 0.42; s.albedo *= 1.0 - 0.18 * near * smoothstep(0.45, 0.8, grime); }
  else if (mat == 2) { s.metal = 1.0; s.rough = 0.34; }
  else if (mat == 3) { s.albedo = s.albedo * 0.08; s.rough = 0.05; }
  else if (mat == 5) { s.albedo = vInst.rgb; s.rough = 0.24; }
  else if (mat == 6) { s.rough = 0.95; }
  else if (mat == 7) {
    // Glazing with rooms behind it, about 2.4 m by 3 m each.
    vec2 cell = floor(vUv / vec2(2.4, 3.0));
    float r = hash12(cell + vInst.a * 77.0 + floor(vNormal.xz * 3.0));
    float lit = smoothstep(0.0, 0.05, 0.72 - r);
    s.emissive = mix(blackbody(2900.0), blackbody(4200.0), hash12(cell * 1.7)) * lit * uWindowLevel * mix(0.004, 0.022, uNight);
    s.albedo = vec3(0.012); s.rough = 0.05;
  }
  else if (mat == 8) {
    s.translucency = 0.35; s.rough = 1.0; s.albedo *= 0.75 + 0.5 * vnoise(w.xz * 3.0 + w.y * 2.0);
    if (min(vUv.x, vUv.y) > 1900.0) {
      // Clipped shrubs, marked by uv raised by 1950: three layers of leaves over the dark inside, gone before they flicker.
      vec2 q = (vUv - 1900.0) * 26.0;
      vec4 a = leafAt(mat2(0.8, -0.6, 0.6, 0.8) * q, 0.0), b = leafAt(q * 0.84 + 17.3, 0.08), c = leafAt(mat2(0.316, -1.085, 1.085, 0.316) * q + 41.7, 0.3);
      vec3 leaf = mix(mix(mix(vec3(0.37, 0.0, 0.0), a.xyz * vec3(0.82, 1.0, 1.0), a.w), b.xyz * vec3(1.13, 1.0, 1.0), b.w), c.xyz * vec3(1.46, 1.0, 1.0), c.w);
      float keep = saturate(1.4 - 36.0 * max(px.x, px.y)), even = 1.0 - 0.75 * smoothstep(0.9, 1.0, s.normal.y);
      s.albedo *= mix(1.0, leaf.x, keep);
      s.normal = normalize(s.normal + 1.1 * keep * leaf.yzz * vec3(1.0, 1.0, -1.0));
      s.rough = mix(1.0, 0.75, keep * c.w);
      // Twigs stand out in tufts as wide as a hand, which still show where single leaves are too small to see. Ground cover is even.
      q *= 0.36;
      float tuft = vnoise(q), wide = saturate(1.5 - 11.0 * max(px.x, px.y)) * even;
      s.albedo *= mix(1.0, 0.42 + 1.16 * tuft, wide);
      s.normal = normalize(s.normal + 1.5 * wide * vec3(tuft - vnoise(q + vec2(0.4, 0.0)), 0.6 * tuft - 0.3, tuft - vnoise(q + vec2(0.0, 0.4))));
    }
  }
  else if (mat == 9) {
    vec2 br = vUv / vec2(0.215, 0.075);
    br.x += 0.5 * mod(floor(br.y), 2.0);
    vec2 bf = fract(br);
    float aa = near * saturate(1.0 - max(px.x / 0.1, px.y / 0.035));
    s.albedo *= 1.0 + aa * (0.25 * (hash12(floor(br)) - 0.5) + 0.3 * max(smoothstep(0.94, 0.98, bf.x), smoothstep(0.86, 0.94, bf.y)));
    s.albedo *= 0.88 + 0.24 * fbm(vUv * 0.4);
  }
  else if (mat == 10 && vUv.y > 1024.0) {
    // Channelled stone, marked by uv.y raised by 1024: a deep level groove every 0.375, faint upright joints every 0.66. Exact
    // averages over the pixel, so that a rusticated ground floor keeps its bands far down the street without flicker.
    const vec2 size = vec2(0.66, 0.375), wide = vec2(0.012, 0.055);
    vec2 c = vec2(vUv.x, vUv.y - 1024.0) / size, foot = max(px / size, vec2(1e-3));
    float row = floor(c.y);
    c.x += 0.5 * mod(row, 2.0);
    vec2 e = c + 0.5 * foot, f = c - 0.5 * foot, k = floor(e + 0.5), l = floor(f + 0.5);
    vec2 cut = saturate((2.0 * wide * (k - l) + clamp(e - k, -wide, wide) - clamp(f - l, -wide, wide)) / foot);
    float keep = saturate(1.5 - 2.5 * max(foot.x, foot.y));
    s.albedo *= 1.0 + 0.14 * keep * (hash12(vec2(floor(c.x), row)) - 0.5);
    s.albedo *= (0.88 + 0.24 * fbm(vUv * vec2(0.5, 0.18) + 3.0)) * (1.0 - max(0.68 * cut.y, 0.4 * keep * cut.x));
  }
  else if (mat == 10 && vUv.x > 1024.0) {
    // Rock-faced ashlar, marked by uv.x raised by 1024: four courses of uneven height in every 0.9 m, stones of uneven length
    // with wandering joints, each broken to a tone and a tilt of its own. Fades to its mean before it could flicker.
    vec2 q = vec2(vUv.x - 1024.0, vUv.y);
    float foot = max(px.x, px.y), c = fract(q.y / 0.9);
    vec3 over = step(vec3(0.3, 0.5, 0.76), vec3(c));
    float id = 4.0 * floor(q.y / 0.9) + over.x + over.y + over.z, lo = dot(over, vec3(0.3, 0.2, 0.26)), hi = lo + 0.3 - dot(over, vec3(0.1, -0.06, 0.02));
    float run = mix(0.36, 0.74, hash11(id + 3.0)), x = q.x / run + 17.0 * hash11(id + 0.5), k = floor(x);
    float a = k + 0.5 * (hash12(vec2(k, id)) - 0.5), b = k + 1.0 + 0.5 * (hash12(vec2(k + 1.0, id)) - 0.5);
    if (x < a) { k -= 1.0; b = a; a = k + 0.5 * (hash12(vec2(k, id)) - 0.5); }
    else if (x > b) { k += 1.0; a = b; b = k + 1.0 + 0.5 * (hash12(vec2(k + 1.0, id)) - 0.5); }
    vec4 edge = vec4((x - a) * run, (b - x) * run, (c - lo) * 0.9, (hi - c) * 0.9);
    float gap = min(min(edge.x, edge.y), min(edge.z, edge.w)), keep = saturate(1.5 - 11.0 * foot), fine = saturate(1.5 - 40.0 * foot);
    float joint = saturate((0.007 + 0.5 * max(foot, 0.005) - gap) / max(foot, 0.005)) * min(1.0, 0.014 / foot);
    vec3 h = hash32(vec2(k, id));
    vec2 chip = vec2(vnoise(q * vec2(9.0, 14.0) + 31.0 * h.x), vnoise(q * vec2(13.0, 19.0) + 57.0 * h.y)) - 0.5;
    s.albedo *= 1.0 + keep * (0.24 * (h.x - 0.5) - 0.16 * step(0.94, h.y) + 0.22 * fine * chip.x);
    s.albedo *= mix(vec3(1.0), mix(vec3(0.97, 1.0, 1.05), vec3(1.03, 0.995, 0.94), h.z), keep);
    s.albedo *= (0.86 + 0.28 * fbm(w.xz * 0.35 + w.y * 0.3)) * (1.0 - 0.45 * keep * joint);
    vec3 T = normalize(vec3(s.normal.z, 0.0, -s.normal.x) + vec3(1e-5, 0.0, 0.0)), B = cross(s.normal, T);
    vec2 lift = smoothstep(vec2(0.06), vec2(0.0), edge.yw) - smoothstep(vec2(0.06), vec2(0.0), edge.xz);
    vec2 tilt = 0.3 * (h.yz - 0.5) + fine * (0.5 * lift + 0.9 * chip);
    s.normal = normalize(s.normal + keep * (T * tilt.x + B * tilt.y));
  }
  else if (mat == 10 || mat == 11) {
    vec2 j = vUv / (mat == 10 ? vec2(1.2, 0.6) : vec2(3.6, 2.4));
    if (mat == 10) j.x += 0.5 * mod(floor(j.y), 2.0);
    vec2 f = abs(fract(j) - 0.5);
    float line = max(smoothstep(0.485, 0.497, f.x), smoothstep(0.475, 0.495, f.y));
    s.albedo *= 1.0 - near * line * 0.35 * saturate(1.0 - max(px.x, px.y) * 12.0);
    s.albedo *= 0.86 + 0.28 * fbm(vUv * vec2(0.5, 0.18) + 3.0);
  }
  else if (mat == 12) { s.rough = 0.5; if (vUv.y > 1024.0) s.albedo *= vInst.rgb; s.albedo *= 1.0 - near * saturate(1.3 - px.x / 0.12) * 0.25 * smoothstep(0.5, 1.0, abs(fract(vUv.x / 0.28) - 0.5) * 2.0); }
  else if (mat == 13) {
    // Laced steel: zig-zag bars between two solid flanges.
    float t = abs(fract(vUv.x / 0.62 + vUv.y / 0.75) - 0.5), q = abs(fract(vUv.x / 0.62 - vUv.y / 0.75) - 0.5);
    float bars = min(t, q);
    float hole = smoothstep(0.10, 0.13, bars) * (1.0 - smoothstep(40.0, 120.0, dist));
    if (hole > 0.5) discard;
    s.rough = 0.6;
    s.albedo *= mix(0.72, 1.0, 1.0 - smoothstep(40.0, 120.0, dist));
  }
  else if (mat == 14 && vUv.x > 1900.0) {
    // Peeled logs: uv in metres, around and along. Streaks and dark drying checks follow the grain.
    vec2 q = vec2(vUv.x - 1900.0, vUv.y);
    float wide = vnoise(q * vec2(7.0, 0.45)), thin = 0.6 * vnoise(q * vec2(30.0, 1.1)) + 0.4 * vnoise(q * vec2(64.0, 3.0));
    float check = smoothstep(0.66, 0.8, vnoise(q * vec2(17.0, 0.5) + 3.0)) * smoothstep(0.3, 0.6, vnoise(q * vec2(44.0, 0.9) + 9.0));
    float keep = saturate(1.6 - 26.0 * px.x);
    s.albedo *= (1.0 + 0.5 * saturate(1.5 - 5.0 * px.x) * (wide - 0.5)) * mix(1.0, (0.7 + 0.6 * thin) * (1.0 - 0.6 * check), keep);
    s.rough = 0.75;
  }
  else if (mat == 14 && vUv.x > 1800.0) {
    // Log siding at the Pyramid's foot: courses a third of a metre tall with a pale joint between them, every log weathered
    // its own way. uv in metres; the joint is an exact average over the pixel, so that the lines fade without flicker.
    const float tall = 0.336, wide = 0.115;
    float row = vUv.y / tall, foot = max(px.y / tall, 1e-3), id = floor(row), keep = saturate(1.5 - 2.5 * foot);
    vec2 e = row + foot * vec2(0.5, -0.5), k = floor(e + 0.5), q = 2.0 * wide * k + clamp(e - k, -wide, wide);
    float joint = saturate((q.x - q.y) / foot), x = vUv.x / 4.6 + 0.37 * id;
    float tone = 0.5 + 0.55 * hash12(vec2(floor(x), id)) + 0.45 * vnoise(vec2(vUv.x * 0.8, vUv.y * 19.0));
    s.normal = normalize(s.normal + vec3(0.0, 1.3 * (row - id - 0.5) * keep * (1.0 - joint), 0.0));
    s.albedo = mix(s.albedo * mix(1.0, tone, keep), vec3(0.70, 0.60, 0.50), joint);
    s.rough = 0.85;
  }
  else if (mat == 14 && vUv.x > 1793.0) {
    // The paving of Mud Island: small bricks of many firings, wine red, mauve and blue grey, in running bond. It follows the
    // scene's axes, turned by twenty degrees, and fades to its mean before the bricks could flicker.
    vec2 q = mat2(0.9397, -0.3420, 0.3420, 0.9397) * w.xz / vec2(0.205, 0.103);
    float foot = max(max(fwidth(q.x), fwidth(q.y)), 1e-3), keep = saturate(1.6 - 1.3 * foot);
    q.x += 0.5 * mod(floor(q.y), 2.0);
    vec3 h = hash32(floor(q)), tint = h.x < 0.3 ? vec3(0.88, 1.0, 1.16) : mix(vec3(0.80, 0.70, 0.71), vec3(1.26, 1.14, 1.08), h.y);
    vec2 f = abs(fract(q) - 0.5);
    float joint = max(smoothstep(0.5 - 0.03 - 0.5 * foot, 0.5, f.x), smoothstep(0.5 - 0.05 - foot, 0.5, f.y));
    s.albedo *= mix(vec3(1.0), tint * (0.9 + 0.2 * h.z) * (1.0 - 0.45 * joint), keep) * (0.84 + 0.32 * fbm(w.xz * 0.32));
    s.rough = 0.85;
  }
  else if (mat == 14 && vUv.x > 1536.0) {
    // Painted parts of the Pyramid in the light of coloured lamps: uv carries the hue, green to blue, and how strong.
    float k = vUv.y / 1024.0;
    s.rough = 0.8;
    if (uLampOn > 0.0) s.emissive = mix(vec3(0.003, 1.0, 0.24), vec3(0.0, 0.14, 1.0), (vUv.x - 1537.0) / 255.0) * k * k * 0.016 * on(vKind.z);
  }
  else if (mat == 14 && vUv.y > 1792.0) {
    // Standing seam metal on the lodge: uv in metres, along the eave and down the slope. A rib every 0.444 m, measured in the
    // photograph; each flank and the shade beside it are exact averages over the pixel, so that the roof turns plain with distance.
    const vec3 at = vec3(-0.05, 0.05, 0.0), wide = vec3(0.05, 0.05, 0.17);
    float foot = max(px.x / 0.444, 1e-3);
    vec3 e = vUv.x / 0.444 - at + 0.5 * foot, f = e - foot, k = floor(e + 0.5), l = floor(f + 0.5);
    vec3 cover = saturate((2.0 * wide * (k - l) + clamp(e - k, -wide, wide) - clamp(f - l, -wide, wide)) / foot);
    vec3 T = normalize(vec3(s.normal.z, 0.0, -s.normal.x) + vec3(1e-5, 0.0, 0.0));
    s.normal = normalize(s.normal + T * 1.3 * (cover.y - cover.x));
    s.albedo *= (1.0 - 0.4 * max(cover.z - cover.x - cover.y, 0.0)) * (1.0 - 0.18 * near * smoothstep(0.45, 0.8, grime));
    s.rough = 0.42;
  }
  else if (mat == 14 && vUv.y > 1700.0) {
    // Ribbed brick of the art museum: long bricks eleven centimetres tall, each course standing out over a deep shadow line.
    // Courses follow the height, so that they meet at every corner; uv.x runs along the wall. Marked by uv.y 1750, bricks one
    // above the other, or 1770, laid in bond. Exact averages over the pixel, so that the lines fade without flicker.
    const float tall = 0.11, size = 0.61, slit = 0.13, gap = 0.009;
    float row = w.y / tall, foot = max(fwidth(row), 1e-3), id = floor(row), keep = saturate(1.5 - 2.2 * foot);
    vec2 e = row + foot * vec2(0.5, -0.5), k = floor(e + 0.5), q = 2.0 * slit * k + clamp(e - k, -slit, slit);
    float line = saturate((q.x - q.y) / foot), x = vUv.x / size + (vUv.y > 1760.0 ? hash11(id + 0.5) : 0.0), wide = max(px.x / size, 1e-3);
    e = x + wide * vec2(0.5, -0.5); k = floor(e + 0.5); q = 2.0 * gap * k + clamp(e - k, -gap, gap);
    float upright = saturate((q.x - q.y) / wide) * saturate(1.5 - 1.6 * foot);
    float tone = hash12(vec2(floor(x), id)) - 0.5, cloud = fbm(vec2(vUv.x * 0.16, w.y * 0.5));
    s.albedo *= (1.0 + 0.16 * tone * keep * saturate(1.5 - 2.0 * wide)) * (0.93 + 0.14 * cloud);
    s.albedo *= 1.0 - max(0.74 * line, 0.45 * upright);
    s.normal = normalize(s.normal + vec3(0.0, 0.5 * keep * (fract(row) - 0.5) * (1.0 - line), 0.0));
    s.rough = 0.85;
    mat = 9; // light that falls on it at night shows the courses
  }
  else if (mat == 14 && vUv.y > 1640.0) {
    // Smooth painted or anodised sheets with fine dark joints, one size in uv as for the cladding below: 1.25 wide, 2.6 tall.
    // From uv.x 512 on they are polished and take their light from the sky.
    vec2 size = vec2(1.25, 2.6), c = vec2(vUv.x, vUv.y - 1650.0) / size, foot = max(px / size, vec2(1e-3));
    const vec2 slit = vec2(0.008, 0.004);
    vec2 e = c + 0.5 * foot, f = c - 0.5 * foot, k = floor(e + 0.5), l = floor(f + 0.5);
    vec2 cut = saturate((2.0 * slit * (k - l) + clamp(e - k, -slit, slit) - clamp(f - l, -slit, slit)) / foot);
    float keep = saturate(1.5 - 2.5 * max(foot.x, foot.y));
    bool polished = vUv.x > 512.0;
    s.metal = polished ? 0.55 : 0.12; s.rough = polished ? 0.3 : 0.4;
    s.albedo *= (1.0 + 0.05 * keep * (hash12(floor(c)) - 0.5)) * (1.0 - 0.7 * max(cut.x, cut.y)) * (1.0 - 0.1 * near * smoothstep(0.4, 0.8, grime));
  }
  else if (mat == 14 && vUv.x > 512.0 && vUv.y > 1536.0) {
    // Upright cedar boards of the art museum: metres across the boards and along them, a new row of boards every twenty. Each
    // has a tone of its own; where several fall into one pixel, that of threes and nines remains, so that no wall is flat.
    float x = vUv.x / 0.14, foot = px.x / 0.14, row = floor(vUv.y / 20.0), keep = saturate(1.5 - 2.0 * foot);
    vec3 h = vec3(hash12(vec2(floor(x), row)), hash12(vec2(floor(x / 3.0) + 57.0, row)), hash12(vec2(floor(x / 9.0) + 91.0, row))) - 0.5;
    h *= vec3(0.36 * keep, 0.22 * saturate(1.5 - 0.7 * foot), 0.14 * saturate(1.5 - 0.23 * foot));
    float grain = vnoise(vec2(vUv.x * 46.0, vUv.y * 1.1)) + 0.5 * vnoise(vec2(vUv.x * 130.0, vUv.y * 2.7)) - 0.75;
    s.albedo *= (1.0 + h.x + h.y + h.z + 0.16 * keep * grain) * (1.0 - 0.45 * keep * smoothstep(0.455, 0.49, abs(fract(x) - 0.5)));
    s.albedo *= mix(vec3(1.0), vec3(0.94, 1.02, 1.12), clamp(4.0 * (h.x + h.y), -1.0, 1.0));
    s.rough = 0.72;
    mat = 16; // lamplight on it shows the boards
  }
  else if (mat == 14 && vUv.y > 1536.0) {
    // The Pyramid's glass tip: slim white uprights every 1.263 m, dark level bars every 1.95 m, and behind the clear panes a
    // hint of the steelwork. All lines are exact averages over the pixel: sunlit white swells to twice its width if it is
    // only smoothed. The ao channel carries the light inside, 1 is dark.
    vec2 size = vec2(1.263, 1.95), lay = vec2(vUv.x, vUv.y - 1600.0) / size, foot = max(px / size, vec2(1e-4));
    const float wide = 0.032, slim = 0.02;
    vec2 e = lay.x + foot.x * vec2(0.5, -0.5), k = floor(e + 0.5), q = 2.0 * wide * k + clamp(e - k, -wide, wide);
    float post = saturate((q.x - q.y) / foot.x);
    e = lay.y + foot.y * vec2(0.5, -0.5); k = floor(e + 0.5); q = 2.0 * slim * k + clamp(e - k, -slim, slim);
    float beam = saturate((q.x - q.y) / foot.y), near_ = saturate(1.5 - 3.0 * max(px.x, px.y));
    vec2 z = abs(fract(vec2(lay.x * 0.42 + lay.y * 0.5, lay.x * 0.42 - lay.y * 0.5)) - 0.5);
    float strut = near_ * smoothstep(0.455, 0.475, max(z.x, z.y)) * smoothstep(0.35, 0.7, vnoise(lay * 0.45 + 7.0));
    s.metal = 0.0;
    s.rough = mix(0.06, 0.5, post);
    s.albedo = mix(mix(s.albedo, vec3(0.055, 0.085, 0.10), max(0.75 * beam, 0.8 * strut)), vec3(0.62, 0.63, 0.63), post);
    s.emissive = vec3(0.86, 1.0, 0.92) * (1.0 - vShine.y) * 0.016 * (1.0 - post) * (1.0 - 0.7 * beam) * on(vKind.z);
    s.ao = 1.0 / max(vShine.y, 0.05);
  }
  else if (mat == 14) {
    // Polished steel sheets 1.6 wide and 3.3 tall in uv, each a hair out of true, hung in strips. The level joints are
    // raised battens: a half round lip that catches the sun along its whole length and reads as a thin dark line without it.
    // uv.y raised by 320 sheets: the piece behind a sign, whose ao channel says how close the light at its back is.
    if (px.y < 2e-4 && fwidth(w.y) > 0.03) discard; // a raised batten less than two pixels thick: the pattern below it is smoother
    bool behind = vUv.y > 1024.0;
    vec2 size = vec2(1.6, 3.3), lay = vec2(vUv.x, vUv.y - (behind ? 1056.0 : 0.0)), c = lay / size, foot = max(px / size, vec2(1e-4)), f = fract(c) - 0.5;
    float keep = saturate(1.6 - 2.4 * max(foot.x, foot.y));
    vec3 T = normalize(vec3(s.normal.z, 0.0, -s.normal.x) + vec3(1e-5, 0.0, 0.0)), B = cross(s.normal, T);
    float strip = floor(c.x / 4.0);
    vec2 lean = (vec2(hash12(vec2(strip, 3.0)), hash12(vec2(strip, 8.0))) - 0.5) * 0.012 * saturate(1.5 - foot.x * 0.6);
    vec2 bow = lean + (f * 0.018 + (vec2(hash12(floor(c)), hash12(floor(c) + 71.0)) - 0.5) * 0.012) * keep;
    vec3 flatN = s.normal;
    s.normal = normalize(s.normal + T * bow.x + B * bow.y);
    s.metal = 1.0;
    s.rough = mix(0.2, 0.12, keep);
    // Under a clear high sun the sheets show the deep blue overhead stronger than the sky model has it there. Seen at a
    // slant they mirror the low sky, whose polarised light steel swallows in part. Both ratios are those of a photograph of
    // February 2026 to a still of the same minute.
    float high = smoothstep(0.3, 0.85, reflect(normalize(w - uCam), flatN).y);
    s.albedo *= mix(vec3(1.0), mix(vec3(0.55, 0.85, 1.1), vec3(1.06, 1.33, 1.48), high), smoothstep(25.0, 70.0, uKeyColor.g * uCloudShadow));
    // How much of the pixel a batten covers: the exact average of a pulse, so that lines thin out without flicker.
    const float wide = 0.0095;
    vec2 e = c.y + foot.y * vec2(0.5, -0.5), k = floor(e + 0.5), q = 2.0 * wide * k + clamp(e - k, -wide, wide);
    float lip = saturate((q.x - q.y) / foot.y);
    // The upright joints are flat seams; caulk and dust make some of them show as fine pale lines.
    const float slit = 0.016;
    e = c.x + foot.x * vec2(0.5, -0.5); k = floor(e + 0.5); q = 2.0 * slit * k + clamp(e - k, -slit, slit);
    float seam = saturate((q.x - q.y) / foot.x) * smoothstep(0.3, 0.9, hash12(vec2(floor(c.x + 0.5), 17.0)));
    float sunny = saturate(dot(flatN, uKeyDir) * 4.0) * smoothstep(0.4, 4.0, uKeyColor.g * uCloudShadow);
    s.albedo *= 1.0 - 0.55 * lip * (1.0 - sunny);
    s.metal -= 0.5 * lip;
    if (sunny > 0.0 && lip > 0.0) {
      // The sun's image on a horizontal cylinder: a streak that peaks where the half vector is square to the batten.
      vec3 V = normalize(uCam - w), H = normalize(V + uKeyDir);
      float along = dot(H, T), a2 = 0.0036, spread = along * along + a2 * (1.0 - along * along);
      s.emissive += vec3(0.78, 0.77, 0.75) * uKeyColor * uCloudShadow * sunny * lip * 0.09 * a2 / (spread * sqrt(spread));
    }
    bool south = flatN.z > 0.6, faced = south || flatN.x < -0.6;
    float x = lay.x * 0.789375 - 80.0, z = (lay.y - 9.9) * 1.10606 + 14.14; // metres from the middle and up
    float dust = 0.0;
    if (faced && z > 11.0 && z < 75.5) {
      // Rain washes dust down from the decks. Where the runs lie on the south face, how wide and how strong they are was
      // measured in the photograph of February 2026; the west face is taken as its mirror image.
      const vec3 RUNS[10] = vec3[10](vec3(-22.3, 0.6, 0.06), vec3(-14.4, 1.3, 0.14), vec3(-10.9, 0.9, 0.2), vec3(-8.4, 1.0, 0.06), vec3(-6.1, 0.5, 0.12),
        vec3(-4.1, 0.6, 0.22), vec3(2.7, 1.3, 0.16), vec3(7.2, 1.1, 0.25), vec3(11.8, 0.9, 0.08), vec3(19.4, 0.8, 0.06));
      float a = south ? x : -x;
      for (int i = 0; i < 10; i++) { float d = (a - RUNS[i].x) / RUNS[i].y; dust += RUNS[i].z * max(1.0 - d * d, 0.0); }
      vec3 n = vec3(vnoise(vec2(a * 6.0 + 8.1, z * 0.06 + 3.0)), vnoise(vec2(a * 2.3 + 1.3, z * 0.03 + 0.5)), vnoise(vec2(a * 1.6 + 5.0, z * 0.5 + 1.8)));
      n = mix(vec3(0.5), n, saturate(1.6 - px.x * vec3(6.2, 2.4, 1.6)));
      dust *= (0.25 + 1.9 * smoothstep(0.25, 0.95, n.x)) * (0.55 + 0.9 * n.z);
      dust += 0.09 * smoothstep(0.72, 0.98, n.y) * smoothstep(0.3, 0.9, n.x) * (1.0 - smoothstep(20.0, 27.0, abs(a)));
      dust *= (0.65 + 0.35 * saturate((75.0 - z) / 50.0)) * (1.0 - smoothstep(74.6, 75.4, z));
    }
    dust = max(dust, 0.12 * seam);
    s.metal *= 1.0 - dust; s.rough = mix(s.rough, 0.6, dust);
    s.albedo = mix(s.albedo, vec3(0.57, 0.64, 0.69), dust);
    if (behind) s.ao = 1.0 / max(vShine.y, 0.05);
    if (uLampOn > 0.0) {
      // Lamps at the foot throw narrow coloured beams up the south and west faces; the oval and the decks light the sheets
      // behind and below them. Places, widths, strengths and fall-off are read from a photograph of August 2024 squared up
      // on the south face; 1 is what reads as a clear light at night. The west face is taken as its mirror image, and the
      // pace at which green and blue change places is a guess.
      const vec3 LAMPS[10] = vec3[10](vec3(-59.0, 15.9, 8.0), vec3(-45.0, 15.9, 1.6), vec3(-34.8, 12.0, 7.0), vec3(-23.6, 12.0, 8.0),
        vec3(-13.7, 12.0, 6.5), vec3(10.7, 12.0, 4.0), vec3(17.8, 12.0, 4.0), vec3(28.6, 12.0, 3.0), vec3(41.8, 12.0, 5.0), vec3(51.6, 15.5, 8.0));
      vec2 lit = vec2(0.0); // green, blue
      if (z > 11.0 && faced) {
        vec3 V = normalize(uCam - w);
        float slant = saturate(dot(V, flatN));
        x = south ? x : -x;
        float ridge = max(x + (98.236 - z) * 0.78119, 0.0), beam = 0.0;
        float blue = 1.0 - smoothstep(-0.25, 0.25, sin(x * 0.034 + uTime * 0.04));
        for (int i = 0; i < 10; i++) {
          float h = max(z - LAMPS[i].y, 0.0), d = (x - LAMPS[i].x) / (0.3 + 0.13 * h / (1.0 + 0.08 * h));
          beam += LAMPS[i].z * exp(-0.5 * d * d - 0.46 * h / (1.0 + 0.03 * h)) * smoothstep(0.0, 0.7, h);
        }
        // Brushed steel seen almost edge on throws the light of the whole row forward, up to the top.
        beam = beam * (1.0 + 2.7 * lip) + 0.9 * pow(max(1.0 - slant, 0.0), 12.0) * exp((14.0 - z) / 150.0);
        lit += beam * vec2(0.3 * (1.0 - blue), blue); // green looks as bright at a third of the power, and stays green
        lit += vec2(0.9, 0.3) * (0.06 * exp(-ridge / 3.0 + (24.0 - z) / 12.0) + 0.035 * exp(-ridge / 25.0));
        lit += vec2(0.3, 0.5) * exp(-16.0 * ridge * ridge) * smoothstep(18.0, 26.0, z);
        float deck = 0.13 * exp((min(z, 75.5) - 75.5) / 2.6) * (1.0 - smoothstep(6.0, 13.0, abs(x + 1.5)));
        lit += south ? vec2(deck, 0.0) : vec2(0.0, 3.0 * deck);
        if (south && z > 42.0 && z < 68.0) {
          // The rope of light at the back of the ring, mirrored in the steel and drawn out towards whoever looks.
          vec2 drawn = vec2(dot(V, T), dot(V, B)) / max(slant, 0.12), o = vec2(x - 0.28, z * 1.26896 - 69.99), r = vec2(15.8, 11.35);
          float weight = 0.13;
          for (int i = 0; i < 3; i++) {
            vec2 p = (o - drawn * (0.1 + 0.45 * float(i))) / r;
            float m = length(p), d = abs(m - 1.0) * m / max(length(p / r), 1e-3);
            lit.x += weight * exp(-max(d - 0.35, 0.0) / 0.6);
            weight *= 0.55;
          }
          if (behind) lit.x += 0.5 * (1.0 - vShine.y);
        }
      }
      vec3 glow = lit.x * vec3(0.003, 1.0, 0.2) + lit.y * vec3(0.0, 0.12, 1.0);
      s.emissive += (glow * (1.0 + 0.8 * lip) + lip * vec3(0.03, 0.05, 0.05)) * 0.0027 * on(vKind.z);
    }
  }
  else if (mat == 15) {
    // Satin metal or composite cladding in tall sheets of slightly different tone.
    vec2 size = vec2(1.25, 2.6), c = vUv / size, f = abs(fract(c) - 0.5);
    float keep = saturate(1.5 - 2.5 * max(px.x / size.x, px.y / size.y));
    s.metal = 0.35; s.rough = 0.42;
    s.albedo *= 1.0 + keep * (0.16 * (hash12(floor(c)) - 0.5) - 0.4 * max(smoothstep(0.485, 0.495, f.x), smoothstep(0.492, 0.498, f.y)));
  }
  else if (mat == 16) {
    // Boards along u, 14 cm wide.
    vec2 c = vec2(vUv.x / 2.6 + 0.37 * floor(vUv.y / 0.14), vUv.y / 0.14);
    float keep = saturate(1.5 - 3.0 * px.y / 0.14);
    s.rough = 0.78;
    s.albedo *= 1.0 + keep * (0.3 * (hash12(floor(c)) - 0.5) - 0.5 * smoothstep(0.44, 0.49, abs(fract(c.y) - 0.5)) + 0.16 * (fbm(vec2(vUv.x * 1.3, vUv.y * 22.0)) - 0.5));
  }
  else if (mat == 17) {
    // Shallow still water over a painted or stone floor.
    vec2 q = w.xz * 2.2;
    float t = uTime * 0.7;
    vec2 slope = vec2(vnoise(q + vec2(t, 0.0)) - vnoise(q + vec2(t + 0.35, 0.0)), vnoise(q.yx - vec2(0.0, t)) - vnoise(q.yx - vec2(0.35, t)));
    s.normal = normalize(vec3(slope.x * 0.10 * near, 1.0, slope.y * 0.10 * near));
    s.albedo *= 0.55; s.rough = 0.05;
  }
  else if (mat == 18) { s.albedo = vec3(0.015); s.rough = 0.35; }
  else if (mat == 19) {
    // Mown grass. Bermuda turns to straw after the first frost; the mower's stripes stay, they are in the vertex colours.
    s.albedo = mix(s.albedo, vec3(1.42, 1.12, 0.66) * mix(luma(s.albedo), 0.105, 0.5), uSeason.x * 0.82);
    s.albedo *= 1.0 + 0.24 * (fbm(w.xz * 0.13) - 0.5);
    // Close by: tufts, then blades that lie across each other with brown thatch between them. Counted from the corner of a
    // square of 64 m, because far from the middle of the map a float is too coarse for a blade.
    vec2 g = w.xz - 64.0 * floor(w.xz / 64.0);
    float foot = sqrt(length(dFdx(w.xz)) * length(dFdy(w.xz))) + 1e-4, h = 0.5 + 0.3 * near * (vnoise(g * 9.0) - 0.5);
    vec2 keep = saturate(1.5 - 2.0 * foot * vec2(34.0, 110.0));
    if (keep.x > 0.0) h += 0.42 * keep.x * (vnoise(g * 34.0 + 7.0) - 0.5);
    if (keep.y > 0.0) h += 0.85 * keep.y * (max(vnoise(vec2(dot(g, vec2(0.94, 0.34)) * 110.0, dot(g, vec2(-0.34, 0.94)) * 19.0)), vnoise(vec2(dot(g, vec2(-0.5, 0.87)) * 110.0, dot(g, vec2(0.87, 0.5)) * 19.0))) - 0.61);
    s.albedo *= max(0.5 + h, 0.2) * mix(vec3(1.14, 0.92, 0.70), vec3(1.0), saturate(2.0 * h));
    s.rough = 0.96;
  }
  // Letters with diodes behind a pale perforated face: grey by day, by night they shine in the vertex colour.
  else if (mat == 20) { s.albedo = vec3(0.52, 0.55, 0.53); s.rough = 0.5; }
  else if (mat == 22) s.rough = 0.4;
  else if (mat == 21) {
    // Deck of a car park with worn white lines: one every 2.6 of uv.x and one along uv.y = 5.2, where two rows meet head to
    // head. Exact averages over the pixel, so that the lines melt into the deck without flicker.
    const float wide = 0.06;
    float foot = max(px.x / 2.6, 1e-3);
    vec2 e = vUv.x / 2.6 + foot * vec2(0.5, -0.5), k = floor(e + 0.5), q = 2.0 * wide / 2.6 * k + clamp(e - k, -wide / 2.6, wide / 2.6);
    vec2 r = clamp(vUv.y - 5.2 + px.y * vec2(0.5, -0.5), -wide, wide);
    paint = saturate(max((q.x - q.y) / foot, (r.x - r.y) / px.y)) * (0.55 + 0.45 * smoothstep(0.25, 0.6, vnoise(w.xz * 2.3)));
    s.albedo *= 0.88 + 0.24 * fbm(w.xz * 0.3);
    s.albedo = mix(s.albedo, vec3(0.6), paint);
  }
  else s.albedo *= 1.0 - 0.16 * near * smoothstep(0.4, 0.8, grime);

  s.ao *= vShine.y;
#ifdef GLAZED
  if (vKind.y > 0) {
    int k = vKind.y - 1;
#define TEXEL(i) texelFetch(tGlazing, ivec2(i, k), 0)
    vec4 a = TEXEL(0), b = TEXEL(1), c = TEXEL(2), d = TEXEL(3), e = TEXEL(4), f = TEXEL(5);
    Glazing g;
    g.size = a.xy; g.hw = a.zw; g.lift = b.x; g.recess = b.y; g.mull = b.zw;
    g.frame = c.rgb; g.bar = c.a; g.glass = d.rgb; g.mirror = d.a;
    g.blinds = e.x; g.arch = e.y; g.level = e.z; g.cool = e.w;
    g.use = int(f.x + 0.5); g.shop = f.y > 0.5; g.deck = f.z > 0.5; g.seed = f.w;
    if (g.shop) g.level = min(g.level, 0.0095); // what the street camera can hold
    vec2 q = vUv / g.size;
    gFoot = vHeight - (fract(q.y) - 0.5) * g.size.y + g.lift - g.hw.y;
    glaze(s, g, floor(q), (fract(q) - 0.5) * g.size, px, normalize(w - uCam), 1.0, dist, (g.use == 6 ? 1.0 : powerAt(w.xz)) * (vKind.z == 3 ? uShow.a : 1.0)); // rooms of a building that dresses for the evening
  }
#endif

  if (uWet > 0.0 && s.normal.y > 0.3 && mat != 3 && mat != 7) { s.albedo *= mix(1.0, 0.65, uWet); s.rough = mix(s.rough, 0.15, uWet); }
  if (uSnow > 0.0) s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.4, 0.8, s.normal.y));

  if (vShine.x > 0.0) {
    float L = vShine.x;
    vec3 c = srgbToLinear(vColor);
    c /= max(luma(c), 0.02);
    if (vKind.z == 3) { c = uShow.rgb; L *= uShow.a; }
    if (vKind.z == 9) c *= vec3(1.95, 0.82, 0.12);
    if (vKind.z == 10) c *= vec3(1.30, 0.95, 0.60);
    // Light that falls on masonry or a lawn shows its grain; only what shines by itself is even.
    if ((mat >= 8 && mat <= 11) || mat == 16 || mat == 19) L *= clamp(luma(s.albedo) / max(luma(srgbToLinear(vColor)), 0.01), 0.3, 2.5);
    if (mat == 18) {
      // A video wall seen from the street: blocks of colour that cut every few seconds, on a grid of diodes.
      float cut = floor(uTime / 4.0), k = hash12(vec2(cut, floor(vWorld.x * 0.01)));
      vec2 q = vUv * 0.35;
      vec3 a = hsv(vec3(k, 0.75, 1.0)), b = hsv(vec3(fract(k + 0.38), 0.6, 0.9));
      float wipe = smoothstep(-0.2, 0.2, vnoise(q * 1.4 + cut * 3.1 + vec2(uTime * 0.25, 0.0)) - 0.5);
      c = mix(a, b, wipe) * (0.35 + 0.9 * vnoise(q * 3.0 - vec2(uTime * 0.5, cut)));
      vec2 dots = 1.0 - smoothstep(0.2, 0.5, abs(fract(vUv / 0.05) - 0.5));
      c *= mix(1.0, dots.x * dots.y * 2.2, saturate(1.0 - max(px.x, px.y) / 0.02));
    }
    if (mat == 18) L = 3.0 * (1.0 - exp(-L * uExposure / 3.0)) / uExposure; // a picture stays a picture by night
    if (mat == 20 || mat == 22) {
      // Lit letters, neon and coloured lanterns burn out at a fixed level of the picture and keep their hue, as the signs of
      // Beale Street do (neon.programs.glsl): a camera set for the street would make white shapes in a wide halo of them.
      // Where a stroke is thinner than a pixel it burns through, so that a sign still shines across the river.
      c *= L * uExposure;
      float m = max(c.r, max(c.g, c.b)) + 1e-6, pale = min(c.r, min(c.g, c.b)) / m;
      float cap = mix(1.2, 3.2, pale) * max(1.0, pow(max(L * 3.0, 0.0), 0.4)) * (1.0 + 3.0 * smoothstep(0.1, 1.5, max(px.x, px.y)));
      c *= cap * (1.0 - exp(-m / cap)) / m;
      c += 0.35 * (mat3(1.115, -0.371, -0.166, -1.027, 0.553, -0.255, -0.087, -0.182, 0.421) * c);
      L = 1.0 / uExposure;
    }
    s.emissive += c * L * (1.0 + 1.5 * paint) * on(vKind.z);
    if (mat == 4) s.albedo = srgbToLinear(vColor) * 0.6;
  }
  outColor = vec4(shadeSurface(s, w), 1.0);
}
