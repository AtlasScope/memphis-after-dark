#include <mad_vertex>
// Things of light and air around aircraft, all in one call: beams of landing lamps in damp air, and the discs that fast
// propellers and rotors blur into. And the light of tunnel lamps on the road below them, which the map of street light does
// not know. position: x along the beam 0..1, y across -1..1
uniform vec3 uCam;
uniform float uPixel;
in vec4 aFrom;    // lamp, thousands of candela; or the hub of a disc, seed
in vec4 aTo;      // direction, reach; or the axis of a disc, its radius
in float aSpread; // spread of the beam as a tangent; -1 for a disc; -2 less half its width for a strip of road
out vec3 vWorld;
out vec3 vRay;    // metres along the beam, across it in widths, sine of the angle to the line of sight; for discs the place on it
flat out vec3 vPower;
flat out vec3 vDir;
void main() {
  vec3 w;
  if (aSpread < -1.5) {
    w = aFrom.xyz + aTo.xyz * aTo.w * position.x + normalize(cross(aTo.xyz, vec3(0.0, 1.0, 0.0))) * position.y * (-2.0 - aSpread);
    vRay = vec3(position.x * aTo.w, position.y, 0.0);
  } else if (aSpread < 0.0) {
    vec3 a = normalize(cross(aTo.xyz, abs(aTo.y) > 0.9 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0))), b = cross(aTo.xyz, a);
    vec2 q = vec2(position.x * 2.0 - 1.0, position.y);
    w = aFrom.xyz + (a * q.x + b * q.y) * aTo.w;
    vRay = vec3(q, abs(dot(aTo.xyz, normalize(aFrom.xyz - uCam))));
  } else {
    // Points crowd toward the lamp, where the strip is narrow.
    float r = aTo.w * position.x * position.x;
    vec3 axis = aFrom.xyz + aTo.xyz * r;
    vec3 look = normalize(axis - uCam), side = cross(aTo.xyz, look);
    float sine = length(side);
    side = sine > 1e-4 ? side / sine : vec3(0.0, 1.0, 0.0);
    float wide = 0.12 + r * aSpread, least = distance(axis, uCam) * uPixel * 1.5;
    w = axis + side * position.y * max(wide * 2.4, least);
    vRay = vec3(r, position.y * max(2.4, least / wide), sine);
  }
  vWorld = w;
  vPower = vec3(aFrom.w, aSpread, aTo.w);
  vDir = aTo.xyz;
  gl_Position = toClip(w);
  if (aSpread < -1.5) {
    // The paint of a street counts as lifted, the more the further away it is (road.vert.glsl). Its light has to lie above it.
    vec3 view = w - uCam;
    float d = max(length(view), 0.01);
    vec4 q = toClip(w - view / d * min(0.0007 * d / max(-view.y / d, 0.01), 0.4 * d));
    gl_Position.z = q.z * clamp(gl_Position.w / q.w, 0.5, 2.0);
  }
}
