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
out vec4 outColor;

vec3 patchAt(vec2 uv, float lod) { vec3 c = textureLod(tGlow, uv, lod).rgb; return c * c * (0.8 + 0.2 * c); }

float boxAt(vec2 p, vec2 a, vec2 b, vec2 soft) {
  vec2 e = smoothstep(a - soft, a + soft, p) * (1.0 - smoothstep(b - soft, b + soft, p));
  return e.x * e.y;
}

/** What one sees through a shop window: a deep room with lamps, shelves and people, kcd/m2. */
vec3 room(vec3 w, vec3 dir, vec3 n, float px) {
  vec3 right = vec3(n.z, 0.0, -n.x);
  float s0 = dot(w, right), y0 = vExtra.w + (vUv.y - vExtra.w);
  vec3 r = vec3(dot(dir, right), dir.y, max(-dot(dir, n), 0.02));
  int k = int(vExtra.y + 0.5);
  vec4 wall = uWallOf[k], lamp = uLampOf[k], glow = uGlowOf[k];
  float deep = 7.5 + 3.0 * hash11(float(k) + 0.5), high = glow.w;
  float tb = deep / r.z, tv = r.y > 0.0 ? (high - y0) / max(r.y, 1e-4) : -y0 / min(r.y, -1e-4);
  tv = max(tv, 0.0);
  float t = min(tb, tv);
  vec3 p = vec3(s0, y0, 0.0) + r * t;
  float soft = px * t + 0.02;
  float far = p.z / deep;
  vec3 E = wall.a * lamp.rgb * (0.55 + 0.45 * exp(-p.z * 0.35));
  E += glow.rgb * far * far;
  vec3 L;
  if (tb < tv) { // the back wall: a bar with bottles, shelves, a stage or pictures
    vec2 q = vec2(p.x, p.y);
    vec3 a = wall.rgb * (0.75 + 0.5 * vnoise(q * vec2(0.8, 0.5)));
    float rows = smoothstep(0.02, 0.06, fract(q.y / 0.42)) * step(0.95, q.y) * step(q.y, 2.45);
    vec2 cell = floor(vec2(q.x / 0.11, q.y / 0.42));
    vec3 h = hash32(cell + 17.0);
    float detail = 1.0 - smoothstep(0.05, 0.16, soft);
    float bottle = rows * step(fract(q.y / 0.42), 0.35 + 0.5 * h.x) * smoothstep(0.08, 0.2, fract(q.x / 0.11)) * (1.0 - smoothstep(0.75, 0.92, fract(q.x / 0.11)));
    a = mix(a, mix(vec3(0.45, 0.24, 0.1), h, 0.55) * 1.3, rows * mix(0.45, bottle, detail));
    L = a * E / PI;
    L += glow.rgb * 0.22 * boxAt(vec2(mod(q.x, 5.2), q.y), vec2(1.1, 0.9), vec2(3.9, 2.5), vec2(0.5 + soft)) * wall.a;
  } else if (r.y > 0.0) L = wall.rgb * 0.45 * E / PI; // ceiling
  else { // floor boards
    float b = 0.8 + 0.2 * smoothstep(0.02, 0.08, fract(p.x / 0.14));
    L = vec3(0.16, 0.1, 0.065) * b * E / PI * (0.4 + 0.9 * (1.0 - far));
  }
  // Nearer things hide what is behind them.
  for (int i = 2; i >= 0; i--) {
    float z = 1.3 + float(i) * 2.1 + 0.6 * hash11(float(i) + vExtra.z * 7.0);
    float tz = z / r.z;
    if (tz > t) continue;
    vec2 q = vec2(s0 + r.x * tz, y0 + r.y * tz);
    float sf = px * tz + 0.015;
    // Lamps on cords
    float c = floor(q.x / 1.9), x = (fract(q.x / 1.9) - 0.5) * 1.9 + 0.3 * (hash12(vec2(c, float(i))) - 0.5);
    float hang = high - 0.95 - 0.35 * hash12(vec2(c, 3.0 + float(i)));
    float ld = length(vec2(x, (q.y - hang) * 1.2));
    float bulb = 1.0 - smoothstep(0.075, 0.075 + sf * 1.6, ld);
    L += lamp.rgb * (bulb * 0.05 + 0.0011 / (0.012 + ld * ld)) * min(1.0, wall.a * 14.0);
    // People, standing about and talking
    float w0 = 0.62, cp = floor(q.x / w0);
    float who = hash12(vec2(cp, float(i) * 5.0 + 1.0));
    if (who < lamp.a * uCrowd) {
      vec3 h = hash32(vec2(cp, float(i) + 31.0));
      float sway = 0.035 * sin(uTime * (0.6 + h.x) + h.y * 6.28);
      vec2 g = vec2((fract(q.x / w0) - 0.5) * w0 - (h.z - 0.5) * 0.2 - sway * smoothstep(0.4, 1.7, q.y), q.y);
      float tall = 1.56 + 0.3 * h.y;
      float head = length((g - vec2(0.0, tall - 0.12)) * vec2(1.25, 1.0)) - 0.115;
      float body = max(abs(g.x) - mix(0.17, 0.235, smoothstep(0.7, 1.25, g.y)) * (1.0 - 0.45 * smoothstep(tall - 0.38, tall - 0.24, g.y)), g.y - tall + 0.24);
      float m = 1.0 - smoothstep(-sf, sf, min(head, body));
      vec3 cloth = mix(vec3(0.05), h * h * 0.35, 0.6);
      L = mix(L, cloth * E / PI * 0.8 + glow.rgb * 0.004, m * 0.96);
    }
  }
  return L;
}

void main() {
  if (vW.y < uClipY) discard;
  vec3 to = uCam - vW;
  float d = length(to), px = d * uPixel;
  int kind = int(vKind + 0.5);
  float lod = log2(max(px / 0.025, 1.0));
  vec3 L = vec3(0.0);
  float cap = uGlass.y, hue = 0.55;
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
  hue = 0.75;
#else
  if (kind == 0) L = patchAt(vUv, min(lod, 2.0)) * vTint;
  else if (kind == 1) {
    L = patchAt(vUv, 0.0) * vTint;
    float near = 1.0 - smoothstep(20.0, 70.0, d);
    if (vExtra.z > 0.5 && near > 0.0) { // the joints of the brickwork, which the light picks out
      vec2 br = vec2(dot(vW, vec3(vN.z, 0.0, -vN.x)), vW.y) / vec2(0.215, 0.075);
      br.x += 0.5 * mod(floor(br.y), 2.0);
      vec2 f = fract(br);
      L *= 1.0 + near * (0.3 * (hash12(floor(br)) - 0.5) + 0.25 * max(smoothstep(0.94, 0.98, f.x), smoothstep(0.86, 0.94, f.y)) - 0.05);
    }
    hue = 0.8;
  } else if (kind == 2) {
    vec3 ground = mix(vec3(0.125, 0.1, 0.085), vec3(0.7), uSnow * 0.8) * mix(1.0, 0.6, uWet);
    L = patchAt(vUv, 0.0) * vTint * ground / PI * (0.82 + 0.36 * vnoise(vW.xz * 3.1));
    hue = 0.8;
  } else if (kind == 3) {
    vec3 dir = -to / d, n = normalize(vN);
    float c = max(dot(-dir, n), 0.0);
    L = room(vW, dir, n, uPixel) * mix(0.86 * (1.0 - pow(1.0 - c, 5.0)), 1.0, vExtra.x);
    cap = 5.0;
  } else if (kind == 4) L = vTint;
  else { L = patchAt(vUv, 0.0) * vTint; hue = 0.7; }
#endif
  L *= vOn;
  float air = layerDepth(uCam.y, vW.y, uHaze.y, d) * uHaze.x + layerDepth(uCam.y - uFog.x, vW.y - uFog.x, uHaze.w, d) * uHaze.z;
  vec3 e = seen(L * uExposure, cap, hue) * exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * d + air));
  outColor = vec4(e * mix(1.0, mix(0.03, 1.6, uBelong), uLens.a), 0.0);
}
