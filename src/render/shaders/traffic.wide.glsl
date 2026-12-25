// Finds a vehicle of the wide city from its course: a short list of times and places along a strand of lanes. The same as
// src/world/traffic/glide.ts and Wide.ts do for the vehicles near the camera.
uniform highp usampler2D tPick, tRows, tNodes;
uniform highp sampler2D tPath, tStrand, tKinds;
uniform float uNow;  // seconds since the window began
uniform float uNear; // metres from the camera within which vehicles have bodies and are drawn elsewhere

const float PULL = 1.7, HOLD = 2.0;

uint nodeAt(int i) { return texelFetch(tNodes, ivec2((i >> 2) & 1023, i >> 12), 0)[i & 3]; }

/** Row of this instance. The list holds up to sixteen neighbours in one entry; -1 where there are fewer. */
int picked() {
  uint e = texelFetch(tPick, ivec2((gl_InstanceID >> 4) & 255, gl_InstanceID >> 12), 0).r;
  int k = gl_InstanceID & 15;
  return k > int(e >> 24) ? -1 : int(e & 0xffffffu) + k;
}

float glide(float t, float time, float far, bool a, bool b) {
  float k = (a ? 0.5 / PULL : 0.0) + (b ? 0.5 / HOLD : 0.0);
  if (k == 0.0) return far * t / max(time, 1e-3);
  float root = time * time - 4.0 * k * far;
  if (root < 0.0) {
    float x = t / max(time, 1e-3);
    return a && b ? far * x * x * (3.0 - 2.0 * x) : a ? far * x * x : far * x * (2.0 - x);
  }
  float v = (time - sqrt(root)) / (2.0 * k), up = a ? v / PULL : 0.0, left = time - t;
  if (t < up) return 0.5 * PULL * t * t;
  if (b && left < v / HOLD) return far - 0.5 * HOLD * left * left;
  return 0.5 * v * up + v * (t - up);
}

struct Mover {
  vec3 at;      // its middle, on the road
  vec3 ahead;   // the way the road runs, unit
  float shown;  // 0 where there is no such vehicle
  bool slows;
  int kind, trailer;
  float seed;
};

/** Vehicle `row` at second t of the window. */
Mover find(int row, float t) {
  Mover m;
  m.shown = 0.0; m.at = vec3(0.0); m.ahead = vec3(0.0, 0.0, -1.0); m.slows = false; m.kind = 0; m.trailer = 0; m.seed = 0.0;
  uvec4 r = texelFetch(tRows, ivec2(row & 1023, row >> 10), 0);
  int strand = int(r.x & 65535u), n = int((r.x >> 16) & 31u), first = int(r.y);
  m.kind = int((r.x >> 21) & 31u);
  m.trailer = int((r.x >> 26) & 31u);
  m.seed = float(r.z >> 16) / 65536.0;
  float T = (t + 200.0) * 8.0;
  uint a = nodeAt(first), b = a;
  for (int k = 1; k <= n; k++) {
    b = nodeAt(first + k);
    if (float(b & 8191u) >= T || k == n) break;
    a = b;
  }
  float t0 = float(a & 8191u), t1 = float(b & 8191u);
  if (T < t0 || T > t1) return m;
  float s0 = float((a >> 13) & 131071u) * 0.5, s1 = float((b >> 13) & 131071u) * 0.5;
  bool from = (a >> 30) == 1u, to = (b >> 30) == 1u;
  float s = s0 + glide((T - t0) * 0.125, (t1 - t0) * 0.125, s1 - s0, from, to);
  m.slows = to && (s1 - s < 45.0);
  vec4 line = texelFetch(tStrand, ivec2(strand & 255, strand >> 8), 0);
  float x = clamp((s - 0.5 * texelFetch(tKinds, ivec2(0, m.kind), 0).x) / line.y, 0.0, line.z - 1.001);
  int i = int(line.x) + int(x);
  vec4 p = texelFetch(tPath, ivec2(i & 2047, i >> 11), 0), q = texelFetch(tPath, ivec2((i + 1) & 2047, (i + 1) >> 11), 0);
  vec4 o = mix(p, q, fract(x));
  m.at = o.xyz;
  m.ahead = normalize(q.xyz - p.xyz);
  m.shown = smoothstep(0.0, 0.02, o.w - float(r.z & 65535u) / 65536.0);
  return m;
}
