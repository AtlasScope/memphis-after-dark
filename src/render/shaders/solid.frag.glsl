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
  else if (mat == 8) { s.translucency = 0.35; s.rough = 1.0; s.albedo *= 0.75 + 0.5 * vnoise(w.xz * 3.0 + w.y * 2.0); }
  else if (mat == 9) {
    vec2 br = vUv / vec2(0.215, 0.075);
    br.x += 0.5 * mod(floor(br.y), 2.0);
    vec2 bf = fract(br);
    float aa = near * saturate(1.0 - max(px.x / 0.1, px.y / 0.035));
    s.albedo *= 1.0 + aa * (0.25 * (hash12(floor(br)) - 0.5) + 0.3 * max(smoothstep(0.94, 0.98, bf.x), smoothstep(0.86, 0.94, bf.y)));
    s.albedo *= 0.88 + 0.24 * fbm(vUv * 0.4);
  }
  else if (mat == 10 || mat == 11) {
    vec2 j = vUv / (mat == 10 ? vec2(1.2, 0.6) : vec2(3.6, 2.4));
    if (mat == 10) j.x += 0.5 * mod(floor(j.y), 2.0);
    vec2 f = abs(fract(j) - 0.5);
    float line = max(smoothstep(0.485, 0.497, f.x), smoothstep(0.475, 0.495, f.y));
    s.albedo *= 1.0 - near * line * 0.35 * saturate(1.0 - max(px.x, px.y) * 12.0);
    s.albedo *= 0.86 + 0.28 * fbm(vUv * vec2(0.5, 0.18) + 3.0);
  }
  else if (mat == 12) { s.rough = 0.5; s.albedo *= 1.0 - near * 0.25 * smoothstep(0.5, 1.0, abs(fract(vUv.x / 0.28) - 0.5) * 2.0); }
  else if (mat == 13) {
    // Laced steel: zig-zag bars between two solid flanges.
    float t = abs(fract(vUv.x / 0.62 + vUv.y / 0.75) - 0.5), q = abs(fract(vUv.x / 0.62 - vUv.y / 0.75) - 0.5);
    float bars = min(t, q);
    float hole = smoothstep(0.10, 0.13, bars) * (1.0 - smoothstep(40.0, 120.0, dist));
    if (hole > 0.5) discard;
    s.rough = 0.6;
    s.albedo *= mix(0.72, 1.0, 1.0 - smoothstep(40.0, 120.0, dist));
  }
  else if (mat == 14) {
    // Polished steel sheets, each a hair out of true and bowed between its fixings: reflections break at every joint.
    vec2 size = vec2(1.6, 3.3), c = vUv / size, f = fract(c) - 0.5;
    float keep = saturate(1.6 - 2.4 * max(px.x / size.x, px.y / size.y));
    vec3 T = normalize(vec3(s.normal.z, 0.0, -s.normal.x) + vec3(1e-5, 0.0, 0.0)), B = cross(s.normal, T);
    vec2 bow = (f * 0.022 + (vec2(hash12(floor(c)), hash12(floor(c) + 71.0)) - 0.5) * 0.016) * keep;
    s.normal = normalize(s.normal + T * bow.x + B * bow.y);
    s.metal = 1.0;
    s.rough = mix(0.17, 0.11, keep);
    vec2 edge = smoothstep(vec2(0.5) - vec2(0.012, 0.022) - px / size, vec2(0.5) - vec2(0.006, 0.012), abs(f));
    s.albedo *= 1.0 - 0.45 * edge.y * saturate(1.5 - px.y / size.y * 3.0) - 0.22 * edge.x * keep;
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
    vec2 q = vUv / g.size;
    glaze(s, g, floor(q), (fract(q) - 0.5) * g.size, px, normalize(w - uCam), 1.0, dist, g.use == 6 ? 1.0 : powerAt(w.xz));
  }
#endif

  if (uWet > 0.0 && s.normal.y > 0.3 && mat != 3 && mat != 7) { s.albedo *= mix(1.0, 0.65, uWet); s.rough = mix(s.rough, 0.15, uWet); }
  if (uSnow > 0.0) s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.4, 0.8, s.normal.y));

  if (vShine.x > 0.0) {
    float L = vShine.x;
    vec3 c = srgbToLinear(vColor);
    c /= max(luma(c), 0.02);
    if (vKind.z == 3) { c = uShow.rgb; L *= uShow.a; }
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
    s.emissive += c * L * on(vKind.z);
    if (mat == 4) s.albedo = srgbToLinear(vColor) * 0.6;
  }
  outColor = vec4(shadeSurface(s, w), 1.0);
}
