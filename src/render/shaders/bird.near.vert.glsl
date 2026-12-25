// bird.fly.glsl goes before this. A bird close by: corners from tForms, bent by the beat, shaded like everything else.
in vec2 aBird;                    // row of its flock, its number in it
uniform highp sampler2D tForms;   // for each kind six rows: place and part, normal and share of the span, flying and at rest; colour from above and from below
uniform float uPixel, uClipY;
out vec3 vWorld, vNormal;
out vec3 vOver, vUnder;
out vec4 vFeather;                // share of the span, across the feather, metres above the ground, how thin it is
flat out vec4 vBird;              // seed, part, share shown, metres its wings span
const int BODY = 190, ARM = 48, BLADE = 56, TAIL = 398;
void main() {
  Flock f = flockAt(aBird.x);
  Kind kind = kindAt(f.kind);
  float i = aBird.y;
  int id = gl_VertexID, row = f.kind * 6;
  vec4 a = texelFetch(tForms, ivec2(id, row), 0), n = texelFetch(tForms, ivec2(id, row + 1), 0);
  int part = int(a.w + 0.5);
  Pose o = poseOf(f, kind, i);
  bool gone = gGone || f.fade <= 0.0 || distance(o.p, uEye) > nearLimit(kind, f, uPixel);
  vec3 p = a.xyz, normal = n.xyz;
  if (part == 1 || part == 2) p = beatWing(p, normal, kind, o);
  if (gRest > 0.0) {
    vec4 b = texelFetch(tForms, ivec2(id, row + 2), 0), m = texelFetch(tForms, ivec2(id, row + 3), 0);
    float lift = kind.stand > 0.0 ? kind.stand : 0.0;
    // Afloat it lies as deep as it does; its feet are under water then
    if (f.style == 8) { b.y -= lift; if (part == 4) b.y = min(b.y, 0.0); }
    p = mix(p + vec3(0.0, lift, 0.0) * gRest, b.xyz, gRest);
    normal = normalize(mix(normal, m.xyz, gRest));
  }
  // Drawn once more under it as its own shadow on the ground
  if (part == 6) gone = gone || gRest < 0.99 || f.style == 8;
  vec3 w = o.p + inWorld(o, p);
  vWorld = w;
  vNormal = normalize(inWorld(o, normal));
  float own = 1.0 + kind.vary * (hash12(vec2(i, f.seed)) - 0.6);
  vOver = texelFetch(tForms, ivec2(id, row + 4), 0).rgb * own;
  vUnder = texelFetch(tForms, ivec2(id, row + 5), 0).rgb * own;
  float across = 0.0;
  if (part == 2) across = float((id - BODY) & 1) * 2.0 - 1.0;
  if (part == 3) across = float((id - TAIL) % 7);
  if (part == 6) across = float(((id - 469) & 1) ^ (((id - 469) >> 1) & 1)) * 2.0 - 1.0;
  vFeather = vec4(part == 6 ? ((id - 469) < 2 ? -1.0 : 1.0) : n.w, across, f.style > 6 ? max(p.y, 0.0) : 40.0, part == 2 || part == 3 ? 1.0 : part == 1 ? 0.35 : 0.0);
  vBird = vec4(hash12(vec2(i, f.seed)), float(part), f.fade, 2.0 * (kind.half_ + kind.at));
  gl_Position = gone ? vec4(2.0, 2.0, 2.0, 1.0) : toClip(w);
}
