#include <mad_common>
#include <mad_vertex>
in vec2 aRun; // metres along the fence and above its foot
in vec2 aStand; // height, phase
uniform float uStand[PHASES];
out vec3 vWorld;
out vec3 vRun;
void main() {
  vWorld = position;
  vRun = vec3(aRun, aStand.x);
  gl_Position = uStand[int(aStand.y + 0.5)] < 0.5 ? vec4(2.0, 2.0, 2.0, 1.0) : toClip(vWorld);
}
