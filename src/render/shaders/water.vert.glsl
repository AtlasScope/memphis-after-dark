#include <mad_common>
#include <mad_vertex>
#ifdef STILL
in float aLevel;       // lakes and ponds stand at their own height
uniform float uLift;   // a hair towards the viewer, so distant coarse ground does not poke through
#else
in float aFall;        // height of the river surface above its height at the gauge
#endif
out vec3 vWorld;
void main() {
  vec3 p = (modelMatrix * vec4(position, 1.0)).xyz;
#ifdef STILL
  p.y = aLevel + distance(p, uCam) * uLift;
#else
  p.y = uWaterLevel + aFall;
#endif
  vWorld = p;
  gl_Position = toClip(p);
}
