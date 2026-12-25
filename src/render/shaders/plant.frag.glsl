// Everything built for the Colossus sites: halls of sheet metal and painted concrete, machines, yards. Ids 0 to 16 mean what
// they mean in solid.frag.glsl, those from 32 on are named in pipeline/models/colossus/kit.py. Patterns are drawn in metres
// and shrink into their exact average, so that ribs and slats neither flicker nor vanish with a jump.
#include <mad_surface>
#ifdef FADED
uniform float uFade; // 1 near, 0 where this detail ends
#endif
uniform float uLampOn;
in vec3 vWorld;
in vec3 vNormal;
in vec3 vColor;
in vec2 vUv;
in float vHeight;
in vec2 vShine;
flat in ivec2 vKind;
flat in vec4 vInst;
out vec4 outColor;

float on(int program) {
  if (program == 0) return uLampOn * powerAt(vWorld.xz);
  if (program == 1) return 1.0;
  return uWindowLevel * powerAt(vWorld.xz);
}

/** Share of a pixel `foot` wide that lies between a and b in every period of a pattern. */
float share(float x, float period, float a, float b, float foot) {
  float f = max(foot, 1e-4) / period, w = (b - a) / period, c = (a + b) * 0.5 / period;
  vec2 e = x / period - c + f * vec2(0.5, -0.5), k = floor(e + 0.5), q = w * k + clamp(e - k, -0.5 * w, 0.5 * w);
  return saturate((q.x - q.y) / f);
}
float lines(float x, float period, float wide, float foot) { return share(x, period, -0.5 * wide, 0.5 * wide, foot); }
float band(float x, float a, float b, float foot) { return saturate((min(x + 0.5 * foot, b) - max(x - 0.5 * foot, a)) / max(foot, 1e-4)); }

/** Unit vector along the surface in which the first pattern coordinate grows. */
vec3 across(vec3 w, vec3 n) {
  vec3 px = dFdx(w), py = dFdy(w);
  vec2 ux = dFdx(vUv), uy = dFdy(vUv);
  vec3 t = (px * uy.y - py * ux.y) * sign(ux.x * uy.y - uy.x * ux.y);
  t -= n * dot(n, t);
  return t / max(length(t), 1e-9);
}

/** Sheet with ribs along the second coordinate: the flanks lean, the valleys lie in the shade of the ribs. They fade out
    while a rib is still three pixels wide: finer ones beat against the grid of the screen. */
void ribs(inout Surface s, vec3 w, float period, float top, float lean, vec2 px) {
  float foot = 1.4 * px.x, keep = saturate(1.55 - 5.0 * px.x / period), flank = period * 0.14;
  float valley = 1.0 - top / period;
  if (keep <= 0.0) { s.ao *= 1.0 - 0.12 * valley; return; }
  float up = share(vUv.x, period, 0.0, flank, foot), down = share(vUv.x, period, flank + top, 2.0 * flank + top, foot);
  s.normal = normalize(s.normal + across(w, s.normal) * lean * keep * (down - up));
  s.ao *= 1.0 - 0.12 * mix(valley, 1.0 - share(vUv.x, period, flank, flank + top, foot), keep);
}

/** Leans the normal as a rough surface with these two slopes along the pattern would. */
void tilt(inout Surface s, vec3 w, vec2 slope) {
  vec3 t = across(w, s.normal);
  s.normal = normalize(s.normal - t * slope.x - cross(s.normal, t) * slope.y);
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
  float near = 1.0 - smoothstep(60.0, 260.0, dist);
  vec2 px = fwidth(vUv) + 1e-4;
  float grime = fbm(w.xz * 0.7 + w.y * 0.45);
  float dirt = 1.0; // how readily the yard's dust stays on it

  if (mat == 1) { s.rough = 0.44; s.albedo *= 1.0 - 0.16 * near * smoothstep(0.45, 0.8, grime); }
  else if (mat == 2) { s.metal = 1.0; s.rough = 0.36; }
  else if (mat == 3) { s.albedo *= 0.08; s.rough = 0.05; dirt = 0.3; }
  else if (mat == 5) { s.albedo = vInst.rgb; s.rough = 0.22; dirt = 0.35; }
  else if (mat == 6) { s.rough = 0.95; dirt = 0.4; }
  else if (mat == 7) {
    vec2 cell = floor(vUv / vec2(2.4, 3.0));
    float r = hash12(cell + floor(w.xz * 0.2) + floor(vNormal.xz * 3.0));
    s.emissive = mix(blackbody(3300.0), blackbody(4600.0), hash12(cell * 1.7)) * step(r, 0.72) * uWindowLevel * mix(0.004, 0.026, uNight) * powerAt(w.xz);
    s.albedo = vec3(0.012); s.rough = 0.05; dirt = 0.3;
  }
  else if (mat == 8) { s.translucency = 0.35; s.rough = 1.0; s.albedo *= 0.75 + 0.5 * vnoise(w.xz * 3.0 + w.y * 2.0); }
  else if (mat == 11) {
    s.albedo *= (1.0 - 0.3 * near * max(lines(vUv.x, 3.6, 0.03, px.x), lines(vUv.y, 2.4, 0.03, px.y))) * (0.84 + 0.32 * fbm(vUv * vec2(0.5, 0.18) + 3.0));
  }
  else if (mat == 12) { s.rough = 0.6; ribs(s, w, 0.28, 0.1, 0.5, px); s.albedo *= 0.94 + 0.12 * vnoise(vec2(vUv.x * 0.9, vUv.y * 0.3)); }
  else if (mat == 32) {
    // White roof sheets, welded at the edges; dust settles along the welds and where the rain stood.
    float weld = lines(vUv.y, 3.05, 0.07, px.y), joint = lines(vUv.x, 30.0, 0.09, px.x);
    float old = fbm(vUv * vec2(0.012, 0.05) + 7.0), pond = fbm(vUv * 0.055 + 31.0), sheet = hash12(floor(vUv / vec2(30.0, 3.05)));
    s.albedo *= (0.95 + 0.05 * sheet) * (0.86 + 0.26 * old) * (1.0 - 0.13 * smoothstep(0.52, 0.66, pond)) * (1.0 - 0.3 * max(weld, joint));
    s.albedo *= mix(vec3(1.0), vec3(1.0, 0.975, 0.935), smoothstep(0.35, 0.7, pond));
    s.rough = 0.72; dirt = 0.0;
  }
  else if (mat == 33) {
    // Insulated metal panels laid level, 1.07 m tall.
    float seam = lines(vUv.y, 1.07, 0.022, px.y), k = floor(vUv.y / 1.07), run = floor(vUv.x / 9.1);
    s.rough = 0.42;
    s.albedo *= (1.0 + 0.035 * (hash12(vec2(run, k)) - 0.5)) * (1.0 - 0.5 * max(seam, 0.8 * lines(vUv.x, 9.1, 0.02, px.x)));
    float keep = saturate(1.2 - px.y);
    s.normal = normalize(s.normal + vec3(0.0, 1.0, 0.0) * keep * 0.012 * (fract(vUv.y / 1.07) - 0.5 + (hash12(vec2(k, run)) - 0.5) * 0.8));
    s.albedo *= 0.95 + 0.1 * fbm(vec2(vUv.x * 0.5, vUv.y * 0.07));
  }
  else if (mat == 34) {
    // Painted concrete cast flat and tilted up: joints every 7.6 m, level grooves, streaks below the edge of the roof.
    float joint = lines(vUv.x, 7.62, 0.035, px.x), groove = lines(vUv.y - 1.2, 4.1, 0.03, px.y);
    float slab = hash11(floor(vUv.x / 7.62) + 3.0), run = fbm(vec2(vUv.x * 1.3, vUv.y * 0.05 + 9.0));
    s.albedo *= (0.975 + 0.05 * slab) * (1.0 - 0.45 * joint - 0.22 * groove) * (1.0 - 0.14 * smoothstep(0.48, 0.75, run));
    s.rough = 0.86;
  }
  else if (mat == 35) {
    // Ribbed steel sheet a metre wide.
    s.rough = 0.4;
    s.albedo *= 0.975 + 0.05 * hash11(floor(vUv.x / 0.9) + 11.0);
    s.albedo *= 0.93 + 0.14 * fbm(vec2(vUv.x * 0.25, vUv.y * 0.06) + 5.0);
    ribs(s, w, 0.3, 0.05, 0.55, px);
  }
  else if (mat == 36) {
    // Solar modules, 1.13 by 2.28 m: dark cells behind glass in thin bright frames.
    float frame = max(lines(vUv.x, 1.134, 0.035, px.x), lines(vUv.y, 2.278, 0.035, px.y));
    float cell = max(lines(vUv.x, 0.183, 0.004, px.x), lines(vUv.y, 0.0925, 0.004, px.y));
    float tone = hash12(floor(vUv / vec2(1.134, 2.278)));
    s.albedo = mix(vec3(0.010, 0.013, 0.026) * (0.8 + 0.5 * tone) + 0.05 * cell, vec3(0.42), frame);
    s.rough = 0.14 + 0.05 * tone; dirt = 0.5;
    s.normal = normalize(s.normal + vec3(tone - 0.5, 0.0, hash12(vec2(tone, 3.0)) - 0.5) * 0.008);
  }
  else if (mat == 37) {
    s.metal = 0.72;
    s.rough = 0.46 + 0.14 * grime;
    s.albedo *= 0.86 + 0.28 * vnoise(vUv * 3.0 + w.y);
  }
  else if (mat == 38) {
    // Finned coil: tubes every hand's breadth behind fins too fine to see.
    float tube = lines(vUv.y, 0.32, 0.05, px.y), fins = lines(vUv.x, 0.6, 0.03, px.x);
    s.metal = 0.3; s.rough = 0.62;
    s.albedo *= (0.8 + 0.4 * vnoise(vec2(vUv.x * 2.0, vUv.y * 0.6))) * (1.0 + 0.7 * tube + 0.5 * fins);
  }
  else if (mat == 39) {
    // Level slats that lean outwards: each throws a shadow into the gap below it.
    float gap = share(vUv.y, 0.11, 0.0, 0.05, px.y);
    float keep = saturate(1.2 - 2.0 * px.y / 0.11);
    s.albedo *= 1.0 - 0.72 * gap;
    s.normal = normalize(s.normal + vec3(0.0, 0.45 * keep * (1.0 - gap), 0.0));
    s.ao *= 1.0 - 0.4 * gap;
    s.rough = 0.5;
  }
  else if (mat == 40) {
    // Coated tent cloth over arches.
    float arch = lines(vUv.x, 3.05, 0.10, px.x);
    s.translucency = 0.45; s.rough = 0.6;
    s.albedo *= (1.0 - 0.12 * arch) * (0.93 + 0.14 * fbm(vUv * vec2(0.8, 0.12) + 2.0));
    s.normal = normalize(s.normal + across(w, s.normal) * 0.10 * saturate(1.2 - px.x) * cos(vUv.x * 2.06));
  }
  else if (mat == 42) {
    // Long side of a battery cabinet, 2.62 m tall, doors 1.1 m wide: gaps, a louvred grille on each door, the handle.
    float y = vUv.y, gap = lines(vUv.x, 1.1, 0.03, px.x), edge = band(y, 0.0, 0.05, px.y) + band(y, 2.5, 2.54, px.y);
    float grille = band(y, 1.94, 2.42, px.y) * share(vUv.x, 1.1, 0.12, 0.98, px.x);
    float slat = share(y, 0.08, 0.0, 0.034, px.y);
    float handle = band(y, 1.0, 1.32, px.y) * share(vUv.x, 1.1, 0.9, 0.96, px.x);
    float label = band(y, 1.45, 1.6, px.y) * share(vUv.x, 4.4, 0.35, 0.6, px.x);
    s.rough = 0.4;
    s.albedo *= mix(1.0, 0.55 - 0.42 * slat, grille) * (1.0 - 0.62 * max(gap, min(edge, 1.0))) * (1.0 - 0.9 * handle);
    s.albedo = mix(s.albedo, vec3(0.62, 0.42, 0.05), label);
  }
  else if (mat == 43) { s.albedo = vInst.rgb * dot(s.albedo, vec3(0.3333)); s.rough = 0.5; s.albedo *= 1.0 - 0.2 * near * smoothstep(0.45, 0.8, grime); }
  else if (mat == 45) {
    // Long side of a chiller on its trailer, by height above the ground: twelve pale V panels under a pale deck, dark coils
    // in the gaps between them, below that an open frame with posts, below that the trailer.
    float y = vUv.y, x = vUv.x - 0.5, wide = 1.02 * saturate((y - 2.42) / 1.28);
    float panel = band(y, 2.42, 3.7, px.y) * band(x, 0.0, 13.0, px.x) * share(x, 1.0833, 0.5417 - 0.5 * wide, 0.5417 + 0.5 * wide, px.x);
    float rail = band(y, 3.7, 4.1, px.y) + band(y, 2.3, 2.42, px.y) + band(y, 1.4, 1.6, px.y);
    float post = band(y, 1.6, 2.3, px.y) * lines(x, 2.1667, 0.09, px.x);
    float shell = band(y, 1.62, 2.2, px.y) * 0.3;
    float pale = min(1.0, panel + rail + post);
    s.albedo = mix(vec3(0.012 + 0.12 * shell), vInst.rgb * (1.0 - 0.14 * panel), pale);
    s.ao *= mix(0.6, 1.0, pale);
    s.rough = 0.5;
  }
  else if (mat == 44 || mat == 46) {
    // Fan seen from afar: cowl as a pale ring round a dark throat, four units across. 46: a deck of them in the paint of the machine.
    if (mat == 46) s.albedo = vInst.rgb * 1.25;
    float r = length(mod(vUv, 4.0) - 2.0), f = max(max(px.x, px.y), 1e-3) * 0.7;
    float inside = 1.0 - smoothstep(1.62 - f, 1.62 + f, r), ring = 1.0 - smoothstep(1.8 - f, 1.8 + f, r);
    s.albedo = mix(mix(s.albedo * 0.62, s.albedo, ring), s.albedo * vec3(0.16, 0.17, 0.18), inside * 0.82);
    s.rough = 0.8;
  }
  else if (mat == 47) {
    // Coated sheets with standing seams, lapped every 12 m. Every 18.3 m a raised cap covers a joint: from above a thin grey
    // line, against a low sun a bright one.
    float y = vUv.y - 8.2, side = y - 18.32 * floor(y / 18.32 + 0.5), keep = saturate(1.5 - 1.5 * px.y);
    float cap = lines(y, 18.32, 0.62, px.y), seam = lines(vUv.y, 0.61, 0.035, px.y), lap = lines(vUv.x, 12.2, 0.06, px.x);
    float old = fbm(vUv * vec2(0.05, 0.012) + 7.0), sheet = hash12(floor(vUv / vec2(12.2, 0.61)));
    s.normal = normalize(s.normal + cross(s.normal, across(w, s.normal)) * 0.75 * cap * keep * sign(side));
    s.albedo *= (0.975 + 0.05 * sheet) * (0.88 + 0.22 * old) * (1.0 - 0.22 * max(seam, lap)) * (1.0 - 0.3 * cap);
    s.metal = 0.35 * cap;
    s.rough = mix(0.62, 0.34, cap); dirt = 0.0;
  }
  else if (mat == 48) {
    // Freight under film or tarpaulin: slack folds, creases down the corners, two straps around it, skids below the hem.
    vec2 q = vUv * vec2(1.5, 0.6) + w.xz * 0.37;
    float slack = fbm(q), keep = saturate(1.5 - 8.0 * max(px.x, px.y));
    if (keep > 0.0) tilt(s, w, 3.2 * keep * vec2(fbm(q + vec2(0.1, 0.0)) - slack, fbm(q + vec2(0.0, 0.1)) - slack));
    float strap = lines(vUv.x - 0.5, 1.15, 0.05, px.x), side = step(abs(vNormal.y), 0.5);
    float under = side * band(vUv.y, -1.0, 0.11, px.y);
    s.albedo *= (0.82 + 0.34 * slack) * (1.0 - 0.45 * strap) * (1.0 - 0.8 * under);
    s.rough = mix(0.34, 0.6, slack); dirt = 0.6;
  }
  else if (mat == 49) {
    // Timber crate: level boards with dark gaps between them, upright battens nailed over them, skids at the foot.
    float k = floor(vUv.y / 0.14), side = step(abs(vNormal.y), 0.5);
    float gap = lines(vUv.y, 0.14, 0.014, px.y), batten = lines(vUv.x - 0.06, 1.1, 0.1, px.x), edge = lines(vUv.x - 0.12, 1.1, 0.025, px.x);
    float tone = mix(0.5, hash12(vec2(k, floor(vUv.x / 2.4 + hash11(k)))), saturate(1.4 - 7.0 * px.y));
    float grain = fbm(vec2(vUv.x * 0.9 + k * 5.0, vUv.y * 19.0));
    float under = side * band(vUv.y, -1.0, 0.1, px.y) * (1.0 - lines(vUv.x - 0.06, 1.1, 0.16, px.x));
    s.albedo *= (0.78 + 0.34 * tone) * (0.84 + 0.32 * grain) * mix(1.0 - 0.7 * gap, 1.12, batten) * (1.0 - 0.45 * edge) * (1.0 - 0.8 * under);
    s.rough = 0.9; dirt = 0.7;
  }
  else {
    dirt = mix(0.4, 1.0, smoothstep(0.02, 0.2, luma(s.albedo))); // black cloth and rubber stay darker than the ground they stand on
    s.albedo *= 1.0 - 0.16 * near * smoothstep(0.4, 0.8, grime);
  }

  // Fresh white paint and roofing give back four fifths of the light, after a year in the open two thirds.
  s.albedo *= 1.0 - 0.2 * smoothstep(0.4, 0.85, luma(s.albedo));

  // The yards are bare loess and gravel: brown dust on everything that stands in them, most of it low down.
  float low = exp(-max(vHeight, 0.0) * 1.7);
  float dust = dirt * (0.42 * low * smoothstep(0.15, 0.75, grime + 0.35 * low) + 0.10 * saturate(s.normal.y) * grime);
  s.albedo = mix(s.albedo, vec3(0.30, 0.225, 0.15), dust * (1.0 - s.metal * 0.5));
  s.rough = mix(s.rough, 0.9, dust);

  s.ao *= vShine.y;
  if (uWet > 0.0 && s.normal.y > 0.3 && mat != 3 && mat != 7) { s.albedo *= mix(1.0, 0.65, uWet); s.rough = mix(s.rough, 0.15, uWet); }
  if (uSnow > 0.0) s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.4, 0.8, s.normal.y));

  if (vShine.x > 0.0) {
    vec3 c = srgbToLinear(vColor);
    s.emissive += c / max(luma(c), 0.02) * vShine.x * on(vKind.y);
    if (mat == 4) s.albedo = srgbToLinear(vColor) * 0.6;
  }
  outColor = vec4(shadeSurface(s, w), 1.0);
}
