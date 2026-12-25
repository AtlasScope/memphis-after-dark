#include <mad_common>
#include <mad_vertex>
// Hot air above a running stack: an upright strip that faces the camera and leans with the wind.
in vec4 aAt;    // the opening, its radius
in vec4 aFlow;  // speed m/s, degrees above the air outside, seed, share of full load
uniform vec2 uDrift;
out vec2 vUv;
out vec3 vHeat; // seed, strength, speed
void main() {
  float d = length(uCam - aAt.xyz);
  float tall = 9.0 * aAt.w + 6.0;
  float h = position.y * tall;
  float wide = aAt.w * 1.15 + h * 0.16;
  vec2 side = normalize(vec2(aAt.z - uCam.z, uCam.x - aAt.x));
  vec2 xz = aAt.xz + side * position.x * wide + uDrift * pow(position.y, 1.5) * tall / max(aFlow.x, 4.0) * 1.6;
  vUv = vec2(position.x, position.y);
  float strength = aFlow.w * saturate(aFlow.y / 450.0) * (1.0 - smoothstep(320.0 * sqrt(aAt.w), 620.0 * sqrt(aAt.w), d));
  vHeat = vec3(aFlow.z, strength, aFlow.x);
  vec3 w = vec3(xz.x, aAt.y + h, xz.y);
  gl_Position = strength <= 0.0 ? vec4(2.0, 2.0, 2.0, 1.0) : toClip(w);
}
