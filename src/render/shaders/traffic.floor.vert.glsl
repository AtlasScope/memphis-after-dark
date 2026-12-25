// What a vehicle does to the road: the dark under it, and the light of its lamps ahead of it.
#include <mad_sky>
#include <mad_vertex>
uniform highp usampler2D tList;
uniform highp sampler2D tCars, tStill, tKinds;
uniform float uPixel, uReach; // metres ahead that the pool of light goes
out vec2 vAt;            // metres to the right and ahead of the middle of the vehicle
out vec3 vWorld;
flat out vec4 vSize;     // half length, half width, place of the lamps ahead and beside
flat out vec4 vGlow;     // light (exposed), height of the lamps
flat out float vShade;

vec2 turned(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(p.x * c - p.y * s, p.x * s + p.y * c); }
const vec2 CORNER[6] = vec2[6](vec2(-1.0, 0.0), vec2(1.0, 0.0), vec2(1.0, 1.0), vec2(-1.0, 0.0), vec2(1.0, 1.0), vec2(-1.0, 1.0));

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  int slot = int(texelFetch(tList, ivec2(gl_InstanceID & 255, gl_InstanceID >> 8), 0).r);
  bool still = (slot & 32768) != 0;
  slot &= 32767;
  ivec2 row = ivec2((slot & 255) * (still ? 3 : 5), slot >> 8);
#define CAR(i) (still ? texelFetch(tStill, row + ivec2(i, 0), 0) : texelFetch(tCars, row + ivec2(i, 0), 0))
  vec4 place = CAR(0), pose = CAR(1), look = CAR(2);
  int code = int(look.y + 0.5), kind = code & 31, state = code >> 5;
  vec4 size = texelFetch(tKinds, ivec2(0, kind), 0), front = texelFetch(tKinds, ivec2(4, kind), 0), rear = texelFetch(tKinds, ivec2(5, kind), 0);
  int strip = gl_VertexID / 6;
  vec2 c = CORNER[gl_VertexID % 6];
  vec2 halfSize = 0.5 * size.xy;
  vec2 at;
  if (strip == 0) at = vec2(c.x * (halfSize.y + 0.9), (c.y * 2.0 - 1.0) * (halfSize.x + 0.9));
  else {
    if (still || (state & 1) == 0 || rear.w < 0.5) return;
    // Longer steps farther ahead
    float a = float(strip - 1) / 4.0, b = float(strip) / 4.0, s = mix(a * a, b * b, c.y) * uReach;
    at = vec2(c.x * (2.6 + 0.42 * s), halfSize.x - 0.2 + s);
  }
  vAt = at;
  vShade = strip == 0 ? look.z : 0.0;
  vSize = vec4(halfSize, -front.w, front.y);
  vGlow = strip == 0 ? vec4(0.0) : vec4(vec3(1.02, 1.0, 0.94) * uExposure * look.z, front.z);
  vec3 p = vec3(at.x, 0.012, -at.y);
  p.xy = turned(p.xy, -pose.y);
  p.yz = turned(p.yz, pose.x);
  p.xz = turned(p.xz, place.w);
  vec3 w = p + place.xyz;
  vWorld = w;
  // Nearer to the eye on the same line of sight: roads are not as flat as this quad
  vec3 v = uCam - w;
  float d = length(v);
  vec3 b = bend(w) + v / d * min(d * 0.02 + 0.02, 1.6);
  gl_Position = projectionMatrix * viewMatrix * vec4(b, 1.0);
}
