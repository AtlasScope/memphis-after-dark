// Vehicles seen near enough to have a body: paint under a clear coat, dust where the road throws it, windows with a cabin
// behind them, and lamps. Material and program numbers are those of pipeline/mesh_format.py.
#define MIRROR_FLOOR 1.0 // `surroundings` below knows better what a car mirrors
#include <mad_surface>
in vec3 vWorld;
in vec3 vNormal;
in vec4 vColor;
in vec3 vLocal;
in float vShine;
flat in ivec4 vWhat;
flat in vec4 vCar;
flat in vec4 vEye;
flat in vec4 vRoom;
flat in vec4 vMore;
#ifdef SIGNS
uniform sampler2D tSigns; // lines of the bus route signs, one row each
#endif
out vec4 outColor;

const int HORSE = 22; // number of the carriage, whose `vMore.y` is the gait of its horse
const int LIT = 1, BRAKE = 2, LEFT = 4, RIGHT = 8, ALARM = 16, DRIVER = 32, CABIN = 64, DAY = 128;

float on(int program) {
  int state = vWhat.w;
  bool lamps = (state & LIT) != 0;
  if (program == 4) return lamps ? 1.0 : 0.0;
  if (program == 5) return (state & BRAKE) != 0 ? 1.0 : lamps ? 0.12 : 0.0;
  if (program == 6) return lamps ? 1.0 : (state & DAY) != 0 ? 0.1 : 0.0;
  float blink = step(0.5, fract(uTime * 1.42 + vCar.a * 7.0));
  if (program == 7) return (state & LEFT) != 0 ? blink : 0.0;
  if (program == 8) return (state & RIGHT) != 0 ? blink : 0.0;
  return 1.0;
}

/** Light that comes through a window: the opposite panes with the day in them, and dark against it seats, a driver, a guest. */
vec3 cabin(vec3 p, vec3 d, float tint) {
  float half_ = vMore.x, sill = vRoom.z, top = vRoom.w, low = sill - 0.62;
  p = clamp(p, vec3(-half_, low, vRoom.x), vec3(half_, top, vRoom.y));
  vec3 far = mix(vec3(-half_, low, vRoom.x), vec3(half_, top, vRoom.y), step(0.0, d));
  vec3 way = abs(far - p) / max(abs(d), 1e-4);
  float t = min(way.x, min(way.y, way.z));
  vec3 hit = p + d * t;
  vec3 up = skyIrradiance(vec3(0.0, 1.0, 0.0));
  vec3 room = up * 0.055; // what falls on seats and people through the panes
  if ((vWhat.w & CABIN) != 0) room += vec3(1.0, 0.97, 0.9) * 0.16 * uExposure;
  vec3 seen = room * 0.045 / PI;
  bool roof = t == way.y && d.y > 0.0;
  if (roof) seen = room * 0.3 / PI;
  else if (t != way.y && hit.y > sill + 0.03 && hit.y < top - 0.05) {
    // Through the other side. Pillars every now and then.
    float post = t == way.x ? abs(fract((hit.z - vRoom.x) / 0.95 + 0.12) - 0.5) : 0.0;
    vec3 out_ = envRadiance(normalize(vec3(d.x, max(d.y, 0.03), d.z)), 0.45) * (d.y > 0.0 ? 1.0 : 0.45);
    seen = mix(out_ * tint, room * 0.05 / PI, smoothstep(0.43, 0.46, post));
  }
  // Seat backs stand every 85 cm behind the driver's
  float first = vRoom.x + min(1.36, 0.52 * (vRoom.y - vRoom.x));
  float gone = t;
  for (int k = 0; k < 3; k++) {
    float at = first + 0.85 * float(k);
    if (at > vRoom.y - 0.1) break;
    float s = (at - p.z) / (abs(d.z) < 1e-4 ? 1e-4 : d.z);
    if (s < 0.0 || s > gone) continue;
    vec2 q = p.xy + d.xy * s;
    float side = abs(abs(q.x) - 0.47 * half_);
    bool back = side < 0.25 && q.y < top - 0.36 - 0.5 * side * side;
    bool rest = side < 0.125 && q.y < top - 0.19 && q.y > top - 0.42;
    if (back || rest) { gone = s; seen = room * mix(0.03, 0.12, fract(vCar.a * 13.7)) / PI; }
  }
  if ((vWhat.w & DRIVER) != 0) {
    for (int k = 0; k < 2; k++) {
      if (k == 1 && fract(vCar.a * 31.7) > 0.32) break; // most people drive alone
      vec3 head = vec3((k == 0 ? -0.47 : 0.47) * half_, top - 0.235 - 0.05 * fract(vCar.a * 57.0), first - 0.2) - p;
      float s = dot(head, d);
      vec3 miss = head - d * s, body = head - vec3(0.0, 0.33, 0.0);
      float b = dot(body, d);
      vec3 off = body - d * b;
      if (s > 0.0 && s < gone && dot(miss, miss) < 0.0115) { gone = s; seen = room * 0.16 / PI; }
      else if (b > 0.0 && b < gone && dot(off / vec3(0.23, 0.2, 0.15), off / vec3(0.23, 0.2, 0.15)) < 1.0) { gone = b; seen = room * mix(0.04, 0.3, fract(vCar.a * 91.0)) / PI; }
    }
  }
  return seen;
}

/** What paint and glass mirror: the sky, a ragged line of roofs and trees before it, the road, and at night the lamps overhead. */
vec3 surroundings(vec3 R, vec3 w) {
  vec3 lm = lightMapAt(w.xz);
  vec3 sun = uKeyColor * uExposure * uCloudShadow;
  vec3 lamps = lm.r * uLampLevel * uLampColor * uExposure;
  vec2 flat_ = normalize(R.xz + vec2(1e-5));
  float line = mix(0.62, 0.05, lm.b) * (0.3 + 1.4 * fbm(flat_ * 2.6 + w.xz * 0.021));
  vec3 walls = (skyIrradiance(vec3(-flat_.x, 0.0, -flat_.y)) * lm.b + sun * max(-dot(flat_, uKeyDir.xz), 0.0) + lamps * 0.45) * 0.2 / PI;
  vec3 road = (skyIrradiance(vec3(0.0, 1.0, 0.0)) * lm.b + sun * max(uKeyDir.y, 0.0) + lamps) * mix(vec3(0.085), vec3(0.6), uSnow * 0.7) / PI;
  // Straight below lies the shade of the car itself
  road *= mix(0.3, 1.0, smoothstep(-0.95, -0.25, R.y));
  vec3 seen = mix(road, mix(walls, envRadiance(R, 0.04), smoothstep(line - 0.04, line + 0.05, R.y)), smoothstep(-0.02, 0.02, R.y));
  if (uLampLevel > 0.0 && R.y > 0.06 && lm.r > 0.0) {
    // Lamps stand every forty metres or so; their images slide over the roof as the car drives under them
    float up = (8.6 - vLocal.y) / R.y;
    vec2 p = (w.xz + R.xz * up) / 38.0, cell = floor(p);
    vec2 off = (p - cell - 0.5 - 0.5 * (vec2(hash12(cell), hash12(cell + 17.3)) - 0.5)) * 38.0;
    float size = 0.35 + 0.035 * up;
    seen += uLampColor * uLampLevel * saturate(lm.r * 2.0) * 60.0 / (size * size) * exp(-dot(off, off) / (size * size)) * smoothstep(line - 0.1, line, R.y) * uExposure;
  }
  return seen;
}

void main() {
  if (vEye.w < 1.0 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= vEye.w) discard;
  vec3 w = vWorld;
  float dist = length(uCam - w), near = 1.0 - smoothstep(25.0, 110.0, dist);
  int mat = vWhat.x;
  Surface s;
  s.albedo = srgbToLinear(vColor.rgb);
  s.normal = normalize(gl_FrontFacing ? vNormal : -vNormal);
  s.rough = 0.85; s.metal = 0.0; s.ao = vColor.a; s.translucency = 0.0; s.height = max(vLocal.y, 0.0); s.emissive = vec3(0.0);
  vec3 V = normalize(uCam - w);
  float nv = saturate(dot(s.normal, V));

  // Dust and road film: more of it low down and behind the wheels, some owners wash more often than others
  float care = fract(vCar.a * 17.31), low = 1.0 - smoothstep(0.15, 0.95, vLocal.y);
  float film = (0.05 + 0.4 * care * care) * (0.25 + 0.75 * low) * (1.0 - uWet * 0.7);
  film *= mix(1.0, 0.55 + 0.9 * fbm(vLocal.zy * vec2(1.7, 3.1) + vCar.a * 40.0), near);

  if (mat == 5 || mat == 1) {
    if (mat == 5) s.albedo = vCar.rgb;
    // Flakes in the paint shine towards the light and go dark at the edges
    s.albedo *= mix(0.78, 1.16, nv * nv);
    s.rough = mix(0.13, 0.3, smoothstep(20.0, 220.0, dist)) + film * 0.5;
    s.albedo = mix(s.albedo, vec3(0.19, 0.165, 0.135), film * 0.75);
  } else if (mat == 2) { s.metal = 1.0; s.rough = 0.28 + film * 0.5; s.albedo = mix(s.albedo, vec3(0.2), film * 0.6); }
  else if (mat == 3) {
    s.rough = 0.045;
    float tint = 0.62;
    vec3 seen = vec3(0.0);
    if (vRoom.y > vRoom.x) {
      // Panes behind the driver are darker on everything that is not a sedan
      bool rear = vLocal.z > vRoom.x + 1.55;
      tint = rear && vRoom.w > 1.5 ? 0.16 : 0.62;
      vec3 d = normalize(vLocal - vEye.xyz);
      seen = near > 0.0 ? cabin(vLocal, d, tint) * tint : vec3(0.0);
      vec3 plain = skyIrradiance(vec3(0.0, 1.0, 0.0)) * 0.018 * tint;
      if ((vWhat.w & CABIN) != 0) plain += vec3(1.0, 0.97, 0.9) * 0.02 * uExposure;
      seen = mix(plain, seen, near) * (1.0 - pow(1.0 - nv, 5.0)) * (1.0 - film);
    }
    s.albedo = vec3(0.19, 0.165, 0.135) * film * 0.25;
    s.emissive = seen / max(uExposure, 1e-9);
  } else if (mat == 6) { s.rough = 0.93; s.albedo = mix(s.albedo, vec3(0.1, 0.09, 0.075), film); }
  else if (mat == 4) s.rough = 0.12;
  else s.albedo = mix(s.albedo, vec3(0.19, 0.165, 0.135), film * 0.7);

  if (uWet > 0.0 && s.normal.y > 0.3 && mat != 3) { s.albedo *= mix(1.0, 0.8, uWet); s.rough = mix(s.rough, 0.08, uWet * 0.8); }
  // Whoever drives has swept the snow off the glass, a parked car keeps it
  bool parked = (vWhat.w & DRIVER) == 0;
  if (uSnow > 0.0) {
    float lies = uSnow * smoothstep(0.35, 0.75, s.normal.y) * (parked ? 1.0 : mat == 3 ? 0.0 : 0.45);
    s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), lies);
    s.rough = mix(s.rough, 0.9, lies);
    s.emissive *= 1.0 - lies;
  }
  if (vShine > 0.0 || mat == 4) {
    vec3 c = srgbToLinear(vColor.rgb);
    s.albedo = c * 0.35;
#ifdef SIGNS
    if (vWhat.z == 20) {
      // The sign over the windscreen: amber dots spell the route
      vec2 uv = vec2(0.5 + vLocal.x / 1.72 * (vLocal.z < 0.0 ? -1.0 : 1.0), (vLocal.y - 2.72) / 0.24 + 0.5);
      float dots = texture(tSigns, vec2(uv.x, (vMore.z + 0.08 + 0.84 * saturate(1.0 - uv.y)) / float(textureSize(tSigns, 0).y / 16))).r;
      s.albedo = vec3(0.01);
      s.emissive += vec3(1.0, 0.42, 0.03) * dots * vShine;
    } else
#endif
    if (vWhat.z == 21) {
      // Red and blue take turns on a car that is called out, and stay dark otherwise
      if ((vWhat.w & ALARM) != 0) {
        float beat = fract(uTime * 1.6 + vCar.a);
        bool left = vLocal.x < 0.0;
        float flash = step(0.5, fract(beat * 6.0)) * step(left ? 0.0 : 0.5, beat) * (1.0 - step(left ? 0.5 : 1.0, beat));
        s.emissive += c / max(luma(c), 0.02) * vShine * flash;
      }
    } else s.emissive += c / max(luma(c), 0.02) * vShine * on(vWhat.y);
  }
  if (near > 0.0 && mat != 6) {
    vec3 R = reflect(-V, s.normal);
    vec3 there = surroundings(R, w), blurred = envRadiance(R, s.rough) * saturate(1.0 + R.y * 1.4);
    s.emissive += envBRDF(mix(vec3(0.04), s.albedo, s.metal), s.rough, max(nv, 1e-3)) * (mix(there, blurred, smoothstep(0.2, 0.6, s.rough)) - blurred) * near / max(uExposure, 1e-9);
  }
  // Lamps of whoever stands right behind
  if (vMore.y > 0.0 && vMore.w != float(HORSE) && s.normal.z > 0.0) s.emissive += s.albedo / PI * vMore.y * s.normal.z * smoothstep(-1.0, 0.0, vLocal.z) * exp(-1.6 * max(vLocal.y - 0.8, 0.0));
  outColor = vec4(shadeSurface(s, w), 1.0);
}
