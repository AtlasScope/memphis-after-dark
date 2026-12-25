#include <mad_surface>
uniform highp sampler2D tMarks;    // where words, figures and paintings stand; see schemes.py and Stock.ts
uniform sampler2D tLetters;        // red: distance from the edge of a letter, green: how much of a point it covers
uniform sampler2D tGraffiti;       // sixteen paintings, two in a row
in vec3 vWorld, vNormal;
in vec3 vModel, vModelN;
in vec2 vUv;
in vec3 vShine;
flat in vec3 vColor, vLetter, vSecond, vThird;
flat in vec3 vEye;
flat in ivec4 vKind;
flat in vec4 vLook;
flat in vec4 vLit;
out vec4 outColor;

const int BODY = 1, ROOF = 2, FRAME = 3, NOSE = 6, DOOR = 7, STRIPE = 14;
const int SKIN = 16, INSIDE = 128;
const float STEEP = 0.62;
#define RUST vec3(0.150, 0.056, 0.026)
#define DUST vec3(0.165, 0.130, 0.095)

/** World direction in which a uv coordinate grows. */
void frameOf(vec3 n, out vec3 tu, out vec3 tv) {
  vec3 px = dFdx(vWorld), py = dFdy(vWorld);
  vec2 ux = dFdx(vUv), uy = dFdy(vUv);
  vec3 a = cross(py, n), b = cross(n, px);
  tu = normalize(a * ux.x + b * uy.x + 1e-9);
  tv = normalize(a * ux.y + b * uy.y + 1e-9);
}
/** 0 below a line, 1 above it, soft over one pixel. */
float past(float x, float at) { return saturate((x - at) / max(fwidth(x), 1e-4) + 0.5); }
float between(float x, float a, float b) { return past(x, a) * (1.0 - past(x, b)); }

/** Ink at a place of the lettering atlas. scale: the change of uv over one pixel. */
float inkAt(vec2 uv, vec2 dx, vec2 dy) {
  vec2 q = textureGrad(tLetters, uv, dx, dy).rg;
  vec2 size = vec2(textureSize(tLetters, 0));
  float texels = max(length(dx * size), length(dy * size)); // texels a pixel spans
  float sharp = saturate((q.r - 0.5) * 12.0 / max(texels, 0.02) + 0.5);
  return mix(sharp, q.g, smoothstep(0.7, 1.4, texels));
}

/** Words, numbers and paintings on the skin of the car. */
void painted(inout vec3 color, inout float gloss) {
  int face = abs(vModelN.x) > STEEP ? (vModelN.x > 0.0 ? 1 : 2) : abs(vModelN.z) > STEEP ? (vModelN.z < 0.0 ? 4 : 8) : 0;
  // Reading direction: towards the front on the right side, towards the rear on the left.
  float along = face < 3 ? vModel.z : vModel.x, sense = face == 1 || face == 4 ? -1.0 : 1.0;
  vec2 dx = vec2(dFdx(along), dFdx(vModel.y)), dy = vec2(dFdy(along), dFdy(vModel.y));
  if (face == 0) return;
  int row = int(vLook.y + 0.5) + 2;
  for (int i = 0; i < 10; i++) {
    vec4 a = texelFetch(tMarks, ivec2(i * 3, row), 0);
    if (a.w <= 0.0) break;
    vec2 d = vec2(along, vModel.y) - a.xy;
    if (abs(d.y) > a.w * 1.4 || abs(d.x) > a.z) continue;
    vec4 b = texelFetch(tMarks, ivec2(i * 3 + 1, row), 0);
    if ((int(b.y + 0.5) & face) == 0) continue;
    int kind = int(b.x + 0.5);
    if (kind == 3) {
      // Painted by night, in some yard: one car in so many carries one.
      float luck = fract(vLook.x * (17.3 + float(i) * 7.7) + float(face) * 0.37);
      if (luck > b.w || abs(d.y) > a.w) continue;
      float cell = floor(fract(vLook.x * 91.7 + float(i) * 0.31 + float(face) * 0.23) * 16.0);
      vec2 half2 = a.zw * mix(0.72, 1.0, fract(luck * 577.0));
      d.x -= (a.z - half2.x) * (fract(luck * 331.0) * 2.0 - 1.0);
      d.y += a.w - half2.y;
      vec2 uv = vec2(d.x * sense, -d.y) / half2 * 0.5 + 0.5;
      if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) continue;
      vec2 k = vec2(sense, -1.0) / half2 * 0.5 / vec2(2.0, 8.0);
      vec4 t = textureGrad(tGraffiti, (vec2(mod(cell, 2.0), floor(cell * 0.5)) + uv) / vec2(2.0, 8.0), dx * k, dy * k);
      color = mix(color, srgbToLinear(t.rgb) * 0.85, t.a);
      gloss = mix(gloss, 0.45, t.a);
      continue;
    }
    vec4 c;
    vec2 half2 = a.zw;
    float n = 1.0, digit = 0.0;
    if (kind == 2) {
      // The car's own words: which one is packed into the copy.
      int which = int(vLook.w + 0.5) >> (int(b.w + 0.5) * 5) & 31;
      c = texelFetch(tMarks, ivec2(which * 2, 0), 0);
      vec4 m = texelFetch(tMarks, ivec2(which * 2 + 1, 0), 0);
      half2 = m.xy * a.w * 0.5;
      half2 *= min(1.0, a.z / half2.x);
      d.y -= m.z * a.w;
    } else {
      c = texelFetch(tMarks, ivec2(i * 3 + 2, row), 0);
    }
    vec2 uv = vec2(d.x * sense, -d.y) / half2 * 0.5 + 0.5;
    if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) continue;
    vec2 k = vec2(sense, -1.0) / half2 * 0.5;
    if (kind == 1) {
      n = b.w;
      float place = floor(uv.x * n), number = floor(floor(vLook.z + 0.5) / pow(10.0, n - 1.0 - place) + 1e-4);
      if (number < 0.5) continue; // no zeros in front
      digit = mod(number, 10.0);
      uv.x = (digit + fract(uv.x * n)) / 10.0;
      k.x *= n / 10.0;
    }
    float ink = inkAt(c.xy + uv * c.zw, dx * k * c.zw, dy * k * c.zw);
    vec3 tone = b.z < 0.0 ? vLetter : vec3(floor(b.z / 65536.0), mod(floor(b.z / 256.0), 256.0), mod(b.z, 256.0)) / 255.0;
    // Old lettering flakes with the paint below it.
    ink *= 1.0 - 0.5 * smoothstep(0.55, 0.75, fbm(vec2(along, vModel.y) * 2.3 + vLook.x * 40.0)) * (vLit.w < 0.5 ? 1.0 : 0.0);
    color = mix(color, srgbToLinear(tone), ink);
  }
}

/** How the railroads put their colours on an engine: bands, slants and sweeps in the car's own axes. */
vec3 livery(int which, int slot, vec3 base) {
  vec3 p = vModel, second = srgbToLinear(vSecond), third = srgbToLinear(vThird), c = base;
  bool flank = slot == BODY || slot == ROOF || slot == DOOR;
  if (which == 1) {
    // Yellow, grey above, a red line between and another one along the sill.
    if (flank) {
      c = mix(c, third, past(p.y, 4.05));
      c = mix(c, second, between(p.y, 3.98, 4.06));
    }
    if (slot == NOSE) c = mix(c, third, past(p.y, 2.86) * step(p.z, -8.2));
    if (slot == STRIPE) c = mix(c, second, past(p.y, 1.66));
  } else if (which == 2) {
    // Orange over black, yellow lines at both borders.
    if (flank || slot == NOSE) {
      float low = slot == NOSE ? 2.12 : 2.26;
      c = mix(third, c, past(p.y, low));
      c = mix(c, second, between(p.y, low, low + 0.11));
      if (slot != NOSE) {
        c = mix(c, third, past(p.y, 4.02));
        c = mix(c, second, between(p.y, 3.92, 4.03));
      }
    }
    if (slot == STRIPE) c = mix(c, second, past(p.y, 1.68));
  } else if (which == 3) {
    // Black behind a red front that leans back; a white band where they meet.
    if (flank) {
      float edge = p.z + 6.15 - (p.y - 1.8) * 0.62;
      c = mix(second, mix(vec3(0.76), c, past(edge, 0.52)), past(edge, 0.0));
      if (slot == ROOF) c = base;
    }
    if (slot == STRIPE) c = mix(c, third, past(p.y, 1.70));
  } else if (which == 4) {
    if (slot == STRIPE) c = mix(c, second, past(p.y, 1.72));
  } else if (which == 5) {
    if (flank && slot != ROOF) {
      float edge = p.z + 5.3 - (p.y - 1.8) * 0.75;
      c = mix(c, second, between(edge, 0.0, 0.62));
    }
    if (slot == STRIPE) c = mix(c, second, past(p.y, 1.66));
  } else if (which == 6) {
    // An orange sweep climbs from the chin past the windshield to the roof, white along its lower edge; one thin white
    // line leans across the flank; white and orange run along the hem.
    float s = p.z + 10.6;
    float line = 1.30 + 3.25 * pow(saturate(s / 6.1), 1.25), wide = mix(1.25, 0.42, saturate(s / 5.2));
    float up = p.y - line;
    float sweep = past(up, 0.0) * (1.0 - past(up, wide)) * (1.0 - past(p.z, -4.35)) * step(0.45, abs(p.x));
    if (slot != ROOF || p.y < 4.36) {
      c = mix(c, second, sweep);
      c = mix(c, third, between(up, -0.10, 0.0) * (1.0 - past(p.z, -4.35)) * step(0.45, abs(p.x)));
    }
    float lean = p.z + 2.3 - 5.4 * pow(saturate((p.y - 1.05) / 3.35), 0.72);
    c = mix(c, third, between(lean, 0.0, 0.13) * step(1.2, abs(p.x)));
    c = mix(c, second, between(p.y, 1.10, 1.18) * step(-8.2, p.z));
    c = mix(c, third, between(p.y, 1.20, 1.235) * step(-8.2, p.z));
  } else if (which == 7 && slot == BODY && abs(vModelN.x) > STEEP) {
    // Superliners: one dark band under the upper windows between thin lines.
    c = mix(c, second, between(p.y, 2.86, 3.00));
    c = mix(c, third, between(p.y, 2.80, 2.83));
  }
  return c;
}

/** Somebody on a seat: head and shoulders, in two places out of five. at: metres from the middle of the seat, and above the floor. */
void sitting(inout vec3 paint, inout float light, vec2 at, float luck) {
  if (luck > 0.4) return;
  if (length((at - vec2(0.0, 1.17)) * vec2(1.15, 0.92)) < 0.115) paint = mix(vec3(0.045, 0.028, 0.020), vec3(0.30, 0.18, 0.13), step(at.y, 1.20 + 0.03 * sin(luck * 90.0)));
  else if (abs(at.x) < 0.23 - 0.10 * smoothstep(0.86, 1.03, at.y) && at.y < 1.03) paint = 0.03 + 0.20 * vec3(fract(luck * 37.0), fract(luck * 71.0), fract(luck * 113.0)) * fract(luck * 53.0);
  else return;
  light = 0.8;
}

/** A room behind a window, found by following the line of sight through the pane. All in the car's own axes. Returns kcd/m2. */
vec3 roomBehind(int kind, vec3 lamp, float level) {
  vec3 dir = normalize(vModel - vEye), at = vModel;
  float s = sign(at.x) == 0.0 ? 1.0 : sign(at.x);
  bool upper = at.y > 2.5;
  float low = kind == 6 || kind == 5 ? 0.86 : upper ? 2.55 : 0.55, high = kind == 6 || kind == 5 ? 3.1 : upper ? 4.70 : 2.42;
  float deep = kind == 1 ? 1.55 : 2.72; // a compartment ends at the corridor, a hall at the windows of the other side
  // Compartments have walls between them, halls only at their ends.
  float pitch = kind == 1 ? 1.16 : 1000.0, cell = floor(at.z / pitch);
  vec3 inv = 1.0 / (abs(dir) + 1e-4);
  float tx = deep * inv.x;
  float ty = (dir.y > 0.0 ? high - at.y : at.y - low) * inv.y;
  float tz = kind == 1 ? (dir.z > 0.0 ? (cell + 1.0) * pitch - at.z : at.z - cell * pitch) * inv.z : 1e3;
  float t = min(tx, min(ty, tz));
  vec3 q = at + dir * t;
  float luck = hash12(vec2(cell + (upper ? 0.0 : 31.0) + (s > 0.0 ? 7.0 : 0.0), vLook.x * 97.0));
  vec3 paint = vec3(0.52, 0.49, 0.43);
  float light = 0.55;
  if (t == ty) {
    if (dir.y > 0.0) {
      // Lamps in the ceiling: a strip along the hall, a square in each room.
      float off = kind == 1 ? length(vec2(abs(q.x) - 0.95, (fract(q.z / pitch) - 0.5) * pitch)) : abs(abs(q.x) - 0.62);
      light = 0.6 + 7.0 * (1.0 - smoothstep(0.10, 0.17, off));
      paint = vec3(0.62);
    } else { paint = vec3(0.10, 0.12, 0.17); light = 0.7; }
  } else if (t == tx && kind != 1) {
    // The windows of the far side, dark, between posts. Those of the lounge take almost the whole wall.
    float win = kind == 4 && upper ? step(abs(fract(q.z / 1.30) - 0.5), 0.455) * step(abs(q.y - 3.80), 0.76) : step(abs(fract(q.z / 1.92 + 0.5) - 0.5), 0.37) * step(abs(q.y - (upper ? 3.44 : 1.5)), 0.30);
    paint = mix(paint, vec3(0.02, 0.025, 0.03), win);
  }
  // Seats: their backs stand in the way of low lines of sight.
  if (kind == 2 || kind == 3) {
    float row = kind == 2 ? 1.27 : 1.92, zz = at.z + dir.z * inv.x * 0.45;
    vec3 b = at + dir * (0.45 * inv.x);
    float top = low + (kind == 2 ? 1.18 : 0.95), f = fract(b.z / row);
    if (0.45 * inv.x < t && b.y < top && f < (kind == 2 ? 0.30 : 0.55)) {
      paint = kind == 2 ? vec3(0.045, 0.075, 0.13) : mix(vec3(0.5), vec3(0.045, 0.070, 0.115), step(0.12, top - b.y));
      light = 0.8;
      q = b;
    } else if (0.45 * inv.x < t) sitting(paint, light, vec2((f - (kind == 2 ? 0.50 : 0.78)) * row, b.y - low), hash12(vec2(floor(b.z / row) + s * 40.0, vLook.x * 61.0)));
  } else if (kind == 1) {
    vec3 b = at + dir * (0.7 * inv.x);
    if (0.7 * inv.x < t && b.y < low + 1.02 && abs(fract(b.z / pitch) - 0.5) > 0.22) { paint = vec3(0.05, 0.08, 0.15); light = 0.9; }
  } else if (kind == 4 && upper && 0.7 * inv.x < t) {
    // The lounge: single chairs turned to the tall windows.
    vec3 b = at + dir * (0.7 * inv.x);
    float f = (fract(b.z / 0.92) - 0.5) * 0.92;
    if (abs(f) < 0.29 && b.y < low + 0.98) { paint = vec3(0.030, 0.052, 0.105); light = 0.8; }
    sitting(paint, light, vec2(f, b.y - low), hash12(vec2(floor(b.z / 0.92) + s * 40.0, vLook.x * 61.0)));
  }
  // Curtains: half of the sleepers have drawn them late in the evening, or put the lamp out.
  float drawn = 0.0, on = 1.0;
  if (kind == 1) {
    float late = max(smoothstep(20.5, 23.5, uHour), 1.0 - smoothstep(6.0, 8.0, uHour));
    on = step(late * 0.62, luck);
    float side = abs(fract(at.z / pitch) - 0.5) * 2.0;
    drawn = max(step(mix(0.80, 0.0, step(luck, 0.35 + 0.3 * late)), side), 0.0);
    if (drawn > 0.5) { paint = vec3(0.10, 0.16, 0.30) * (0.8 + 0.4 * sin(at.z * 60.0)); light = 0.5; }
    on = mix(0.05, 1.0, on);
  } else if (kind == 2) on = 0.55 + 0.45 * smoothstep(7.0, 9.0, uHour) * (1.0 - smoothstep(21.5, 23.0, uHour));
  else if (kind == 4) on = 0.6; // one wants to look out
  return paint * light * lamp * level * on * (kind >= 5 ? 0.30 : 0.20); // darker than the rooms of the city, so that one sees the seats
}

/** Light of the bulbs along the ceiling of a trolley, klx. high: metres above the rail. */
vec3 bulbs(vec3 p, vec3 n, float high) {
  vec2 d = vec2(-p.x, high - p.y);
  float r = max(length(d), 0.12);
  float line = max(dot(n.xy, d / r), 0.0) * 0.105 / r;                   // a row of lamps is a line of light
  return vec3(1.0, 0.70, 0.40) * (line + 0.022 + 0.018 * max(-n.y, 0.0)) * 0.6;
}

void main() {
  if (vLit.x < 0.999 && hash12(gl_FragCoord.xy) >= vLit.x) discard;
  vec3 w = vWorld, p = vModel;
  int mat = vKind.x, slot = vKind.y & 15, look = int(vLit.w + 0.5);
  bool skin = (vKind.y & SKIN) != 0, inside = (vKind.y & INSIDE) != 0, freight = look == 0;
  float seed = vLook.x;
  vec2 px = fwidth(vUv);
  float grain = max(px.x, px.y);                  // metres per pixel on the surface
  float fine = saturate(1.4 - grain / 0.04), mid = saturate(1.4 - grain / 0.25);
  Surface s;
  s.albedo = srgbToLinear(vColor);
  s.normal = dot(vNormal, vNormal) > 1e-8 ? normalize(vNormal) : vec3(0.0, 1.0, 0.0); // where two sides cancel out
  s.rough = 0.5; s.metal = 0.0; s.emissive = vec3(0.0); s.ao = vShine.y; s.translucency = 0.0;
  s.height = p.y;
  vec3 n0 = s.normal;
  vec3 tu = vec3(1.0, 0.0, 0.0), tv = vec3(0.0, 1.0, 0.0);
  if (mid > 0.0) frameOf(n0, tu, tv);
  vec2 q = vUv + seed * 37.0;
  float wall = 1.0 - abs(vModelN.y);
  float old = freight ? fract(seed * 7.13) : 0.25;   // how long since the car was painted
  // Dirt, rust and lettering lie on paint; the same for all painted surfaces.
  bool paint = mat == 1 || mat == 50 || mat == 51 || mat == 58 && slot > 0;

  if (skin && look > 0) s.albedo = livery(look, slot, s.albedo);
  if (paint) {
    if (freight && slot != FRAME) {
      // Sun bleaches: the colour goes towards a pale grey of the same lightness.
      vec3 pale = mix(vec3(luma(s.albedo)), vec3(0.42), 0.35);
      s.albedo = mix(s.albedo, pale, (0.10 + 0.34 * old) * (0.7 + 0.6 * fbm(q * 0.33)));
    }
    float gloss = freight ? mix(0.48, 0.66, old) : look == 8 ? 0.28 : 0.40;
    if (skin) painted(s.albedo, gloss);
    s.rough = gloss + 0.12 * fbm(q * 0.7);
    float rusty = freight ? old * old : look == 8 ? 0.0 : 0.06;
    float run = fbm(vec2(q.x * 5.0, q.y * 0.42)), blot = fbm(q * 0.62 + 11.0);
    // Streaks that rain draws downwards.
    s.albedo *= 1.0 - (look == 8 ? 0.05 : 0.22) * wall * smoothstep(0.40, 0.82, run) * (0.5 + 0.5 * mid);
    if (mat == 50) rusty *= 0.45; // boxes are younger than the cars that carry them
    s.albedo = mix(s.albedo, RUST * (0.7 + 0.9 * fbm(q * 6.0)), rusty * smoothstep(0.50, 0.70, blot * 0.62 + run * 0.42) * 0.72);
    // Road dust from below, soot on the roofs.
    float hem = 1.0 - smoothstep(0.55, 2.3 + 0.7 * blot, p.y);
    s.albedo = mix(s.albedo, DUST * (0.7 + 0.6 * blot), (look == 8 ? 0.10 : 0.42 + 0.2 * old) * hem * (0.6 + 0.6 * run));
    s.albedo = mix(s.albedo, vec3(0.05), (look == 8 ? 0.10 : 0.30) * saturate(vModelN.y) * smoothstep(0.3, 0.8, fbm(q * vec2(0.5, 0.9) + 3.0)));
    if (look > 0 && look < 6 && slot == ROOF) s.albedo = mix(s.albedo, vec3(0.03), 0.55 * (1.0 - smoothstep(1.0, 6.0, abs(p.z - 2.0))) * smoothstep(0.3, 0.7, fbm(q * 0.8)));
  }

  if (mat == 50) {
    // Corrugated steel of containers and roofs: folds every 28 cm, 36 mm deep.
    float c = fract(vUv.x / 0.278), keep = saturate(1.7 - grain / 0.075);
    float slope = smoothstep(0.02, 0.08, c) - smoothstep(0.20, 0.26, c) - smoothstep(0.52, 0.58, c) + smoothstep(0.70, 0.76, c);
    float deep = smoothstep(0.04, 0.24, c) - smoothstep(0.54, 0.74, c);
    s.normal = normalize(s.normal + tu * slope * 0.62 * keep);
    s.ao *= 1.0 - 0.20 * keep * (1.0 - deep);
    s.albedo *= 1.0 - 0.10 * keep * (1.0 - deep);
  } else if (mat == 51) {
    // Automobile racks: folded galvanised panels full of holes, the cars behind them only dark shapes.
    float fold = fract(vUv.y / 0.30), keep = saturate(1.6 - grain / 0.09);
    s.normal = normalize(s.normal + tv * (smoothstep(0.0, 0.1, fold) - smoothstep(0.4, 0.5, fold) - smoothstep(0.5, 0.6, fold) + smoothstep(0.9, 1.0, fold)) * 0.35 * keep);
    vec2 h = vUv / 0.045;
    h.x += 0.5 * mod(floor(h.y), 2.0);
    float hole = 1.0 - smoothstep(0.26, 0.34, length(fract(h) - 0.5)), near = saturate(1.6 - grain / 0.014);
    float decks = abs(fract((vUv.y - 1.0) / 1.47) - 0.5);
    float cars = smoothstep(0.36, 0.62, vnoise(vec2(vUv.x * 0.42 + seed * 90.0, floor((vUv.y - 1.0) / 1.47) * 5.0))) * (1.0 - smoothstep(0.30, 0.42, decks));
    s.albedo *= mix(1.0 - 0.24 * (0.6 + 0.6 * cars), mix(1.0, 0.10, hole), near);
    s.rough = 0.55; s.metal = 0.25 * (1.0 - old);
  } else if (mat == 52) {
    // Stainless steel, brushed along the car, with seams between the sheets and some soot from the road.
    float seam = 1.0 - smoothstep(0.004, 0.012 + grain, abs(fract(vUv.x / 2.96) - 0.5) * 2.96);
    float brush = vnoise(vec2(vUv.x * 1.5, vUv.y * 160.0)) - 0.5;
    s.normal = normalize(s.normal + tv * brush * 0.05 * fine + tu * (vnoise(q * vec2(0.8, 0.5)) - 0.5) * 0.020 + tv * (vnoise(q * vec2(0.6, 1.3) + 9.0) - 0.5) * 0.025);
    if (skin) { float g = 0.4; painted(s.albedo, g); }
    float soot = fbm(vec2(q.x * 3.0, q.y * 0.5));
    s.metal = 0.75; s.rough = 0.36 + 0.10 * soot;
    s.albedo *= (0.92 - 0.30 * smoothstep(0.45, 0.85, soot)) * (1.0 - 0.5 * seam * mid);
    s.albedo = mix(s.albedo, DUST, 0.35 * (1.0 - smoothstep(0.6, 1.7, p.y)));
  } else if (mat == 53) {
    // Cast iron under a coat of dust and oil.
    float spots = fbm(q * 4.0);
    s.albedo = mix(s.albedo * (0.6 + 0.6 * spots), look > 0 ? DUST * 0.50 : mix(RUST, DUST, 0.45) * 0.62, 0.45 + 0.25 * spots);
    s.rough = 0.88 - 0.25 * smoothstep(0.62, 0.8, fbm(q * 1.7 + 5.0));
  } else if (mat == 54) {
    // Wheels: a bright ring where they roll, brown elsewhere.
    float tread = step(0.5, abs(vModelN.y) + abs(vModelN.z)) ;
    s.albedo = mix(mix(RUST, DUST, look > 0 ? 0.75 : 0.45) * 0.45 + 0.012, vec3(0.46, 0.45, 0.43), tread);
    s.metal = tread * 0.9; s.rough = mix(0.85, 0.24, tread);
  } else if (mat == 55 || mat == 56) {
    // Loads: coal, scrap.
    float a = 1.0, f = mat == 55 ? 2.6 : 1.7;
    vec2 rel = vec2(0.0);
    for (int i = 0; i < 3; i++) {
      rel += a * saturate(1.5 - grain * f * 2.0) * (vec2(vnoise(q * f), vnoise(q.yx * f + 31.0)) - 0.5);
      f *= 2.7; a *= 0.85;
    }
    s.normal = normalize(s.normal + (tu * rel.x + tv * rel.y) * (mat == 55 ? 1.0 : 1.9));
    if (mat == 55) { s.albedo = vec3(0.020) * (0.6 + vnoise(q * 9.0)); s.rough = 0.5; }
    else { s.albedo = mix(RUST * 1.2, vec3(0.16, 0.15, 0.14), step(0.62, vnoise(q * 3.1))) * (0.35 + 1.1 * vnoise(q * 1.9)); s.metal = 0.35; s.rough = 0.6; }
  } else if (mat == 57) {
    // Packs of lumber under printed plastic; the ends of the boards show below.
    float pack = float(vKind.w), pick = hash11(pack + floor(seed * 50.0));
    vec3 wrap = pick < 0.5 ? vec3(0.70, 0.71, 0.70) : pick < 0.7 ? vec3(0.08, 0.20, 0.12) : pick < 0.86 ? vec3(0.10, 0.16, 0.34) : vec3(0.05);
    float print = step(0.5, fract(vUv.x / 1.3 + pack * 0.37)) * step(abs(fract(vUv.y / 0.55 + 0.2) - 0.5), 0.16) * step(0.35, vnoise(vec2(vUv.x * 9.0, floor(vUv.y / 0.55))));
    s.albedo = mix(wrap, pick < 0.5 ? vec3(0.06, 0.12, 0.28) : vec3(0.6), print * mid * 0.8);
    s.normal = normalize(s.normal + (tu * (vnoise(q * vec2(3.0, 1.0)) - 0.5) + tv * (vnoise(q * vec2(1.0, 5.0)) - 0.5)) * 0.22 * mid);
    s.rough = 0.33;
    float planks = step(fract(vUv.y / 0.04), 0.85);
    if (hash11(pack * 3.1) < 0.35) { s.albedo = vec3(0.42, 0.29, 0.16) * (0.75 + 0.4 * vnoise(vec2(q.x * 6.0, q.y * 26.0))) * mix(1.0, planks, fine); s.rough = 0.85; }
  } else if (mat == 58) {
    // Slots of radiators and air intakes.
    float c = fract(vUv.y / 0.085), keep = saturate(1.6 - grain / 0.03);
    s.albedo *= mix(0.62, 0.25 + 0.95 * smoothstep(0.25, 0.75, c), keep);
    s.normal = normalize(s.normal - tv * 0.5 * keep * (1.0 - c));
    s.rough = 0.7;
  } else if (mat == 59) {
    s.albedo *= mix(0.55, 0.35 + 0.65 * step(0.25, fract(vUv.x / 0.05)) * step(0.2, fract(vUv.y / 0.12)), fine); s.rough = 0.8;
    s.albedo = mix(s.albedo, RUST, 0.3 * smoothstep(0.4, 0.7, fbm(q * 2.0)));
  } else if (mat == 2) {
    s.metal = 0.85; s.rough = 0.38 + 0.2 * fbm(q * 3.0); s.albedo *= 0.75 + 0.3 * fbm(q * 2.0);
  } else if (mat == 3) {
    // Windshields: dark behind, dusty where the wipers do not reach.
    s.rough = 0.07; s.albedo = vec3(0.010, 0.012, 0.014);
    s.emissive += vec3(1.0, 0.72, 0.42) * vShine.x * 0.0008 * step(0.5, vLit.y); // the crew keeps the cab dark
  } else if (mat == 4) {
    int prog = vKind.z, state = int(abs(vLit.z) + 0.5);
    float on = 1.0;
    if (look > 0 && look < 7) {
      // Engines: bits for the front and rear headlight and ditch lights, and one that says which of the two front lamps burns.
      bool front = vModelN.z < 0.0, ditch = look == 6 ? p.y < 1.7 : p.y < 1.75;
      on = float((state >> (front ? 0 : 2) + (ditch ? 1 : 0)) & 1);
      if (front && !ditch && look != 6) on *= float((state >> 4 & 1) == (p.y > 3.4 ? 1 : 0));
      if (prog == 1) on = float(state >> 5 & 1);
    } else if (look == 8) {
      // Trolleys: white on the end that leads, red on the other. Which one leads is packed with the words.
      bool leads = (p.z < 0.0) != ((int(vLook.w + 0.5) & 32768) != 0);
      on = p.y > 2.3 ? 0.25 * step(0.05, vLit.y) : leads == (prog == 0) ? step(0.05, vLit.y) : 0.0; // the bulbs under the ceiling burn anyway
    } else if (prog == 1) on = step(1.5, vLit.y) * step(0.0, vModelN.z); // red at the very end of the train only
    else if (prog >= 11) on = step(0.5, fract(uTime / 1.25 + float(prog - 11) * 0.5)) * step(0.5, vLit.y);
    else if (prog == 10) on = step(0.5, vLit.y);
    s.albedo *= 0.45; s.rough = 0.25;
    s.emissive += srgbToLinear(vColor) * max(vShine.x, 0.9) * 12.0 * on;
  } else if (mat == 6) { s.albedo *= 0.8 + 0.4 * fbm(q * 2.0); s.rough = 0.8; }
  else if (mat == 16 || mat == 62) {
    float across = mat == 62 ? fract(vUv.x / 0.055) : fract(vUv.y / 0.12);
    s.albedo *= (0.75 + 0.5 * fbm(vec2(vUv.y, vUv.x) * vec2(1.4, 22.0))) * mix(1.0, 0.45 + 0.55 * smoothstep(0.10, 0.22, across), fine);
    s.rough = 0.75;
  } else if (mat == 61) {
    // Leather and slats, worn bright on the edges.
    s.rough = 0.42; s.albedo *= 0.75 + 0.5 * fbm((p.xy + p.z) * 5.0 + seed * 9.0);
  } else if (mat == 63) {
    // Varnished wood: grain upright, tongue and groove.
    vec2 g = wall > 0.5 ? vec2(vUv.x, vUv.y) : vUv.yx;
    float ring = fbm(vec2(g.x * 34.0 + 3.0 * vnoise(g * vec2(3.0, 0.8)), g.y * 1.3)), board = fract(g.x / 0.095);
    s.albedo *= (0.55 + 0.9 * ring) * (0.86 + 0.28 * hash11(floor(g.x / 0.095))) * mix(1.0, 0.4 + 0.6 * smoothstep(0.0, 0.10, min(board, 1.0 - board)), fine);
    s.rough = 0.30;
  } else if (mat == 64) {
    // Advertising cards: plain originals, a ground, a frame, a few words.
    vec2 c = vUv - 1.0;
    float card = floor(c.x), broad = float(vKind.w) / 10.0, luck = hash12(vec2(card, floor(seed * 40.0) + step(0.0, p.x) * 9.0));
    int word = inside ? int(luck * 8.0) : 1 + int(luck * 6.0); // the first and the last speak to passengers
    vec2 u = vec2(fract(c.x) * broad, c.y);
    vec4 cell = texelFetch(tMarks, ivec2(word * 2, 1), 0);
    float wide = texelFetch(tMarks, ivec2(word * 2 + 1, 1), 0).x;
    vec3 ground = luck < 0.2 ? vec3(0.62, 0.52, 0.34) : luck < 0.4 ? vec3(0.30, 0.05, 0.04) : luck < 0.6 ? vec3(0.05, 0.12, 0.20) : luck < 0.8 ? vec3(0.60, 0.58, 0.50) : vec3(0.07, 0.17, 0.12);
    vec3 pen = luma(ground) > 0.3 ? vec3(0.07, 0.03, 0.03) : vec3(0.75, 0.66, 0.44);
    float high = min(0.62, (broad - 0.3) / wide);
    vec2 t = (u - vec2(broad, 1.0) * 0.5) / vec2(high * wide, high) + 0.5;
    vec2 gx = dFdx(vUv) * vec2(broad, 1.0), gy = dFdy(vUv) * vec2(broad, 1.0);
    vec2 k = vec2(1.0, -1.0) / vec2(high * wide, high) * cell.zw;
    float ink = all(greaterThan(t, vec2(0.0))) && all(lessThan(t, vec2(1.0))) ? inkAt(cell.xy + vec2(t.x, 1.0 - t.y) * cell.zw, gx * k, gy * k) : 0.0;
    vec2 rim = min(u, vec2(broad, 1.0) - u);
    float line = between(min(rim.x, rim.y), 0.055, 0.085);
    float gap = 1.0 - past(rim.x, 0.02);
    s.albedo = mix(ground * (0.85 + 0.3 * fbm(q * 3.0)), pen, max(ink, line * 0.8));
    s.albedo = mix(s.albedo, vec3(0.04, 0.02, 0.012), gap);
    s.rough = 0.5;
  } else if (mat == 65) {
    // Destination. Until 2014 white words on black linen lit from behind, and a painted board on the edge of a W2's roof
    // (program 1). Since 2018 rows of amber diodes, on a W2 also in the pane beside its middle door (program 2).
    int words = int(vLook.w + 0.5), which = words & 31;
    bool old = (words & 16384) != 0;
    if (vKind.z == 1 && !old || vKind.z == 2 && old) discard;
    vec4 cell = texelFetch(tMarks, ivec2(which * 2, 0), 0), m = texelFetch(tMarks, ivec2(which * 2 + 1, 0), 0);
    vec2 d = vUv - 8.0, half2 = m.xy * 0.13 * 0.5;
    float dots = 1.0;
    if (!old) {
      float near = saturate(1.5 - grain / 0.004);
      dots = mix(1.0, 2.0 * (1.0 - smoothstep(0.26, 0.46, length(fract(d / 0.0115) - 0.5))), near);
      if (near > 0.0) d = (floor(d / 0.0115) + 0.5) * 0.0115;
    }
    d.y -= m.z * 0.13;
    half2 *= min(1.0, (float(vKind.w) / 40.0 - 0.03) / half2.x);
    vec2 t = vec2(d.x, -d.y) / half2 * 0.5 + 0.5, k = vec2(1.0, -1.0) / half2 * 0.5 * cell.zw;
    vec2 gx = dFdx(vUv), gy = dFdy(vUv);
    float ink = all(greaterThan(t, vec2(0.0))) && all(lessThan(t, vec2(1.0))) ? inkAt(cell.xy + t * cell.zw, gx * k, gy * k) : 0.0;
    s.albedo = mix(vec3(0.015), vec3(0.6), old ? ink : ink * 0.1);
    // Diodes are turned down at night; a car that carries nobody shows nothing.
    if (!old) s.emissive += ink * dots * vec3(1.0, 0.34, 0.03) * mix(1.6, 0.13, smoothstep(0.15, 0.8, vLit.y)) * step(0.01, vLit.y);
    else if (vKind.z == 0) s.emissive += ink * vec3(1.0, 0.80, 0.52) * 0.015 * step(0.5, vLit.y);
    s.rough = 0.2;
  } else if (mat == 66) {
    // Windows with a room behind them.
    int kind = vKind.w;
    float level = vShine.x * vLit.y;
    if (vLit.y > 1.5) level *= 0.5; // the last car carries its tail lamps in the same number
    vec3 lamp = kind == 1 || kind == 3 ? vec3(1.0, 0.76, 0.50) : kind == 5 || kind == 6 || kind == 7 ? vec3(1.0, 0.62, 0.32) : vec3(1.0, 0.90, 0.76);
    s.rough = 0.06; s.albedo = vec3(0.012, 0.014, 0.015);
    vec2 bow = vec2(vnoise(p.zy * 1.3 + seed * 9.0), vnoise(p.yz * 1.1 + 4.0)) - 0.5;
    s.normal = normalize(s.normal + (tu * bow.x + tv * bow.y) * 0.014);
    if (look == 6) {
      // The engine room of the passenger locomotive shines blue-white through its two tall windows.
      float pipes = step(0.86, vnoise(vec2(p.z * 5.0, 3.0))) + between(abs(fract(p.y * 0.9) - 0.5), 0.0, 0.05) * 0.6;
      s.emissive += vec3(0.42, 0.66, 1.0) * vShine.x * step(0.5, vLit.y) * (0.75 + 0.5 * vnoise(p.zy * 1.6)) * (1.0 - 0.7 * saturate(pipes)) * 0.22;
    } else if (kind == 9) {
      // Behind the door: the vestibule, seen when its leaves are folded.
      s.albedo = vec3(0.05);
      s.emissive += vec3(1.0, 0.86, 0.66) * vShine.x * min(vLit.y, 1.0) * (0.022 + 0.035 * smoothstep(0.4, 2.2, p.y)) * mix(1.0, 0.35, step(0.3, abs(p.z)));
    } else if (level > 0.0) s.emissive += grain > 0.35 ? lamp * level * (kind >= 5 ? 0.09 : 0.075) : roomBehind(kind, lamp, level);
  } else if (mat == 68) {
    if (vKind.w > 0) {
      // Boards of a level crossing.
      vec4 cell = texelFetch(tMarks, ivec2(31 + vKind.w, 1), 0);
      vec2 size = cell.zw * vec2(textureSize(tLetters, 0));
      float cap = 0.135 * 1.72, wide = cap * size.x / size.y;
      vec2 t = vec2(vUv.x - 8.0, 8.0 - vUv.y) / vec2(min(wide, 1.14), cap) + 0.5, k = vec2(1.0, -1.0) / vec2(min(wide, 1.14), cap) * cell.zw;
      vec2 gx = dFdx(vUv), gy = dFdy(vUv);
      float ink = all(greaterThan(t, vec2(0.0))) && all(lessThan(t, vec2(1.0))) ? inkAt(cell.xy + t * cell.zw, gx * k, gy * k) : 0.0;
      s.albedo = mix(vec3(0.72), vec3(0.02), ink); s.rough = 0.5;
    } else {
      // Number board: dark figures on a lit pane.
      vec4 cell = texelFetch(tMarks, ivec2(34, 1), 0);
      vec2 d = vUv - 8.0;
      float n = look == 6 ? 3.0 : 4.0, high = 0.235, wide = n * 0.085;
      vec2 t = vec2(d.x, -d.y) / vec2(wide, high) + 0.5;
      float ink = 0.0;
      vec2 gx = dFdx(vUv), gy = dFdy(vUv);
      if (all(greaterThan(t, vec2(0.0))) && all(lessThan(t, vec2(1.0)))) {
        float digit = mod(floor(floor(vLook.z + 0.5) / pow(10.0, n - 1.0 - floor(t.x * n)) + 1e-4), 10.0);
        vec2 k = vec2(n / 10.0, -1.0) / vec2(wide, high) * cell.zw;
        ink = inkAt(cell.xy + vec2((digit + fract(t.x * n)) / 10.0, t.y) * cell.zw, gx * k, gy * k);
      }
      s.albedo = mix(vec3(0.62), vec3(0.02), ink);
      s.emissive += vec3(1.0, 0.90, 0.70) * vShine.x * 0.022 * (1.0 - ink * 0.97) * step(0.5, vLit.y);
      s.rough = 0.3;
    }
  } else if (!paint) {
    s.albedo *= 0.85 + 0.3 * fbm(q * 1.2);
    s.rough = 0.7;
  }

  if (uWet > 0.0 && mat != 3 && mat != 66 && !inside) {
    float open = saturate(vModelN.y * 1.5 + 0.35);
    s.albedo *= mix(1.0, 0.70, uWet * open); s.rough = mix(s.rough, 0.14, uWet * open * 0.8);
  }
  if (uSnow > 0.0 && !inside) s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.5, 0.9, vModelN.y) * 0.8);

  // Ribs and rails smaller than a pixel would glitter: what the normal does inside the pixel goes into the roughness.
  vec3 nx = dFdx(s.normal), ny = dFdy(s.normal);
  float g2 = s.rough * s.rough;
  s.rough = sqrt(sqrt(g2 * g2 + min(0.5 * (dot(nx, nx) + dot(ny, ny)), 0.22)));
  // The ground and the train itself shade what hangs below the floor.
  s.ao *= mix(0.45, 1.0, smoothstep(0.1, 1.5, p.y));
  if (inside && vLit.y > 0.0) s.emissive += s.albedo / PI * bulbs(p, normalize(vModelN), vKind.w == 1 ? 3.36 : 3.05) * vLit.y;
  outColor = vec4(shadeSurface(s, w), vShine.z);
}
