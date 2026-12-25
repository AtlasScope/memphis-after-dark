// bird.fly.glsl goes before this. A bird far away: twenty corners, never thinner than a pixel. What it is drawn too wide it
// gives back in transparency, so that a skein fades into the sky like a thread instead of breaking up into sparks.
in vec2 aBird; // row of its flock, its number in it
uniform float uPixel, uClipY;
uniform vec3 uKeyDir, uKeyColor;
out vec3 vOver, vUnder;
out float vSeen;
// Corners: 0 bill, 1-4 round the body, 5 its end, 6-7 tail, then for each wing front and rear at shoulder, wrist and tip
vec3 light(vec3 n, vec3 world, vec3 sun, vec3 below) {
  float d = dot(n, uKeyDir);
  // Feathers let some of the light through
  return sun * (max(d, 0.0) + 0.22 * max(-d, 0.0)) + skyIrradiance(n) + below * (0.55 - 0.45 * n.y);
}
void main() {
  Flock f = flockAt(aBird.x);
  Kind k = kindAt(f.kind);
  float i = aBird.y;
  bool mirrored = uClipY > -1000.0;
  Pose o = poseOf(f, k, i);
  float d = distance(o.p, uCam), px = uPixel * d;
  bool gone = gGone || f.fade <= 0.0 || (!mirrored && i < f.near && distance(o.p, uEye) <= nearLimit(k, f, uPixel));
  // Too small for the picture: wider, and paler for it. Not quite as pale as it should be: the eye finds a dark point in the
  // sky long before it fills a pixel.
  float wide = max(1.0, 1.6 * px / (2.0 * k.half_)), thick = max(1.0, 0.9 * px / (0.8 * k.chord.y * wide)), seen = f.fade * pow(thick * wide * wide, f.style == 4 ? -0.42 : -0.66); // a cloud of them most of all
  if (seen < 0.02) gone = true;
  if (gone) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }

  int id = int(position.x + 0.5);
  vec3 p, n = vec3(0.0, 1.0, 0.0), over, under;
  int row = f.kind;
  #define TINT(c) texelFetch(tKinds, ivec2(8 + (c), row), 0).rgb
  if (id < 6) {
    float a = float(id - 1) * 1.5707963;
    vec2 c = id == 0 || id == 5 ? vec2(0.0) : vec2(sin(a), cos(a));
    p = vec3(c.x * k.wide * thick, c.y * k.tall * thick, id == 0 ? k.nose : id == 5 ? k.end : 0.12 * k.end);
    if (id == 0) p.y += 0.02 * k.half_;
    n = id == 0 || id == 5 ? vec3(0.0, 0.5, 0.0) : vec3(c, 0.0);
    over = under = id == 0 ? TINT(2) : id == 1 ? TINT(0) : id == 3 ? TINT(1) : mix(TINT(0), TINT(1), 0.5);
    if (gRest > 0.0) {
      // Upright, the head above the breast
      float h = id == 0 ? k.head : id == 5 ? 0.42 * k.head : (0.55 + 0.05 * c.y) * k.head;
      p = mix(p, vec3(p.x, h, id == 0 ? -0.16 * k.head : id == 5 ? 0.2 * k.head : 0.0), gRest);
    }
  } else if (id < 8) {
    float s = id == 6 ? -1.0 : 1.0;
    p = vec3(s * max(k.fan, 0.4 * k.wide) * thick, 0.0, k.end + max(k.tail, k.trail));
    p = mix(p, vec3(0.3 * p.x, 0.34 * k.head, 0.3 * k.head), gRest);
    over = under = TINT(7);
  } else {
    int c = id - 8, side = c / 6;
    c -= side * 6;
    float rear = float(c & 1), z;
    int at = c >> 1;
    float x = at == 0 ? 0.0 : at == 1 ? k.wrist : at == 2 ? 1.0 : 1.0, front = at == 0 ? k.lead.x : at == 1 ? k.lead.y : k.lead.z, deep = at == 0 ? k.chord.x : at == 1 ? k.chord.y : k.chord.z * mix(0.12, 0.75, k.blunt);
    if (at == 2) { x = mix(1.0, 0.93, rear * (1.0 - k.blunt)); front += (1.0 - rear) * 0.0; }
    z = front + (rear - 0.5) * (thick - 1.0) * deep + rear * deep;
    p = vec3((side == 0 ? 1.0 : -1.0) * (k.at + x * k.half_), 0.0, z);
    p = beatWing(p, n, k, o);
    // At rest the wings are folded away against the body
    p = mix(p, vec3(p.x > 0.0 ? k.wide : -k.wide, 0.5 * k.head, 0.3 * p.z), gRest);
    over = at == 0 || at == 1 ? TINT(3) : TINT(4);
    under = at == 0 || at == 1 ? TINT(5) : TINT(6);
  }
  vec3 w = o.p + inWorld(o, p) * wide, normal = normalize(inWorld(o, n));
  vec3 sun = uKeyColor * cloudShadeAt(w.xz) * uExposure;
  vec3 below = cityGlowAt(w.xz) * uExposure * 3.4;
  if (w.y < 160.0) below += lampLight(lightAround(w.xz)) * uExposure * 0.16 * exp(-max(w.y - uWaterLevel - 6.0, 0.0) / 60.0);
  vOver = applyAtmosphere(over / PI * light(normal, w, sun, below), w);
  vUnder = applyAtmosphere(under / PI * light(id < 6 ? normal : -normal, w, sun, below), w);
  vSeen = seen;
  gl_Position = w.y < uClipY ? vec4(2.0, 2.0, 2.0, 1.0) : toClip(w);
}
