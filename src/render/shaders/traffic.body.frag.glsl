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
flat in float vSpeed;
uniform sampler2D tSigns; // signs of the buses, 144 dots wide and 16 high, one above the other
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
  if ((vWhat.w & CABIN) != 0) room += vec3(1.0, 0.97, 0.9) * 0.036 * uExposure;
  // Pale panels in a bus, dark cloth in a car
  bool bus = vRoom.y - vRoom.x > 5.0;
  vec3 seen = room * (bus ? 0.3 : 0.045) / PI;
  bool roof = t == way.y && d.y > 0.0;
  if (roof) seen = room * 0.3 / PI;
  else if (t != way.y && hit.y > sill + 0.03 && hit.y < top - 0.05) {
    // Through the other side. Pillars every now and then.
    float post = t == way.x ? abs(fract((hit.z - vRoom.x) / 0.95 + 0.12) - 0.5) : 0.0;
    vec3 out_ = envRadiance(normalize(vec3(d.x, max(d.y, 0.03), d.z)), 0.45) * (d.y > 0.0 ? 1.0 : 0.45);
    seen = mix(out_ * tint, room * (bus ? 0.3 : 0.05) / PI, smoothstep(0.43, 0.46, post));
  }
  if (bus) {
    // A bus: seats in pairs on both sides of the aisle, a third of them taken, and the driver in front of all
    float dir = d.z < 0.0 ? -1.0 : 1.0, start = vRoom.x + 0.95, k = (p.z - start) / 0.82;
    k = dir > 0.0 ? ceil(k) : floor(k);
    for (int n = 0; n < 7; n++, k += dir) {
      float at = start + 0.82 * k, s = (at - p.z) * dir / max(abs(d.z), 1e-4);
      if (s > t || k > (vRoom.y - start) / 0.82 - 0.4) break;
      if (k < 0.0 || s < 0.0) continue;
      vec2 q = p.xy + d.xy * s;
      bool drives = k < 0.5;
      float side = drives ? -0.55 : (q.x < 0.0 ? -1.0 : 1.0) * (abs(q.x) < 0.63 * half_ ? 0.45 : 0.81), x = q.x - side * half_, own = fract(sin(k * 12.9898 + side * 78.233 + vCar.a * 43.7) * 43758.5453);
      bool back = abs(x) < 0.215 && q.y < sill + 0.1 - 1.6 * x * x;
      bool guest = drives || own < 0.34;
      vec2 head = vec2(x, q.y - sill - (0.27 + 0.05 * fract(own * 31.0))), body = vec2(x / 0.23, (q.y - sill + 0.03) / 0.2);
      if (guest && dot(head, head) < 0.0106) return room * mix(0.07, 0.3, fract(own * 57.0)) / PI;
      if (guest && dot(body, body) < 1.0 || back) return room * (back && !guest ? vec3(0.03, 0.045, 0.09) : mix(vec3(0.03), vec3(0.24, 0.16, 0.13), fract(own * 91.0))) / PI;
    }
    // Two rows of lamps run along the ceiling
    if (roof) return room * (0.42 + ((vWhat.w & CABIN) != 0 ? 2.6 * (1.0 - smoothstep(0.05, 0.09, abs(abs(hit.x) - 0.5 * half_))) : 0.0)) / PI;
    return hit.y < low + 0.01 ? room * 0.06 / PI : seen + room * 0.006;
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
  // The ground: dark in the shade right beside the car, asphalt, and a few steps away a paler kerb or a dusty shoulder
  float reach = vLocal.y * length(R.xz) / max(-R.y, 0.02);
  vec3 floor_ = mix(vec3(0.075), vec3(0.17, 0.165, 0.155), smoothstep(1.0, 3.4, reach + 1.2 * fbm((w.xz + flat_ * reach) * 0.7)));
  vec3 road = (skyIrradiance(vec3(0.0, 1.0, 0.0)) * lm.b + sun * max(uKeyDir.y, 0.0) * smoothstep(0.5, 1.4, reach) + lamps) * mix(floor_, vec3(0.6), uSnow * 0.7) / PI;
  road *= mix(0.16, 1.0, smoothstep(0.05, 0.8, reach));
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
  float film = (0.03 + 0.36 * care * care * care) * (0.18 + 0.82 * low * low) * (1.0 - uWet * 0.7);
  film *= mix(1.0, 0.55 + 0.9 * fbm(vLocal.zy * vec2(1.7, 3.1) + vCar.a * 40.0), near);

  if (mat == 5 || mat == 1) {
    if (mat == 5) s.albedo = vCar.rgb;
    // Flakes in the paint shine towards the light and go dark at the edges
    s.albedo *= mix(0.78, 1.16, nv * nv);
    s.rough = mix(0.13, 0.3, smoothstep(20.0, 220.0, dist)) + film * 0.5;
    s.albedo = mix(s.albedo, vec3(0.19, 0.165, 0.135), film * 0.75);
    if (vWhat.z >= 1 && vWhat.z <= 8) {
      // Wheels: many are dark today, the arch shades their upper half, and when they spin the spokes run together
      float own = fract(vCar.a * 61.7);
      if (vMore.w < 7.5) s.albedo *= own < 0.26 ? 0.14 : own < 0.5 ? 0.4 : 0.82;
      s.albedo = mix(s.albedo, s.albedo * 0.5 + 0.012, smoothstep(3.0, 9.0, vSpeed));
      s.rough = 0.24 + film * 0.5;
    }
  } else if (mat == 2) { s.metal = 1.0; s.rough = 0.28 + film * 0.5; s.albedo = mix(s.albedo, vec3(0.2), film * 0.6); }
  else if (mat == 3) {
    s.rough = 0.045;
    float tint = 0.62;
    vec3 seen = vec3(0.0);
    if (vRoom.y > vRoom.x) {
      // Panes behind the driver are darker on everything that is not a sedan
      bool rear = vLocal.z > vRoom.x + 1.55;
      tint = rear && vRoom.w > 1.5 ? (vRoom.y - vRoom.x > 5.0 ? 0.4 : 0.16) : 0.62;
      vec3 d = normalize(vLocal - vEye.xyz);
      seen = near > 0.0 ? cabin(vLocal, d, tint) * tint : vec3(0.0);
      vec3 plain = skyIrradiance(vec3(0.0, 1.0, 0.0)) * 0.018 * tint;
      if ((vWhat.w & CABIN) != 0) plain += vec3(1.0, 0.97, 0.9) * 0.0024 * uExposure;
      seen = mix(plain, seen, near) * (1.0 - pow(max(1.0 - nv, 0.0), 5.0)) * (1.0 - film);
    }
    s.albedo = vec3(0.19, 0.165, 0.135) * film * 0.25;
    s.emissive = seen / max(uExposure, 1e-9);
  } else if (mat == 6) { s.rough = 0.93; s.albedo = mix(s.albedo, vec3(0.1, 0.09, 0.075), film); }
  else if (mat == 4) s.rough = 0.12;
  else s.albedo = mix(s.albedo, vec3(0.19, 0.165, 0.135), film * 0.7);

  if (vWhat.z >= 1 && vWhat.z <= 8) {
    if (mat == 0) s.albedo = mix(s.albedo, vec3(0.05), smoothstep(3.0, 9.0, vSpeed));
    s.ao *= mix(1.0, 0.4, smoothstep(0.36, 0.7, vLocal.y));
  }
  if (uWet > 0.0 && s.normal.y > 0.3 && mat != 3) { s.albedo *= mix(1.0, 0.8, uWet); s.rough = mix(s.rough, 0.08, uWet * 0.8); }
  // Whoever drives has swept the snow off the glass, a parked car keeps it
  bool parked = (vWhat.w & DRIVER) == 0;
  if (uSnow > 0.0) {
    float lies = uSnow * smoothstep(0.35, 0.75, s.normal.y) * (parked ? 1.0 : mat == 3 ? 0.0 : 0.45);
    s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), lies);
    s.rough = mix(s.rough, 0.9, lies);
    s.emissive *= 1.0 - lies;
  }
  if ((vShine > 0.0 && mat != 3) || mat == 4) {
    vec3 c = srgbToLinear(vColor.rgb);
    s.albedo = c * 0.35;
    if (vWhat.z != 20) {
      // Little prisms in the lens, seen from a few steps away
      vec2 cut = vec2(abs(s.normal.z) > 0.6 ? vLocal.x : vLocal.z, vLocal.y) * vec2(46.0, 62.0), size = fwidth(cut);
      vec2 edge = abs(fract(cut) - 0.5) * 2.0;
      s.albedo *= mix(0.62, 0.3 + 0.75 * edge.x * edge.y + 0.12 * step(0.9, max(edge.x, edge.y)), 1.0 - smoothstep(0.25, 0.7, max(size.x, size.y)));
    }
    if (vWhat.z == 20) {
      // Amber dots spell the line and where it goes, over the windscreen and beside the door; behind there is only room for the number
      vec2 dot_ = abs(vLocal.x) > 1.2 ? vec2((vRoom.x + 2.65 - vLocal.z) * 144.0, (2.74 - vLocal.y) * 100.0)
        : vLocal.z < 0.0 ? vec2((0.5 - vLocal.x / 1.72) * 144.0, (2.79 - vLocal.y) * 76.2) : vec2((0.5 + vLocal.x / 0.6) * 30.0, (2.82 - vLocal.y) * 80.0);
      vec2 wide = max(fwidth(dot_), vec2(1e-4));
      float lit = 0.0;
      if (dot_.x > 0.0 && dot_.x < 144.0) {
        float row = vMore.z * 16.0 + clamp(dot_.y, 0.0, 16.0);
        // Near by every lamp is a round dot, from farther away they run together, and at the end the sign is one glow
        float one = texelFetch(tSigns, ivec2(dot_.x, min(row, vMore.z * 16.0 + 15.5)), 0).r;
        vec2 f = fract(dot_) - 0.5;
        float size = max(wide.x, wide.y);
        lit = mix(one * 2.6 * (1.0 - smoothstep(0.42 - max(size, 0.08), 0.42, length(f))), textureLod(tSigns, vec2(dot_.x / 144.0, row / float(textureSize(tSigns, 0).y)), clamp(log2(size), 0.0, 3.0)).r, smoothstep(0.25, 0.6, size));
      }
      s.albedo = vec3(0.01);
      // The sign looks after its brightness by itself: strong in the sun, soft at night
      s.emissive += vec3(1.0, 0.42, 0.03) * lit * vShine * 8.0 * pow(0.085 / max(uExposure, 0.085), 0.85);
    } else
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
