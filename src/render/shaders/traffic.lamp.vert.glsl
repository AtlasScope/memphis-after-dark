// Lamps of vehicles as points of the right brightness. Six quads for each vehicle: two lamps in front, two behind, the pool
// of light on the road ahead (from far away), and an indicator or a flashing light. While time runs fast the point is drawn
// out along the way that it covers during one picture, and its light is spread over that way.
#include <mad_sky>
#include <mad_vertex>
#ifndef WIDE
uniform highp sampler2D tCars, tKinds;
#endif
uniform float uPixel, uClipY, uWet;
uniform vec4 uTrim; // brightness left to those that are drawn, distance from which the pool is a point, streaks on or off
#ifdef WIDE
uniform vec2 uDark; // height of the sun in degrees, 1 when rain or fog make everybody switch on the lamps
uniform float uOpen; // seconds that this picture is exposed
uniform float uMore; // lamps that one of the vehicles stands for
#endif
out vec2 vP;
out vec3 vL;
out float vCore;
out float vRun;

vec2 turned(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(p.x * c - p.y * s, p.x * s + p.y * c); }
const vec2 CORNER[6] = vec2[6](vec2(-1.0, -1.0), vec2(1.0, -1.0), vec2(1.0, 1.0), vec2(-1.0, -1.0), vec2(1.0, 1.0), vec2(-1.0, 1.0));
const int LIT = 1, BRAKE = 2, LEFT = 4, RIGHT = 8, ALARM = 16, DAY = 128;

void main() {
  int quad = gl_VertexID / 6;
  vec2 corner = CORNER[gl_VertexID % 6];
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  vP = corner; vL = vec3(0.0); vCore = 0.0; vRun = 0.0;

#ifdef WIDE
  // Two quads: the pair of lamps on the side of the eye, and the pool of light
  int row = picked();
  if (row < 0) return;
  Mover m = find(row, uNow);
  vec3 toEye = uCam - m.at;
  float away = length(toEye);
  if (m.shown <= 0.0 || away < uNear) return;
  quad = quad == 1 ? 4 : dot(toEye, m.ahead) > 0.0 ? 1 : 3;
  int kind = m.kind, state = (uDark.y > 0.5 || uDark.x < 3.0 - 7.0 * fract(m.seed * 37.7) ? LIT : 0) | (m.slows ? BRAKE : 0);
  if (state == 0) return;
  // Where only some of all vehicles are drawn, those in the distance shine for the others too
  vec4 look = vec4(0.0, 0.0, m.shown * (quad == 4 ? 1.0 : 2.0) * mix(1.0, uMore, smoothstep(uNear, uNear + 3000.0, away)), m.seed);
  vec4 place = vec4(m.at, atan(m.ahead.x, -m.ahead.z)), pose = vec4(asin(clamp(m.ahead.y, -1.0, 1.0)), 0.0, 0.0, 0.0), way = vec4(0.0);
  if (uTrim.z > 0.0) {
    Mover o = find(row, uNow - uOpen);
    if (o.shown > 0.0) way.xyz = o.at - m.at;
  }
  vec4 front = texelFetch(tKinds, ivec2(4, kind), 0), rear = texelFetch(tKinds, ivec2(5, m.trailer > 0 ? m.trailer : kind), 0);
  vec4 size = texelFetch(tKinds, ivec2(0, kind), 0);
  if (m.trailer > 0) rear.z += 0.5 * texelFetch(tKinds, ivec2(0, m.trailer), 0).x;
  rear.w = 1.0;
  front.y = 0.0;
  rear.x = 0.0;
#else
  ivec2 row = ivec2((gl_InstanceID & 255) * 5, gl_InstanceID >> 8);
  vec4 look = texelFetch(tCars, row + ivec2(2, 0), 0);
  int code = int(look.y + 0.5), kind = code & 31, state = code >> 5;
  if (look.z <= 0.0 || (state & (LIT | DAY | BRAKE | LEFT | RIGHT | ALARM)) == 0) return;
  vec4 place = texelFetch(tCars, row, 0), pose = texelFetch(tCars, row + ivec2(1, 0), 0), way = texelFetch(tCars, row + ivec2(4, 0), 0);
  vec4 front = texelFetch(tKinds, ivec2(4, kind), 0), rear = texelFetch(tKinds, ivec2(5, kind), 0);
  vec4 size = texelFetch(tKinds, ivec2(0, kind), 0);
#endif

  bool lit = (state & LIT) != 0, head = rear.w > 0.5;
  float side = (quad & 1) == 0 ? -1.0 : 1.0, seed = look.w;
  vec3 at, power = vec3(0.0);
  float radius = 0.08;
  // The direction from a vehicle to the eye is the same for all its lamps, but for those who stand right beside it
  vec3 toCar = uCam - place.xyz;
  if (quad < 2) {
    if (!head || (front.y == 0.0 && quad == 0) || (state & (LIT | DAY)) == 0) return;
    at = vec3(side * front.y, front.z, front.w);
  } else if (quad < 4) {
    if ((state & (LIT | BRAKE)) == 0 || (rear.x == 0.0 && quad == 2)) return;
    at = vec3(side * rear.x, rear.y, rear.z);
  } else if (quad == 4) {
    if (!head || !lit) return;
    at = vec3(0.0, 0.15, -0.5 * size.x - 9.0);
    radius = 4.5;
  } else {
    bool left = (state & LEFT) != 0;
    if ((state & ALARM) != 0) at = vec3(0.0, size.z + 0.05, -0.1 * size.x);
    else if ((state & (LEFT | RIGHT)) != 0) at = vec3((left ? -1.0 : 1.0) * (head ? 0.48 * size.y : rear.x), rear.y, 0.0);
    else return;
  }
  vec3 local = at;
  at.yz = turned(at.yz, pose.x);
  at.xz = turned(at.xz, place.w);
  vec3 w = place.xyz + at;
  vec3 toCam = uCam - w;
  float d = max(length(toCam), 0.5);
  vec3 v = toCam / d, own = v;
  own.xz = turned(own.xz, -place.w);
  own.yz = turned(own.yz, -pose.x);

  if (quad < 2) {
    // Low beam: bright below its edge, a glare for those who look into it, and little for whoever flies above
    float ahead = smoothstep(-0.1, 0.45, -own.z), up = own.y;
    float cd = lit ? 0.075 + 0.55 * exp(-max(up, 0.0) / 0.14) + 7.0 * (1.0 - smoothstep(-0.02, 0.012, up)) * exp(-own.x * own.x * 20.0) : 0.55 * exp(-up * up / 0.05);
    vec3 tint = seed * 13.0 - floor(seed * 13.0) < 0.42 ? vec3(1.22, 0.98, 0.62) : vec3(0.95, 1.0, 1.12);
    power = tint * cd * ahead;
  } else if (quad < 4) {
    float behind = smoothstep(-0.12, 0.4, own.z);
    bool brake = (state & BRAKE) != 0;
    float cd = (lit ? 0.014 : 0.0) + (brake ? 0.11 : 0.0);
    power = vec3(4.2, 0.13, 0.05) * cd * behind * (0.3 + 0.7 * exp(-own.y * own.y / 0.07));
  } else if (quad == 4) {
    // About two thousand lumens fall on asphalt that returns a twelfth of them
    float shown = smoothstep(uTrim.y * 0.6, uTrim.y, d);
    power = vec3(1.02, 1.0, 0.93) * 0.05 * max(v.y, 0.0) * shown * (1.0 - 0.5 * uWet);
  } else if ((state & ALARM) != 0) {
    float beat = fract(uTime * 1.6 + seed);
    bool red = beat < 0.5;
    power = (red ? vec3(4.2, 0.13, 0.05) : vec3(0.25, 0.6, 9.0)) * (red ? 0.5 : 0.16) * step(0.5, fract(beat * 6.0));
    radius = 0.2;
  } else {
    float blink = step(0.5, fract(uTime * 1.42 + seed * 7.0));
    bool left = (state & LEFT) != 0;
    // One quad for both ends: it moves to the end that is nearer to the eye
    float along = own.z < 0.0 ? (head ? front.w : -0.5 * size.x) : rear.z;
    local.z = along;
    at = local;
    at.yz = turned(at.yz, pose.x);
    at.xz = turned(at.xz, place.w);
    w = place.xyz + at;
    toCam = uCam - w;
    d = max(length(toCam), 0.5);
    v = toCam / d;
    float outside = smoothstep(-0.55, 0.1, left ? -own.x : own.x);
    power = vec3(2.2, 0.72, 0.03) * 0.16 * blink * outside * (0.35 + 0.65 * exp(-own.y * own.y / 0.1)) * (head ? 1.0 : 0.6);
  }
  power *= look.z * uTrim.x;
#ifndef WIDE
  // From near by the lamp itself is there, with its lens and its light
  if (quad != 4) power *= 1.0 - smoothstep(1.6, 5.0, radius / (d * uPixel));
#endif

  float r = max(radius / (d * uPixel), 1.15) + 0.6, px = r * uPixel * d;
  float airM = layerDepth(uCam.y, w.y, uHaze.y, d) * uHaze.x + layerDepth(uCam.y - uFog.x, w.y - uFog.x, uHaze.w, d) * uHaze.z;
  vec3 L = power / (PI * px * px * 0.46) * exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * d + airM)) * uExposure;
  L *= mix(1.0, mix(0.03, 1.6, uBelong), uLens.a);
  // Drawn a little nearer than it is, so that its own bodywork does not hide it
  vec3 lift = v * min(quad == 4 ? 2.0 : 0.6 + radius, d * 0.5);
  vec4 c0 = projectionMatrix * viewMatrix * vec4(bend(w) + lift, 1.0);
  vec2 dot_ = uPixel * vec2(projectionMatrix[0][0], projectionMatrix[1][1]);
  vec2 along = vec2(1.0, 0.0);
  float run = 0.0;
  if (uTrim.z > 0.0 && dot(way.xyz, way.xyz) > 0.01) {
    vec4 c1 = projectionMatrix * viewMatrix * vec4(bend(w + way.xyz) + lift, 1.0);
    if (c0.w > 0.1 && c1.w > 0.1) {
      vec2 s = (c1.xy / c1.w - c0.xy / c0.w) / dot_;
      run = length(s) / r;
      if (run > 0.05) {
        along = s / max(length(s), 1e-4);
        if (corner.x > 0.0) c0 = c1;
      } else run = 0.0;
    }
  }
  // Area of a disc that is pulled out into a sausage
  L *= (PI * 0.46) / (PI * 0.46 + 1.634 * run);
  if (max(L.r, max(L.g, L.b)) < 2e-4 || w.y < uClipY) return;
  vL = L;
  vRun = run;
  vP = vec2(corner.x > 0.0 && run > 0.0 ? 1.0 + run : corner.x, corner.y);
  vCore = quad == 4 ? 0.0 : radius / (d * uPixel) / r; // the pool of light has no edge, a lamp has one
  vec2 off = along * corner.x + vec2(-along.y, along.x) * corner.y;
  if (quad == 4 && run == 0.0) {
    // It lies on the road, so the eye sees it as flat as it looks down on it
    float flat_ = clamp(v.y, 0.12, 1.0);
    off.y *= flat_;
    vL /= flat_;
  }
  c0.xy += off * r * dot_ * c0.w;
  gl_Position = c0;
}
