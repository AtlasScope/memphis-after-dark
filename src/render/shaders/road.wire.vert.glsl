// Overhead line of the trolley: one ribbon per span, arm or stay, turned to the camera. It is never drawn narrower
// than its soft edge; the fragment shader pales it instead, so that a wire keeps its true cover at any distance.
#include <mad_common>
#include <mad_vertex>
uniform float uPixel;
uniform float uReach; // metres after which the wires are gone
in vec4 aFrom;        // east, height, north, radius
in vec4 aTo;          // east, height, north, sag
out vec3 vWorld;
out vec3 vAlong;
out vec3 vPlace;      // pixels from the middle line, metres along, metres of one pixel
flat out vec2 vRod;   // radius, how much of it is left at this distance

void main() {
  vec3 a = vec3(aFrom.xy, -aFrom.z), b = vec3(aTo.xy, -aTo.z), d = b - a;
  float t = position.x, sag = aTo.w;
  vec3 p = a + d * t - vec3(0.0, 4.0 * t * (1.0 - t) * sag, 0.0);
  vec3 along = normalize(d - vec3(0.0, 4.0 * (1.0 - 2.0 * t) * sag, 0.0));
  vec3 toCam = uCam - p;
  float dist = max(length(toCam), 0.05), px = dist * uPixel;
  vec3 side = cross(along, toCam / dist);
  side /= max(length(side), 1e-3);
  float wide = 1.7 * aFrom.w / px + 1.0;
  p += side * position.y * wide * px;
  vWorld = p;
  vAlong = along;
  vPlace = vec3(position.y * wide, t * length(d), px);
  vRod = vec2(aFrom.w, 1.0 - smoothstep(0.75 * uReach, uReach, distance(uCam, a + 0.5 * d)));
  gl_Position = toClip(p);
}
