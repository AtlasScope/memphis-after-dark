#include <mad_sky>
in vec2 vUv;
in vec3 vTint, vW, vN;
flat in vec4 vExtra;
flat in float vKind;
in float vOn;
uniform sampler2D tGlow;
uniform float uClipY, uPixel, uWet, uSnow, uCrowd;
uniform vec4 uGlass;
uniform vec4 uWallOf[10];  // colour of a room's walls, light level in klx
uniform vec4 uLampOf[10];  // colour of its lamps, how many people
uniform vec4 uGlowOf[10];  // coloured light at the back, height of the ceiling
#ifndef MIRROR
uniform highp sampler2D tPictures;
flat in vec4 vSeen, vShine;
#endif
out vec4 outColor;

vec3 patchAt(vec2 uv, float lod) { vec3 c = textureLod(tGlow, uv, lod).rgb; return c * c * (0.8 + 0.2 * c); }

/** Light of one row of lamps on cords, at p on something turned towards n. */
float lampsAt(vec3 p, vec3 n, float z, float hang) {
  float e = 0.0;
  for (int k = 0; k < 2; k++) {
    vec3 a = vec3((floor(p.x / 1.9 - 0.5) + float(k) + 0.5) * 1.9 - p.x, hang - p.y, z - p.z);
    float d2 = dot(a, a) + 0.04;
    a /= sqrt(d2);
    e += saturate(dot(a, n) * 0.85 + 0.15) * (0.22 + 0.78 * smoothstep(-0.15, 0.35, a.y)) / d2;
  }
  return e * 0.75;
}

/** What one sees through a shop window: a deep room with lamps on cords, bottles on lit shelves, tables and guests, kcd/m2. */
vec3 room(vec3 w, vec3 dir, vec3 n, float px) {
  const float SPAN = 7.6, CORD = 1.9;
  vec3 right = vec3(n.z, 0.0, -n.x);
  int look = int(vExtra.y + 0.5);
  vec4 wall = uWallOf[look], lamp = uLampOf[look], glow = uGlowOf[look];
  float seed = vExtra.z * 17.0, x0 = dot(w, right) + seed * 3.1, y0 = vUv.y;
  vec3 r = vec3(dot(dir, right), dir.y, max(-dot(dir, n), 0.03));
  if (abs(r.x) < 1e-4) r.x = 1e-4;
  if (abs(r.y) < 1e-4) r.y = 1e-4;
  float deep = 6.5 + 2.5 * hash11(seed + 0.5), high = glow.w, hang = high - 1.15;
  // Where the view ends: back wall, one of the side walls, ceiling or floor
  float c = floor(x0 / SPAN), tb = deep / r.z, ts = ((r.x > 0.0 ? c + 1.0 : c) * SPAN - x0) / r.x, tv = max((r.y > 0.0 ? high - y0 : -y0) / r.y, 0.0);
  float t = min(tb, min(ts, tv));
  bool back = t == tb, aside = !back && t == ts;
  vec3 p = vec3(x0, y0, 0.0) + r * t;
  vec3 face = back ? vec3(0.0, 0.0, -1.0) : aside ? vec3(-sign(r.x), 0.0, 0.0) : vec3(0.0, -sign(r.y), 0.0);
  float soft = px * t + 0.01, own = hash12(vec2(c, seed + 3.0));
  float e = (lampsAt(p, face, 1.5, hang) + lampsAt(p, face, 3.9, hang) + lampsAt(p, face, 6.3, hang)) * (back ? 0.72 : 1.0);
  vec3 E = lamp.rgb * wall.a * (e + 0.06), a, L;
  if (back || aside) { // panelling, and pictures in black frames above it
    vec2 q = vec2(aside ? p.z : p.x - c * SPAN, p.y);
    a = wall.rgb * (0.7 + 0.5 * vnoise(vec2(p.x * 0.7 + p.z, q.y * 0.6)));
    a = mix(a, wall.rgb * vec3(0.45, 0.38, 0.34), 1.0 - smoothstep(1.05 - soft, 1.05 + soft, q.y));
    vec2 g = vec2(q.x / 0.92, (q.y - 1.25) / 0.85), cell = floor(g), f = abs(fract(g) - 0.5), s = soft / vec2(0.92, 0.85);
    vec3 h = hash32(cell + vec2(41.0 * c + 7.0, seed * 13.0 + (aside ? 3.0 : 0.0)));
    vec2 half_ = 0.25 + 0.16 * h.xy, in_ = smoothstep(-s, s, half_ - f);
    vec3 picture = mix(vec3(0.3, 0.26, 0.2), h * h.yzx, 0.4) * (any(greaterThan(f, half_ - 0.03)) ? 0.12 : 0.8);
    if (cell.y >= 0.0 && cell.y < 2.0 && h.z > 0.35) a = mix(a, picture, in_.x * in_.y);
    L = a * E / PI;
    if (back) {
      // A small stage or beer signs wash the wall in their own colour
      vec2 o = q - vec2(SPAN * (0.25 + 0.5 * own), 1.7);
      L += glow.rgb * 0.16 * exp(-(o.x * o.x * 0.35 + o.y * o.y * 0.5)) * (0.75 + 0.25 * sin(uTime * 1.3 + c * 2.0));
      // The bar: bottles on shelves that are lit from below
      float bx = q.x - SPAN * fract(0.55 + 0.3 * own), bar = smoothstep(-soft, soft, 2.0 - abs(bx)) * step(0.95, q.y) * step(q.y, 2.5);
      if (bar > 0.0) {
        float row = (q.y - 1.05) / 0.44, up = fract(row);
        vec3 b = hash32(vec2(floor(bx / 0.1) + 97.0 * c, floor(row) + 17.0 + seed));
        float bottle = step(up, 0.55 + 0.3 * b.x) * step(abs(fract(bx / 0.1) - 0.5), up < 0.42 + 0.12 * b.y ? 0.4 : 0.13) * step(0.12, b.z);
        bottle = mix(0.5, bottle, 1.0 - smoothstep(0.03, 0.1, soft));
        vec3 liquor = mix(vec3(0.5, 0.26, 0.08), mix(b, b.zxy * b.zxy, 0.5), 0.55);
        vec3 lit = lamp.rgb * wall.a * 0.175 * (0.25 + 0.75 * exp(-up * 2.2)) * mix(vec3(0.5, 0.4, 0.3), liquor, bottle) * (up < 0.06 ? 0.2 : 1.0);
        L = mix(L, lit, bar);
      }
    }
  } else if (r.y > 0.0) L = vec3(0.1, 0.085, 0.075) * mix(1.0, 0.35, smoothstep(0.24 - soft, 0.24 + soft, abs(fract(p.z / 0.62) - 0.5) * 0.62)) * E / PI; // joists
  else L = vec3(0.13, 0.085, 0.055) * (0.75 + 0.25 * hash11(floor(p.x / 0.14))) * E / PI; // boards
  L += glow.rgb * 0.012 * p.z * p.z / (deep * deep);
  // Nearer things hide what is behind them.
  for (int i = 2; i >= 0; i--) {
    float fi = float(i), lz = 1.5 + 2.4 * fi, z = 1.15 + 2.0 * fi + 0.5 * hash11(fi + seed * 7.0), tz = z / r.z;
    if (tz < t) {
      vec2 q = vec2(x0, y0) + r.xy * tz;
      float sf = px * tz + 0.012;
      vec3 at = vec3(q, z);
      // Tables, high ones to stand at and low ones
      float k = floor(q.x / 1.9), th = hash12(vec2(k, fi + 9.0 + seed)), gx = abs(fract(q.x / 1.9) - 0.5) * 1.9, h0 = th > 0.45 ? 1.06 : 0.75;
      float table = min(max(gx - (th > 0.45 ? 0.36 : 0.52), abs(q.y - h0 + 0.02) - 0.022), max(gx - 0.035, q.y - h0));
      float m = th > 0.2 ? 1.0 - smoothstep(-sf, sf, table) : 0.0;
      if (m > 0.0) {
        float top = (q.y - h0) / 0.03;
        L = mix(L, vec3(0.16, 0.09, 0.05) * lamp.rgb * wall.a * (lampsAt(at, vec3(0.0, 1.0, 0.0), lz, hang) * mix(0.12, 0.8, exp(-top * top)) + 0.05) / PI, m);
      }
      // Guests, two thirds of them on their feet
      float gu = q.x / 0.66 + 0.37 * fi, cp = floor(gu);
      if (hash12(vec2(cp, fi * 5.0 + 1.0 + seed)) < lamp.a * uCrowd) {
        vec3 h = hash32(vec2(cp, fi + 31.0 + seed));
        float g = (fract(gu) - 0.5) * 0.66 - (h.z - 0.5) * 0.2 - 0.03 * sin(uTime * (0.5 + h.x) + h.y * 6.28) * smoothstep(0.4, 1.7, q.y);
        float y = q.y - (h.x > 0.62 ? 1.32 : 1.58) - 0.27 * h.y, sh = 0.165 + 0.045 * h.x, ag = abs(g);
        float head = length(vec2((g - 0.015 * sign(h.z - 0.5)) * 1.25, y + 0.13)) - 0.124;
        float trunk = max(ag - mix(sh * 0.78, sh + 0.02, smoothstep(-0.85, -0.42, y)), y + 0.27 + 1.1 * pow(max(ag - 0.045, 0.0), 1.35));
        trunk = min(max(trunk, -y - 0.92), max(ag - 0.05, abs(y + 0.25) - 0.07));
        float legs = max(abs(ag - 0.085) - 0.072, y + 0.88);
        float bend = 0.09 * (1.0 - smoothstep(-0.85, -0.55, y)) * sign(g) * (h.z - 0.2);
        float arm = length(vec2(abs(g + bend) - sh, max(abs(y + 0.62) - 0.2, 0.0))) - 0.043;
        float shape = min(min(head, trunk), min(legs, arm));
        m = 1.0 - smoothstep(-sf, sf, shape);
        if (m > 0.0) {
          bool isHead = head < 0.02;
          vec3 skin = mix(vec3(0.09, 0.05, 0.035), vec3(0.42, 0.27, 0.2), h.y * h.z);
          vec3 cloth = mix(vec3(0.035), mix(vec3(dot(h, vec3(0.2))), h * 0.5, 0.45), h.x * h.x * 0.85);
          vec3 color = isHead ? mix(skin, vec3(0.03, 0.02, 0.015), smoothstep(-0.02, 0.02, y + 0.12 + 0.05 * sin(h.y * 20.0))) : y > -0.9 ? cloth : vec3(0.03, 0.035, 0.05);
          // Bodies are round: the side towards the lamps is the bright one.
          vec2 nn = vec2(clamp(g / 0.2, -1.0, 1.0), isHead ? clamp((y + 0.13) / 0.12, -1.0, 1.0) : 0.75 * smoothstep(-0.55, -0.28, y));
          float eg = lampsAt(at, normalize(vec3(nn, -sqrt(max(1.0 - dot(nn, nn), 0.0)))), lz, hang);
          vec3 body = color * lamp.rgb * wall.a * (eg + 0.05) / PI;
          body += (glow.rgb * 0.006 + lamp.rgb * wall.a * 0.01) * smoothstep(-0.045 - sf, 0.0, shape) * smoothstep(-0.55, -0.1, y);
          L = mix(L, body, m);
        }
      }
    }
    float tl = lz / r.z;
    if (tl < t) { // the lamps themselves: a small dark shade, the bulb under it
      vec2 q = vec2((fract((x0 + r.x * tl) / CORD) - 0.5) * CORD, y0 + r.y * tl - hang);
      float sl = px * tl + 0.004, ld = length(q);
      float shade = min(max(abs(q.x) - mix(0.13, 0.05, smoothstep(0.02, 0.16, q.y)), abs(q.y - 0.09) - 0.07), max(abs(q.x) - 0.006, 0.1 - q.y));
      L = mix(L, vec3(0.05, 0.04, 0.03) * wall.a, 0.9 * (1.0 - smoothstep(-sl, sl, shade)));
      L += lamp.rgb * ((1.0 - smoothstep(0.045, 0.045 + sl * 1.5, ld)) * 0.045 + 0.00012 / (0.004 + ld * ld)) * min(1.0, wall.a * 20.0);
    }
  }
  return L;
}

#ifndef MIRROR
/** What a window shows of the signs outside: each is a plane with a small picture on it, met by the mirrored ray. */
vec3 mirrored(vec3 w, vec3 dir, vec3 n) {
  vec3 right = vec3(n.z, 0.0, -n.x);
  float s = dot(w, right);
  // No pane hangs quite straight, and none is quite flat.
  vec2 lean = (hash22(vec2(vTint.z, 5.0)) - 0.5) * 0.011 + 0.0016 * vec2(sin(s * 2.3 + w.y * 1.1 + vTint.z), sin(w.y * 2.9 + s * 0.7 + vTint.z * 2.0));
  vec3 r = reflect(dir, normalize(n + right * lean.x + vec3(0.0, lean.y, 0.0))), sum = vec3(0.0);
  for (int k = 0; k < 4; k++) {
    if (vShine[k] <= 0.0) continue;
    int i = int(vSeen[k] + 0.5);
    vec4 o = texelFetch(tPictures, ivec2(0, i), 0), a = texelFetch(tPictures, ivec2(1, i), 0), b = texelFetch(tPictures, ivec2(2, i), 0);
    vec3 face = cross(a.xyz, b.xyz);
    float t = dot(o.xyz - w, face) / min(dot(r, face), -1e-4);
    vec3 p = w + r * t - o.xyz;
    vec2 q = vec2(dot(p, a.xyz) / dot(a.xyz, a.xyz), dot(p, b.xyz) / dot(b.xyz, b.xyz));
    if (t < 0.0 || q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0) continue;
    vec4 box = texelFetch(tPictures, ivec2(3, i), 0);
    sum += patchAt(mix(box.xy, box.zw, q), clamp(log2(uPixel * (distance(uCam, w) + t) / 0.08), 0.0, 1.5)) * a.w * vShine[k];
  }
  return sum;
}
#endif

void main() {
  if (vW.y < uClipY) discard;
  vec3 to = uCam - vW;
  float d = length(to), px = d * uPixel;
  int kind = int(vKind + 0.5);
  float lod = log2(max(px / 0.025, 1.0));
  vec3 L = vec3(0.0);
  float cap = uGlass.y, hue = 0.3, least = 0.6;
#ifdef MIRROR
  // Rough asphalt draws every reflection out towards the eye.
  vec2 a = vExtra.xy, b = vExtra.zw, span = b - a;
  float grain = vnoise(vW.xz * 9.0) * 0.6 + vnoise(vW.xz * 31.0) * 0.4;
  float puddle = smoothstep(0.35, 0.62, fbm(vW.xz * 0.45));
  float rough = mix(1.0, 0.25, puddle);
  vec2 one = vec2(1.0) / vec2(textureSize(tGlow, 0));
  float sum = 0.0;
  for (int i = -5; i <= 5; i++) {
    float k = float(i) / 5.0;
    vec2 uv = vUv + vec2((grain - 0.5) * 2.2, k * 15.0 + (grain - 0.5) * 4.0) * rough * one;
    float g = exp(-k * k * 2.6);
    vec2 in_ = step(a, uv) * step(uv, b);
    L += patchAt(uv, 0.0) * g * in_.x * in_.y;
    sum += g;
  }
  L *= vTint / sum * mix(0.32, 0.75, puddle);
  hue = 0.6;
#else
  if (kind == 0) { L = patchAt(vUv, min(lod, 2.0)) * vTint * 0.6; cap *= 2.0; hue = 0.15; } // old paint, dusty and faded
  else if (kind == 1) {
    L = patchAt(vUv, 0.0) * vTint;
    float near = 1.0 - smoothstep(20.0, 70.0, d);
    if (vExtra.z > 0.5 && near > 0.0) { // the joints of the brickwork, which the light picks out
      vec2 br = vec2(dot(vW, vec3(vN.z, 0.0, -vN.x)), vW.y) / vec2(0.215, 0.075);
      br.x += 0.5 * mod(floor(br.y), 2.0);
      vec2 f = fract(br);
      L *= 1.0 + near * (0.3 * (hash12(floor(br)) - 0.5) + 0.25 * max(smoothstep(0.94, 0.98, f.x), smoothstep(0.86, 0.94, f.y)) - 0.05);
    }
    hue = 0.7;
    least = 0.35;
  } else if (kind == 2) {
    vec3 ground = mix(vec3(0.125, 0.1, 0.085), vec3(0.7), uSnow * 0.8) * mix(1.0, 0.6, uWet);
    L = patchAt(vUv, 0.0) * vTint * ground / PI * (0.91 + 0.18 * vnoise(vW.xz * 3.1));
    hue = 0.7;
    least = 0.35;
  } else if (kind == 3) {
    vec3 dir = -to / d, n = normalize(vN);
    // Both faces of the glass mirror; what they send back is missing from the room behind.
    float c = saturate(dot(-dir, n)), once = 0.04 + 0.96 * pow(max(1.0 - c, 0.0), 5.0), back = 2.0 * once / (1.0 + once);
    if (vOn > 0.0) L = room(vW, dir, n, uPixel) * vOn * mix(0.93 * (1.0 - back), 1.0, vExtra.x);
    L += mirrored(vW, dir, n) * back * 2.2;
    cap *= 2.5;
    hue = 0.55;
  } else if (kind == 4) { L = vTint; cap *= 2.5; hue = 0.55; }
  else { // from afar nobody's eye is set for the signs: they burn out, and the lens spreads what is left of their colour
    L = patchAt(vUv, 0.0) * vTint;
    cap *= mix(4.0, 30.0, smoothstep(160.0, 420.0, d));
    hue = 0.45;
  }
#endif
  if (kind != 3) L *= vOn; // a window has it already: the unlit ones mirror too
  float air = layerDepth(uCam.y, vW.y, uHaze.y, d) * uHaze.x + layerDepth(uCam.y - uFog.x, vW.y - uFog.x, uHaze.w, d) * uHaze.z;
  vec3 e = seen(L * uExposure, cap, hue, least) * exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * d + air));
  outColor = vec4(e * mix(1.0, mix(0.03, 1.6, uBelong), uLens.a), 0.0);
}
