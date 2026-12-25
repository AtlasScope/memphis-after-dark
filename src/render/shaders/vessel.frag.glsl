#include <mad_surface>
uniform sampler2D tNames;          // lettering, coverage in R
uniform highp sampler2D tLamps;    // eight lamps for each side and stretch of a model
uniform float uLampOn;
in vec3 vWorld, vNormal;
in vec3 vModel, vModelN;
in vec2 vUv;
in vec2 vShine;
flat in vec3 vColor, vBoard, vLetter;
flat in ivec4 vKind;
flat in vec4 vLook;
flat in vec4 vLit;
out vec4 outColor;

const vec3 COOL = vec3(0.90, 1.0, 1.04), WARM = vec3(1.0, 0.70, 0.40), HALOGEN = vec3(1.0, 0.86, 0.66);
const float COLS = 2.0, ROWS = 48.0, CELL = 12.0; // the lettering atlas: columns, rows, width over height of one cell
#define RUST vec3(0.150, 0.052, 0.022)

/** Light of the fittings above this spot, klx. */
vec3 deckLamps(vec3 p, vec3 n) {
  int k = clamp(int((p.z / 160.0 + 0.5) * 16.0), 0, 15), side = p.x > 0.0 ? 1 : 0, row = int(vLit.y + 0.5) * 2 + side;
  vec3 e = vec3(0.0);
  for (int i = 0; i < 8; i++) {
    vec4 a = texelFetch(tLamps, ivec2((k * 8 + i) * 2, row), 0);
    if (a.w <= 0.0) break;
    vec3 d = a.xyz - p;
    float r2 = dot(d, d) + 0.05;
    if (r2 > 324.0) continue;
    vec4 b = texelFetch(tLamps, ivec2((k * 8 + i) * 2 + 1, row), 0);
    vec3 l = d / sqrt(r2);
    // Fittings under a deck throw their light down and out; floods point where they were aimed.
    float aim = dot(b.zw, b.zw) > 0.0 ? smoothstep(0.1, 0.8, dot(-l, normalize(vec3(b.z, -0.42, b.w)))) * 3.0 : smoothstep(-0.05, 0.45, l.y);
    float edge = 1.0 - r2 / 324.0;
    float got = a.w * 0.42 * aim * edge * edge * (max(dot(n, l), 0.0) / r2 + 0.035 / (r2 + 3.0));
    e += got * (b.x < 0.5 ? COOL : b.x < 1.5 ? WARM : HALOGEN);
  }
  return e;
}

/** World direction in which a uv coordinate grows. */
void frameOf(vec3 n, out vec3 tu, out vec3 tv) {
  vec3 px = dFdx(vWorld), py = dFdy(vWorld);
  vec2 ux = dFdx(vUv), uy = dFdy(vUv);
  vec3 a = cross(py, n), b = cross(n, px);
  tu = normalize(a * ux.x + b * uy.x + 1e-9);
  tv = normalize(a * ux.y + b * uy.y + 1e-9);
}

float letters(vec2 plate, float cap) {
  float cell = floor(vLook.y), wide = fract(vLook.y) * 64.0;
  if (cell < 0.0 || wide <= 0.0) return 0.0;
  float unit = cap / 0.70; // the capitals fill seven tenths of a cell
  float squeeze = min(1.0, plate.x * 0.94 / (wide * unit));
  vec2 q = (vUv - plate * 0.5) / (unit * vec2(squeeze, 1.0));
  if (abs(q.y) > 0.5 || abs(q.x) > CELL * 0.5) return 0.0;
  vec2 uv = (vec2(mod(cell, COLS), floor(cell / COLS)) + vec2(q.x / CELL + 0.5, 0.5 - q.y)) / vec2(COLS, ROWS);
  return textureGrad(tNames, uv, dFdx(vUv) * vec2(1.0, -1.0) / (unit * vec2(squeeze * CELL * COLS, ROWS)), dFdy(vUv) * vec2(1.0, -1.0) / (unit * vec2(squeeze * CELL * COLS, ROWS))).r;
}

void main() {
  if (vLook.w < 0.999 && hash12(gl_FragCoord.xy) >= vLook.w) discard;
  vec3 w = vWorld;
  int mat = vKind.x;
  float dist = distance(w, uCam), seed = vLook.x;
  vec2 px = fwidth(vUv);
  float grain = max(px.x, px.y);                  // metres per pixel on the surface
  float fine = saturate(1.4 - grain / 0.05), mid = saturate(1.4 - grain / 0.3);
  float up = w.y - vLook.z;                       // height above the water
  Surface s;
  s.albedo = srgbToLinear(vColor);
  s.normal = normalize(vNormal);
  s.rough = 0.5; s.metal = 0.0; s.emissive = vec3(0.0); s.ao = vShine.y; s.translucency = 0.0;
  s.height = 30.0; // open water: no street lamp stands beside it
  vec3 n0 = s.normal;
  vec3 tu = vec3(1.0, 0.0, 0.0), tv = vec3(0.0, 1.0, 0.0);
  if (fine + mid > 0.0) frameOf(n0, tu, tv);
  vec2 q = vUv + seed * 37.0;
  float wall = 1.0 - abs(n0.y);

  if ((vKind.y & 192) != 0 && (vKind.y & 15) != 0) {
    // A name or a number on its plate.
    vec2 plate = vec2(vBoard.r / 10.0, vBoard.b / 100.0);
    float ink = letters(plate, vBoard.g / 100.0);
    s.albedo = mix(s.albedo, srgbToLinear(vLetter), ink);
    s.rough = 0.45;
    if ((vKind.y & 128) != 0) s.albedo = mix(s.albedo, RUST, 0.35 * smoothstep(0.45, 0.75, fbm(q * 1.7)));
  } else if (mat == 1) {
    // Gloss paint: chalked in patches, streaked where water runs off.
    // Some boats have just been painted, others wait for it.
    float run = fbm(vec2(q.x * 5.0, q.y * 0.5)) * wall, chalk = fbm(q * 0.45), age = fract(seed * 17.3);
    s.rough = mix(0.32, 0.6, chalk);
    s.albedo *= 1.0 - (0.08 + 0.20 * age) * mid * smoothstep(0.42, 0.8, run) - (0.06 + 0.14 * age) * (chalk - 0.35);
    float bleed = smoothstep(0.74 - 0.12 * age, 0.86 - 0.08 * age, run) * smoothstep(0.42, 0.72, fbm(q * vec2(1.1, 0.8) + 9.0));
    s.albedo = mix(s.albedo, RUST * 1.2, 0.55 * mid * bleed);
  } else if (mat == 2 || mat == 39) {
    s.metal = 0.9; s.rough = 0.42; s.albedo = mix(s.albedo, RUST, 0.45 * smoothstep(0.4, 0.8, fbm(q * 3.0)));
  } else if (mat == 3) {
    // Glass: what is behind it stays dark by day, rooms show at night.
    s.rough = 0.06; s.albedo = vec3(0.012, 0.015, 0.017);
    gPane = 1.0;
    vec2 bow = vec2(vnoise(w.xy * 0.9 + w.z), vnoise(w.zy * 0.9 + w.x)) - 0.5;
    s.normal = normalize(s.normal + (tu * bow.x + tv * bow.y) * 0.02);
    if ((vKind.y & 32) != 0) {
      float room = hash12(vec2(float(vKind.w), seed * 61.0 + 3.0));
      float awake = smoothstep(0.0, 0.02, vLit.x * 0.52 - room);
      // Every third room has its blind down, some of them only halfway. By day it shows as a pale shape behind the glass.
      float asleep = hash12(vec2(float(vKind.w) * 1.7, seed * 11.0)), sill = max(asleep * 2.4 - 0.25, 0.0);
      float blind = step(asleep, 0.35) * smoothstep(sill - grain, sill + grain, vUv.y);
      s.albedo = mix(s.albedo, vec3(0.17, 0.16, 0.14), blind);
      vec3 lamp = blackbody(mix(2700.0, 4300.0, fract(room * 57.0)));
      s.emissive += lamp * vShine.x * awake * mix(1.0, 0.45, blind) * (0.75 + 0.5 * hash12(vec2(float(vKind.w), 7.0)));
    } else if (vKind.z == 8) {
      // The wheelhouse is kept dark; only screens and instruments shimmer.
      float glow = 0.5 + 0.5 * vnoise(vec2(w.x + w.z, uTime * 0.07) * 1.3);
      s.emissive += vec3(0.25, 0.62, 1.0) * vShine.x * vLit.x * glow;
    }
  } else if (mat == 4) {
    s.albedo *= 0.7; s.rough = 0.3;
    s.emissive += srgbToLinear(vColor) * vShine.x * vLit.x;
  } else if (mat == 6) { s.albedo *= 0.8 + 0.4 * fbm(q * 2.0); s.rough = 0.85; }
  else if (mat == 16) {
    // Planks along v.
    vec2 c = vec2(vUv.y / 2.8 + 0.37 * floor(vUv.x / 0.15), vUv.x / 0.15);
    s.rough = 0.8;
    s.albedo *= 1.0 + fine * (0.34 * (hash12(floor(c)) - 0.5) - 0.5 * smoothstep(0.43, 0.49, abs(fract(c.y) - 0.5))) + 0.2 * (fbm(vec2(vUv.x * 20.0, vUv.y * 1.2)) - 0.5);
  } else if (mat == 42) {
    // The flag: thin cloth with the light behind it.
    s.rough = 0.9; s.translucency = 0.8;
    s.albedo *= 0.94 + 0.12 * fine * vnoise(vUv * 160.0);
  } else if (mat == 41) {
    // Driftwood: bleached on top, dark as far as the water reaches, split along the grain.
    float fibre = mix(0.47, fbm(vec2(vUv.x * 24.0, vUv.y * 1.5)), mid);
    float dry = smoothstep(0.0, 0.17, up + (fbm(q * 1.3) - 0.5) * 0.2) * saturate(n0.y * 0.6 + 0.6);
    s.albedo *= mix(0.30, 1.0, dry) * (0.45 + 1.1 * fibre);
    s.rough = mix(0.25, 0.9, dry);
  } else if (mat == 32) {
    // Hull plates: seams, frames showing through, rust running down, bright scrapes where barges rub.
    float along = vUv.x, high = vUv.y;
    float seam = 1.0 - smoothstep(0.012, 0.03 + grain, abs(fract(along / 6.1 + seed) - 0.5) * 6.1);
    float frame = sin((along + seed * 5.0) * 10.3);          // frames every 0.61 m
    s.normal = normalize(s.normal + tu * cos((along + seed * 5.0) * 10.3) * 0.035 * mid + tv * (vnoise(q * vec2(0.5, 1.4)) - 0.5) * 0.10 * mid);
    float old = fbm(q * vec2(0.35, 0.6));
    float run = fbm(vec2(q.x * 4.0, q.y * 0.28)) * 0.62 + old * 0.5;
    // Barges rust as they please; towboats see a paint roller every season.
    bool barge = vLook.z - w.y + vModel.y > 0.3; // their hulls are measured from the keel
    float rust = smoothstep(0.50, 0.72, run) * (barge ? 0.72 : 0.20);
    s.albedo *= 0.86 + 0.34 * old + 0.03 * frame * mid;
    s.albedo = mix(s.albedo, RUST * (0.7 + 0.7 * fbm(q * 5.0)), rust);
    float scrape = smoothstep(0.62, 0.74, vnoise(vec2(q.x * 0.22, q.y * 7.0))) * smoothstep(0.42, 0.6, vnoise(q * vec2(0.4, 1.0)));
    s.albedo = mix(s.albedo, vec3(0.21, 0.15, 0.12), scrape * 0.4 * mid * wall);
    s.albedo *= 1.0 - 0.35 * seam * mid;
    s.rough = mix(0.5, 0.82, rust);
    // The film of silt an empty barge carries up from its loaded draft.
    s.albedo = mix(s.albedo, vec3(0.105, 0.078, 0.050) * (0.7 + 0.6 * old), 0.62 * wall * (1.0 - smoothstep(2.75, 3.05, vModel.y + 0.12 * old)) * float(barge));
  } else if (mat == 33) {
    // Ribbed covers and roofs: a rib every 0.9 m across the length.
    float c = fract(vUv.y / 0.9), keep = saturate(1.6 - grain / 0.22);
    float rise = smoothstep(0.30, 0.38, c) - smoothstep(0.62, 0.70, c);
    float slope = (smoothstep(0.28, 0.34, c) - smoothstep(0.34, 0.40, c)) - (smoothstep(0.60, 0.66, c) - smoothstep(0.66, 0.72, c));
    s.normal = normalize(s.normal - tv * slope * 0.75 * keep);
    float dirt = fbm(vec2(q.x * 0.6, q.y * 2.6)), patchy = fbm(q * 0.22);
    s.albedo *= 1.0 - keep * 0.10 * (1.0 - rise) - 0.42 * smoothstep(0.45, 0.85, dirt) - 0.18 * (patchy - 0.4);
    s.albedo = mix(s.albedo, RUST * 1.3, 0.55 * smoothstep(0.60, 0.74, fbm(vec2(q.x * 1.1, floor(q.y / 0.9) * 0.9 + q.y * 0.2))) * smoothstep(0.35, 0.6, patchy));
    s.rough = 0.62;
  } else if (mat == 34) {
    // Deck paint worn by boots, wires and rain.
    float worn = fbm(q * 0.55), spots = fbm(q * 2.4), stain = worn * 0.6 + spots * 0.45;
    s.albedo *= 0.82 + 0.4 * worn;
    // Rust bleeds into the paint around it before it breaks through.
    s.albedo *= mix(vec3(1.0), vec3(0.98, 0.78, 0.58), smoothstep(0.46, 0.62, stain));
    s.albedo = mix(s.albedo, RUST * (0.8 + 0.6 * spots), 0.62 * smoothstep(0.54, 0.76, stain));
    s.rough = mix(0.62, 0.34, smoothstep(0.5, 0.62, fbm(q * 0.3 + 4.0)));
    s.normal = normalize(s.normal + (tu * (vnoise(q * 9.0) - 0.5) + tv * (vnoise(q * 9.0 + 5.0) - 0.5)) * 0.10 * fine);
  } else if (mat >= 35 && mat <= 37) {
    // Coal, stone, sand: lumps from the size of a fist to a few metres.
    if (mat == 35 && s.albedo.g > 0.16) mat = s.albedo.r > s.albedo.b * 1.6 ? 37 : 36; // light paint makes the same heap stone or sand
    float size = mat == 36 ? 0.7 : mat == 35 ? 1.6 : 0.5;
    vec2 g = w.xz * size;
    vec2 rel = vec2(0.0);
    float a = 1.0, f = 1.0;
    for (int i = 0; i < 4; i++) {
      float keep = saturate(1.5 - grain * f * size * 2.0);
      rel += a * keep * (vec2(vnoise(g * f + 0.5), vnoise(g.yx * f + 31.0)) - 0.5);
      f *= 2.7; a *= 0.82;
    }
    s.normal = normalize(s.normal + vec3(rel.x, 0.0, rel.y) * (mat == 37 ? 0.35 : 1.15));
    s.albedo *= 0.62 + 0.75 * vnoise(g * 3.1) * vnoise(g * 1.3 + 7.0) * 1.8;
    s.rough = mat == 35 ? 0.42 : 0.9;
  } else if (mat == 12) {
    // Louvres of the engine room: blades ten centimetres apart with darkness between them, from afar the mean of both.
    float c = fract(vUv.y / 0.10), keep = saturate(1.6 - grain / 0.04), blade = smoothstep(0.02, 0.34, c);
    s.albedo *= mix(0.60, 0.16 + 0.66 * blade, keep) * (1.0 - 0.35 * smoothstep(0.42, 0.8, fbm(vec2(q.x * 4.0, q.y * 0.6))));
    s.normal = normalize(s.normal + tv * 0.4 * blade * keep);
    s.rough = 0.6;
  } else if (mat == 38) {
    s.albedo = mix(s.albedo, vec3(0.012), 0.9 * smoothstep(0.25, 0.8, fbm(vec2(q.x * 2.0, q.y * 0.8)) + 0.25)); s.rough = 0.9;
  } else {
    s.albedo *= 0.9 + 0.2 * fbm(q * 0.8);
  }

  // Wet just above the water, with a darker line where the river keeps it so.
  if (mat != 3 && mat != 4) {
    float lap = up - 0.10 * vnoise(vec2(dot(w.xz, tu.xz) * 1.1, uTime * 0.5)) - 0.05;
    float wet = (1.0 - smoothstep(0.02, 0.22, lap)) * wall;
    s.albedo *= mix(1.0, 0.42, wet);
    s.rough = mix(s.rough, 0.16, wet);
    s.ao *= mix(1.0, 0.75, (1.0 - smoothstep(0.0, 1.2, up)) * wall);
  }
  if (uWet > 0.0 && s.normal.y > 0.3 && mat != 3) { s.albedo *= mix(1.0, 0.65, uWet); s.rough = mix(s.rough, 0.15, uWet); }
  if (uSnow > 0.0) s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.4, 0.8, n0.y) * 0.9);

  // Ribs, rims and rails smaller than a pixel would glitter: what the normal does inside the pixel goes into the roughness.
  vec3 nx = dFdx(s.normal), ny = dFdy(s.normal);
  float gloss = s.rough * s.rough;
  s.rough = sqrt(sqrt(gloss * gloss + min(0.5 * (dot(nx, nx) + dot(ny, ny)), 0.22)));

  if (vLit.x > 0.0 && dist < 2500.0) s.emissive += s.albedo / PI * deckLamps(vModel, normalize(vModelN)) * vLit.x * (0.35 + 0.65 * s.ao);
  outColor = vec4(shadeSurface(s, w), 1.0);
}
