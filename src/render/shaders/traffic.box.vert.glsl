// Vehicles too far away for a body: the three faces of a box that can be seen, narrower at the top, and the shadow it
// throws on the road. Farther out one face is enough. The file that finds them (traffic.wide.glsl for those on the move,
// traffic.park.glsl for the parked) comes before this one.
#include <mad_vertex>
uniform vec3 uCam, uKeyDir;
uniform highp sampler2D tPaint; // 64 colours for each model; the fourth number is the model of a parked car
uniform vec2 uFar; // distances between which they fade
#ifdef PARK
uniform vec2 uRing; // metres from the camera between which this mesh draws
#endif
out vec3 vWorld;
out vec3 vOn;            // place on the vehicle, -1 to 1 across and along, 0 to 1 up
flat out vec3 vNormal;
flat out vec4 vPaint;    // paint (sRGB), share shown
flat out vec2 vTall;     // height, 1 for a shadow
const vec2 CORNER[6] = vec2[6](vec2(-1.0, -1.0), vec2(1.0, -1.0), vec2(1.0, 1.0), vec2(-1.0, -1.0), vec2(1.0, 1.0), vec2(-1.0, 1.0));

vec2 turned(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(p.x * c - p.y * s, p.x * s + p.y * c); }

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  vWorld = vec3(0.0); vOn = vec3(0.0); vNormal = vec3(0.0, 1.0, 0.0); vPaint = vec4(0.0); vTall = vec2(1.0, 0.0);
#ifdef PARK
  Stander m = stand();
  float d = length(uCam - m.at);
  if (m.shown <= 0.0 || length(uFrom - m.at) < uNear || d < uRing.x || d >= uRing.y) return;
  float heading = m.heading, pitch = atan(m.pitch), cab = 0.0;
  int kind = int(texelFetch(tPaint, ivec2(int(m.car & 63u), 0), 0).a * 255.0 + 0.5), tone = int((m.car >> 6) & 63u);
  vec3 size = texelFetch(tKinds, ivec2(0, kind), 0).xyz;
#else
  int row = picked();
  if (row < 0) return;
  Mover m = find(row, uNow);
  float d = length(uCam - m.at);
  if (m.shown <= 0.0 || d < uNear || d > uFar.y) return;
  float heading = atan(m.ahead.x, -m.ahead.z), pitch = asin(clamp(m.ahead.y, -1.0, 1.0));
  int kind = m.trailer > 0 ? m.trailer : m.kind, tone = int(m.seed * 63.99);
  vec3 size = texelFetch(tKinds, ivec2(0, kind), 0).xyz;
  // A truck is as long as its trailer and the cab before it
  float cab = m.trailer > 0 ? 3.4 : 0.0;
  size.x += cab;
#endif
  vPaint = vec4(texelFetch(tPaint, ivec2(tone, kind), 0).rgb, m.shown * (1.0 - smoothstep(uFar.x, uFar.y, d)));
  vTall = vec2(size.z, 0.0);
  int face = gl_VertexID / 6;
  vec2 c = CORNER[gl_VertexID % 6];
  vec3 e = uCam - m.at, on, n;
  e.xz = turned(e.xz, -heading);
  if (face == 0) { on = vec3(c.x, 1.0, c.y); n = vec3(0.0, 1.0, 0.0); }
  else if (face == 1) { float s = e.x < 0.0 ? -1.0 : 1.0; on = vec3(s, 0.5 + 0.5 * c.y, c.x); n = vec3(s, 0.0, 0.0); }
  else if (face == 2) { float s = e.z < 0.0 ? -1.0 : 1.0; on = vec3(c.x, 0.5 + 0.5 * c.y, s); n = vec3(0.0, 0.0, s); }
  else { on = vec3(c.x, 0.0, c.y); n = vec3(0.0, 1.0, 0.0); }
  vec3 p = vec3(on.x * 0.5 * size.y, 0.25 + on.y * (size.z - 0.25), on.z * 0.5 * size.x);
  if (face == 3) {
    // The corners that point away from the sun move as far as the shadow of the roof
    if (uKeyDir.y < 0.03) return;
    vTall.y = 1.0;
    vec2 off = turned(-uKeyDir.xz, -heading) / max(uKeyDir.y, 0.12) * size.z * 0.9;
    p = vec3(p.x * 1.04, 0.05, p.z * 1.02);
    p.xz += off * step(0.0, dot(c * size.yx, off));
  } else if (size.z < 2.3) {
    // Upper half drawn in, as roofs are
    p.x *= mix(1.0, 0.8, on.y);
    p.z = mix(p.z, p.z * 0.62 + 0.25, on.y);
  }
#ifndef PARK
  if (cab > 0.0) p.z += 0.5 * size.x - 0.5 * texelFetch(tKinds, ivec2(0, m.kind), 0).x;
#endif
  vOn = on;
  p.yz = turned(p.yz, pitch); n.yz = turned(n.yz, pitch);
  p.xz = turned(p.xz, heading); n.xz = turned(n.xz, heading);
  vWorld = m.at + p;
  vNormal = n;
  gl_Position = toClip(vWorld);
}
