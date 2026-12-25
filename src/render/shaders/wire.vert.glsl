// One wire from support to support: a ribbon that turns to the camera along a hanging curve.
// It is never drawn narrower than its soft edge; the fragment shader pales it instead, so that it keeps its true cover.
#include <mad_common>
#include <mad_vertex>
#include <wire_table>
uniform float uPixel;
uniform vec2 uWind;   // m/s towards east and north
uniform vec4 uWarm;   // conductor above 15 degrees: air and sun; added by full load; street wires; 0
uniform vec2 uReach;  // metres to which street wires and high voltage wires are drawn
uniform sampler2D tLoad; // load of each branch of the network, share of what it can carry
in uvec4 aWire;       // support and hold; support and hold; kind, place in the bundle, hold in the middle, line; curve (a float)
out vec3 vWorld;
out vec3 vAlong;      // direction of the wire
out vec3 vPlace;      // pixels from the middle line, metres from the start, metres of one pixel
flat out vec4 vEnds;  // length of the span, insulators at the start and at the end, height above ground
flat out ivec2 vKind;
flat out vec2 vLoad;  // load of the line, how far this wire has faded in

const float THICK = 0.127;  // radius of the discs of an insulator
const float RADIUS[8] = float[8](0.0145, 0.0150, 0.0058, 0.0070, 0.0085, 0.0230, 0.0120, 0.0160);

void main() {
  int kind = int(aWire.z & 255u), bundle = int((aWire.z >> 8) & 7u), middle = int((aWire.z >> 11) & 31u), branch = int(aWire.z >> 16);
  Support s0 = supportOf(int(aWire.x & 0xfffffu)), s1 = supportOf(int(aWire.y & 0xfffffu));
  float n0, n1;
  vec3 a = heldAt(s0, int(aWire.x >> 20), n0), b = heldAt(s1, int(aWire.y >> 20), n1);
  float curve = uintBitsToFloat(aWire.w), load = branch > 0 ? texelFetch(tLoad, ivec2(branch, 0), 0).r : 0.0;
  bool loop = curve < 0.0;
  if (loop) {
    // The slack that carries the current round a tower on which the line ends or bends
    Support m = supportOf(int(-curve - 0.5));
    float n;
    vec3 c = heldAt(m, middle, n);
    a = c + normalize(a - c) * max(n, 0.6);
    b = c + normalize(b - c) * max(n, 0.6);
    n0 = n1 = 0.0;
  }
  if (bundle > 0) {
    // Three wires at the corners of a triangle act as one thick one at 500 kV
    vec2 o = bundle == 1 ? vec2(-0.23, 0.0) : bundle == 2 ? vec2(0.23, 0.0) : vec2(0.0, -0.4);
    vec3 side = normalize(cross(b - a, vec3(0.0, 1.0, 0.0)));
    a += side * o.x + vec3(0.0, o.y, 0.0);
    b += side * o.x + vec3(0.0, o.y, 0.0);
  }
  vec3 d = b - a;
  float span = length(d.xz), sag;
  if (loop) sag = 0.35 * span + 0.9;
  else {
    float s = span * span / (8.0 * curve);
    float warm = kind == 3 || kind == 4 ? uWarm.z : kind == 2 || kind == 5 ? uWarm.z * 0.6 : uWarm.x + uWarm.y * load * load;
    sag = sqrt(max(s * s + 0.375 * span * span * 1.93e-5 * warm, 0.05 * s * s));
  }
  float t = position.x, v = position.y;
  // The wind leans the whole curve; gusts pass along the line
  vec2 across = span > 0.01 ? vec2(-d.z, d.x) / span : vec2(1.0, 0.0);
  float push = dot(vec2(uWind.x, -uWind.y), across);
  float gust = 0.75 + 0.35 * sin(uTime * 0.55 - a.x * 0.011 + a.z * 0.013) + 0.18 * sin(uTime * 1.7 + a.x * 0.03 + float(aWire.x >> 20));
  float lean = atan(0.0009 * push * abs(push) * gust * (kind == 5 ? 1.6 : 1.0));
  float hang = 4.0 * t * (1.0 - t) * sag, slope = 4.0 * (1.0 - 2.0 * t) * sag;
  vec3 down = vec3(across.x * sin(lean), -cos(lean), across.y * sin(lean));
  vec3 p = a + d * t + down * hang;
  vec3 along = normalize(d + down * slope);
  float len = length(d), s = t * len, piece = len / float(SEGMENTS);
  float r = RADIUS[kind];
  if (s < n0 + piece || len - s < n1 + piece) r = n0 + n1 > 0.0 ? THICK : r;

  vec3 toCam = uCam - p;
  float dist = max(length(toCam), 0.05), px = dist * uPixel;
  vec3 side = cross(along, toCam / dist);
  side /= max(length(side), 1e-3);
  float wide = r / px + 1.0;
  p += side * v * wide * px;
  vWorld = p;
  vAlong = along;
  vPlace = vec3(v * wide, s, px);
  vEnds = vec4(len, n0, n1, 0.5 * (a.y - s0.at.y + b.y - s1.at.y));
  vKind = ivec2(kind, bundle);
  float reach = kind >= 3 && kind <= 5 ? uReach.x : uReach.y;
  vLoad = vec2(load, 1.0 - smoothstep(0.8 * reach, reach, distance(uCam, a + 0.5 * d)));
  gl_Position = toClip(p);
}
