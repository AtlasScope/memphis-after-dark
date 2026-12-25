#include <mad_vertex>
// A searchlight beam seen from the side: a strip along its axis that always faces the camera. It only has to cover the beam,
// the fragment shader finds out how the line of sight runs through it.
// position: x along the beam 0..1, y across -1..1
uniform vec3 uCam;
uniform float uPixel;
in vec4 aFrom;      // lamp, thousands of candela
in vec4 aTo;        // unit direction, reach in metres
in float aSpread;   // tangent of the half angle
out vec3 vWorld;
flat out vec4 vFrom;
flat out vec4 vTo;
flat out float vSpread;
void main() {
  // Points crowd toward the lamp, where the strip is narrow, and toward the place where the beam passes the eye: there it turns fast.
  vec3 eye = uCam - aFrom.xyz;
  float mid = clamp(dot(eye, aTo.xyz), 0.0, aTo.w);
  float x = position.x * 2.0;
  float r = x < 1.0 ? mid * x * x * (3.0 - 2.0 * x) : mid + (aTo.w - mid) * (x - 1.0) * (x - 1.0);
  vec3 axis = aFrom.xyz + aTo.xyz * r;
  vec3 look = axis - uCam;
  vec3 side = cross(aTo.xyz, look);
  float sine = length(side);
  side = sine > 1e-3 ? side / sine : vec3(0.0, 1.0, 0.0);
  float wide = max(0.24 + r * aSpread, length(look) * uPixel);
  vec3 w = axis + side * position.y * wide * 2.2;
  vWorld = w;
  // A pilot swings his lamp away from people: a beam that passes close to the eye would fill the view, so it goes dark.
  float off = distance(eye, aTo.xyz * mid) / (0.74 + mid * aSpread);
  vFrom = vec4(aFrom.xyz, aFrom.w * smoothstep(2.5, 12.0, off));
  vTo = aTo;
  vSpread = aSpread;
  gl_Position = toClip(w);
}
