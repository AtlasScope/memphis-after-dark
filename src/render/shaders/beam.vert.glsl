#include <mad_vertex>
// A searchlight beam seen from the side: a strip along its axis that always faces the camera.
// position: x along the beam 0..1, y across -1..1
uniform vec3 uCam;
uniform float uPixel;
in vec4 aFrom;      // lamp, thousands of candela
in vec4 aTo;        // unit direction, reach in metres
in float aSpread;   // tangent of the half angle
out vec3 vWorld;
out vec3 vRay;      // metres along the beam, across it in half widths, sine of the angle to the line of sight
flat out vec3 vPower;  // thousands of candela, spread, reach
flat out vec3 vDir;
void main() {
  // Points crowd toward the lamp, where the strip is narrow.
  float r = aTo.w * position.x * position.x;
  vec3 axis = aFrom.xyz + aTo.xyz * r;
  vec3 look = normalize(axis - uCam);
  vec3 side = cross(aTo.xyz, look);
  float sine = length(side);
  side = sine > 1e-4 ? side / sine : vec3(0.0, 1.0, 0.0);
  float wide = 0.24 + r * aSpread;
  // Never thinner than a pixel and a half: the brightness is spread instead.
  float least = distance(axis, uCam) * uPixel * 1.5;
  vec3 w = axis + side * position.y * max(wide * 2.2, least);
  vWorld = w;
  vRay = vec3(r, position.y * max(2.2, least / wide), sine);
  vPower = vec3(aFrom.w, aSpread, aTo.w);
  vDir = aTo.xyz;
  gl_Position = toClip(w);
}
