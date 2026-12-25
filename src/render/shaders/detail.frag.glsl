// Relief (R, metres) and tone (G) of one tileable ground material. Drawn once at start-up; see Detail.ts.
precision highp float;
uniform int uLayer;
in vec2 vUv;
out vec4 outColor;

float h1(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
vec2 h2(vec2 p) { return fract(sin(vec2(dot(p, vec2(269.5, 183.3)), dot(p, vec2(113.5, 271.9)))) * 43758.5453); }
float noise(vec2 p, vec2 per) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h1(mod(i, per)), h1(mod(i + vec2(1, 0), per)), f.x), mix(h1(mod(i + vec2(0, 1), per)), h1(mod(i + vec2(1, 1), per)), f.x), f.y);
}
float fb(vec2 uv, float per, int n) {
  float a = 0.5, s = 0.0;
  for (int i = 0; i < n; i++) { s += a * noise(uv * per, vec2(per)); per *= 2.0; a *= 0.5; }
  return s;
}
/** Nearest and second nearest cell centre (xy), the cell's random number (z); `to` points at the nearest centre. */
vec3 cells(vec2 uv, float per, float jitter, float seed, out vec2 to) {
  vec2 p = uv * per, i = floor(p), f = fract(p);
  float d1 = 9.0, d2 = 9.0, id = 0.0;
  to = vec2(0.0);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 g = vec2(x, y), c = mod(i + g, per) + seed;
    vec2 o = g + mix(vec2(0.5), h2(c), jitter) - f;
    float d = dot(o, o);
    if (d < d1) { d2 = d1; d1 = d; to = o; id = h1(c + 0.37); } else if (d < d2) d2 = d;
  }
  return vec3(sqrt(d1), sqrt(d2), id);
}
/** Overlapping blades or leaves, one per cell: height of the topmost (x) and its random number (y). */
vec2 blades(vec2 uv, float per, float len, float wid, float seed) {
  vec2 p = uv * per, i = floor(p), f = fract(p);
  vec2 best = vec2(0.0, 0.5);
  for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) {
    vec2 g = vec2(x, y), c = mod(i + g, per) + seed;
    vec2 r = h2(c), root = g + r - f;
    float a = 6.2832 * h1(c + 0.71), id = h1(c + 0.13);
    vec2 dir = vec2(cos(a), sin(a));
    float t = clamp(-dot(root, dir) / len, 0.0, 1.0);
    float d = length(root + dir * len * t), w = wid * (1.0 - t * 0.75);
    if (d < w) {
      float z = (0.3 + 0.7 * t) * (1.0 - 0.35 * d / w) * (0.55 + 0.45 * id);
      if (z > best.x) best = vec2(z, id);
    }
  }
  return best;
}
vec2 over(vec2 a, vec2 b) { return b.x > a.x ? b : a; }

void main() {
  vec2 uv = vUv, to;
  float h = 0.0, tone = 0.5;
  if (uLayer == 0) { // mown lawn, 2.2 m
    vec2 b = over(over(blades(uv, 58.0, 1.5, 0.17, 0.0), blades(uv, 47.0, 1.7, 0.16, 40.0)), blades(uv, 71.0, 1.4, 0.18, 90.0));
    h = b.x * 0.035;
    tone = 0.16 + b.x * 0.5 + (b.y - 0.5) * 0.22 + (fb(uv, 5.0, 3) - 0.45) * 0.22;
  } else if (uLayer == 1) { // rough grass and weeds, 3 m
    float clump = smoothstep(0.32, 0.62, fb(uv, 6.0, 3));
    vec2 b = over(over(blades(uv, 34.0, 1.9, 0.15, 7.0), blades(uv, 27.0, 1.9, 0.14, 50.0)), blades(uv, 52.0, 1.7, 0.17, 80.0));
    h = b.x * mix(0.05, 0.14, clump);
    tone = 0.14 + b.x * mix(0.32, 0.55, clump) + (b.y - 0.5) * 0.3 + (fb(uv, 4.0, 3) - 0.45) * 0.3;
  } else if (uLayer == 2) { // leaf litter, 2.4 m
    vec2 b = over(over(blades(uv, 24.0, 0.55, 0.34, 3.0), blades(uv, 31.0, 0.5, 0.33, 60.0)), blades(uv, 40.0, 0.5, 0.36, 20.0));
    vec2 twig = blades(uv, 7.0, 1.6, 0.035, 11.0);
    h = b.x * 0.03 + twig.x * 0.02;
    tone = 0.18 + b.x * 0.35 + (b.y - 0.5) * 0.42 - twig.x * 0.14;
  } else if (uLayer == 3) { // bare and tilled soil, 3.2 m
    vec3 c = cells(uv, 38.0, 0.95, 0.0, to);
    float lump = max(0.0, 1.0 - c.x * 1.25) * c.z;
    h = fb(uv, 8.0, 5) * 0.07 + lump * 0.03;
    tone = 0.32 + fb(uv, 6.0, 5) * 0.32 + lump * 0.12;
  } else if (uLayer == 4) { // river sand, 3 m
    float bend = fb(uv, 4.0, 3) * 5.0;
    float k = fract(uv.y * 26.0 + bend), rip = smoothstep(0.0, 0.7, k) * (1.0 - smoothstep(0.7, 1.0, k));
    float where = smoothstep(0.36, 0.58, fb(uv + 0.31, 3.0, 3));
    h = rip * 0.012 * where + fb(uv, 12.0, 4) * 0.015;
    tone = 0.45 + (rip - 0.4) * 0.09 * where + (noise(uv * 420.0, vec2(420.0)) - 0.5) * 0.1 + (fb(uv, 5.0, 4) - 0.45) * 0.14;
  } else if (uLayer == 5) { // drying mud, 3.2 m
    vec2 q = uv + (vec2(fb(uv, 9.0, 3), fb(uv + 0.5, 9.0, 3)) - 0.45) * 0.05;
    vec3 c = cells(q, 13.0, 0.9, 5.0, to);
    float crack = smoothstep(0.02, 0.13, c.y - c.x), open = smoothstep(0.35, 0.55, fb(uv + 0.7, 3.0, 3));
    h = mix(1.0, crack, open) * 0.022 + fb(uv, 6.0, 4) * 0.03;
    tone = 0.42 * mix(1.0, 0.35 + 0.65 * crack, open) + (c.z - 0.5) * 0.06 * open + (fb(uv, 4.0, 4) - 0.45) * 0.2;
  } else if (uLayer == 6) { // riprap, 5 m
    vec2 tilt;
    vec3 a = cells(uv, 8.0, 0.95, 2.0, to);
    tilt = h2(vec2(a.z * 91.0, 3.0)) - 0.5;
    float big = (0.35 + 0.5 * a.z + dot(to, tilt) * 1.1) * smoothstep(0.0, 0.16, a.y - a.x);
    vec3 b = cells(uv, 19.0, 0.95, 9.0, to);
    tilt = h2(vec2(b.z * 57.0, 8.0)) - 0.5;
    float small = (0.2 + 0.25 * b.z + dot(to, tilt) * 0.5) * smoothstep(0.0, 0.16, b.y - b.x);
    h = max(big, small) * 0.55;
    tone = big > small ? 0.18 + big * 0.32 + (a.z - 0.5) * 0.2 : 0.1 + small * 0.4 + (b.z - 0.5) * 0.14;
    tone += (fb(uv, 40.0, 3) - 0.45) * 0.14;
  } else if (uLayer == 7) { // cobblestones, 3 m
    vec2 q = uv + (vec2(fb(uv, 7.0, 2), fb(uv + 0.4, 7.0, 2)) - 0.4) * 0.025;
    vec3 c = cells(q * vec2(1.0, 1.0), 13.0, 0.62, 4.0, to);
    float gap = smoothstep(0.02, 0.2, c.y - c.x);
    vec2 tilt = h2(vec2(c.z * 37.0, 5.0)) - 0.5;
    float dome = sqrt(max(0.0, 1.0 - c.x * c.x * 1.7));
    h = gap * (0.05 * dome + 0.03 * c.z + dot(to, tilt) * 0.03) + fb(uv, 50.0, 2) * 0.004;
    tone = mix(0.12, 0.36 + (c.z - 0.5) * 0.3 + dome * 0.12, gap) + (fb(uv, 30.0, 3) - 0.45) * 0.16;
  } else if (uLayer == 8) { // worn asphalt, 2.4 m
    vec3 c = cells(uv, 170.0, 1.0, 0.0, to);
    vec2 q = uv + (vec2(fb(uv, 5.0, 4), fb(uv + 0.6, 5.0, 4)) - 0.45) * 0.3;
    vec3 k = cells(q, 2.0, 0.9, 21.0, to);
    float line = 1.0 - smoothstep(0.0, 0.012, k.y - k.x);
    line *= smoothstep(0.42, 0.6, fb(uv + 0.2, 3.0, 3));
    h = (1.0 - c.x) * 0.0035 - line * 0.012;
    tone = 0.42 + (c.z - 0.5) * 0.22 + (fb(uv, 4.0, 5) - 0.47) * 0.22 - line * 0.24;
  } else if (uLayer == 9) { // concrete in 1.5 m slabs, 3 m
    vec2 g = abs(fract(uv * 2.0) - 0.5), id = floor(uv * 2.0);
    float joint = smoothstep(0.4925, 0.4965, max(g.x, g.y));
    float broom = noise(uv * vec2(30.0, 420.0), vec2(30.0, 420.0));
    h = broom * 0.0016 - joint * 0.014;
    tone = 0.46 + (broom - 0.5) * 0.05 + (fb(uv, 5.0, 5) - 0.47) * 0.2 + (h1(id + 3.0) - 0.5) * 0.06 - joint * 0.26;
  } else if (uLayer == 10) { // gravel and ballast, 1.6 m
    vec3 a = cells(uv, 24.0, 0.95, 1.0, to);
    float big = sqrt(max(0.0, 1.0 - a.x * a.x * 1.9)) * (0.55 + 0.45 * a.z);
    vec3 b = cells(uv, 47.0, 0.95, 6.0, to);
    float small = sqrt(max(0.0, 1.0 - b.x * b.x * 1.9)) * (0.3 + 0.35 * b.z);
    h = max(big, small) * 0.035;
    tone = big > small ? 0.12 + big * 0.3 + (a.z - 0.5) * 0.34 : 0.08 + small * 0.38 + (b.z - 0.5) * 0.26;
  } else { // brick pavers, 1.2 m
    vec2 p = uv * vec2(6.0, 12.0);
    p.x += 0.5 * mod(floor(p.y), 2.0);
    vec2 id = vec2(mod(floor(p.x), 6.0), mod(floor(p.y), 12.0)), g = abs(fract(p) - 0.5);
    float joint = max(smoothstep(0.465, 0.49, g.x), smoothstep(0.435, 0.48, g.y));
    h = (1.0 - joint) * 0.006 + (h1(id) - 0.5) * 0.002;
    tone = mix(0.44 + (h1(id + 9.0) - 0.5) * 0.24, 0.24, joint) + (fb(uv, 24.0, 3) - 0.45) * 0.12;
  }
  outColor = vec4(h, max(tone, 0.02), 0.0, 1.0);
}
