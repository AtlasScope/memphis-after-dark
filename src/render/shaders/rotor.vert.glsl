#include <mad_common>
#include <mad_vertex>
// The fan wheels of coolers, chillers and towers: one level disc each, just below the rim of its cowl.
in vec4 iFan;   // hub, radius
in vec4 iSpin;  // turns per second in steps of 1/64, blades, seed, height above the ground
out vec3 vWorld;
out vec2 vDisc;
flat out vec4 vSpin;
void main() {
  vDisc = position.xy;
  vSpin = iSpin;
  vWorld = iFan.xyz + vec3(position.x, 0.0, position.y) * iFan.w;
  gl_Position = toClip(vWorld);
}
