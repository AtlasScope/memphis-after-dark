// A bar of steel as src/workers/bridges.decode.ts lays it out: three texels of whole numbers.
uniform highp usampler2D tBars;
const int BOX = 0, OPEN = 1, ROUND = 2, IBEAM = 3, BARS = 4, SCREEN = 5;
const int PLAIN = 0, RIVETED = 1, LATTICE = 2, ZIGZAG = 3, OVALS = 4, BATTENS = 5, NONE = 6, WEB = 7, SLOT = 8, PICKETS = 9, MESH = 10, TIES = 11, GRATE = 12, RIBS = 13, LEDS = 14, EDGES = 15, DIAMONDS = 16, BOLTED = 17, POSTS = 18, WELDED = 19, BOLTS = 20, GRATING = 21, TIMBER = 22, STRIPS = 23, GROOVE = 24;
// What the light shows reach
const int DARK = 0, ARCH = 1, NORTH = 2, INNER = 3, STRIP = 4, ROPE = 5, FENCE = 6;

struct Bar {
  vec3 p0, p1;  // ends, world metres
  vec3 a, n, b; // unit vectors: along the bar, across its width, across its depth (never pointing down)
  float len, w, d, period, seed;
  float open;   // how much of the sky reaches it
  int shape, group, paint, channel;
  bool below;   // a closed deck lies on it
  ivec3 pat;    // on the faces across n, on the upper side, on the lower side
  vec4 show;    // place of both ends in the light show
  vec2 lamp;    // light of the roadway lamps at both ends, klx
};

Bar barOf(uint id) {
  ivec2 t = ivec2(int(id & 511u) * 3, int(id >> 9));
  uvec4 A = texelFetch(tBars, t, 0), B = texelFetch(tBars, t + ivec2(1, 0), 0), C = texelFetch(tBars, t + ivec2(2, 0), 0);
  Bar r;
  r.p0 = uintBitsToFloat(A.xyz);
  r.p1 = uintBitsToFloat(B.xyz);
  r.w = float(A.w & 65535u) * 0.001;
  r.d = float(A.w >> 16) * 0.001;
  vec2 e = vec2(float(int(B.w << 16) >> 16), float(int(B.w) >> 16)) / 32767.0;
  vec3 n = vec3(e.x, 1.0 - abs(e.x) - abs(e.y), e.y);
  float s = max(-n.y, 0.0);
  n.x += n.x >= 0.0 ? -s : s;
  n.z += n.z >= 0.0 ? -s : s;
  vec3 along = r.p1 - r.p0;
  r.len = max(length(along), 1e-3);
  r.a = along / r.len;
  r.n = normalize(n);
  r.b = cross(r.a, r.n);
  if (r.b.y < 0.0) r.b = -r.b;
  r.shape = int(C.x & 7u);
  r.below = (C.x & 8u) != 0u;
  r.group = int((C.x >> 4) & 7u);
  r.paint = int((C.x >> 8) & 255u);
  r.open = float((C.x >> 16) & 31u) / 31.0;
  r.channel = int((C.x >> 21) & 7u);
  r.seed = float(C.x >> 24) / 251.0;
  r.pat = ivec3(int(C.y & 255u), int((C.y >> 8) & 255u), int((C.y >> 16) & 255u));
  r.period = float(C.y >> 24) * 0.02;
  r.show = vec4(float(C.z & 65535u) / 65535.0, float(C.w & 255u) / 255.0, float(C.z >> 16) / 65535.0, float((C.w >> 8) & 255u) / 255.0);
  vec2 l = vec2(float((C.w >> 16) & 255u), float(C.w >> 24)) / 255.0;
  r.lamp = l * l * 0.06;
  return r;
}

/** Share of a face that is steel once its pattern can no longer be told apart. h is half its width. */
float meanCover(int pat, float h, float period) {
  float edge = min(0.09, 0.3 * h) / h;
  if (pat == LATTICE) return mix(0.24, 1.0, edge);
  if (pat == ZIGZAG) return mix(0.16, 1.0, edge);
  if (pat == OVALS) { vec2 o = oval(h, period); return 1.0 - (4.0 * o.x - 0.86 * o.y) * o.y / (2.0 * h * period); }
  if (pat == BATTENS) return 0.42;
  if (pat == NONE) return 0.0;
  if (pat == SLOT) return 1.0 - 0.13 / (2.0 * h);
  if (pat == GROOVE) return 1.0 - 0.33 / (2.0 * h);
  if (pat == STRIPS) return 1.0 - 0.38 / (2.0 * h);
  if (pat == PICKETS) return 0.24;
  if (pat == MESH) return 0.22;
  if (pat == TIES) return 0.58;
  if (pat == GRATE) return 0.6;
  if (pat == EDGES) return min(0.14 / (2.0 * h), 1.0);
  if (pat == DIAMONDS) return 0.36;
  if (pat == POSTS) return 0.07;
  if (pat == GRATING) return 0.3;
  return 1.0;
}
