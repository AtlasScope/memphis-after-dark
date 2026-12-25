#include <mad_common>
// The scene behind cannot be bent, because it cannot be read while it is being drawn. Instead the streaks of hot and less
// hot air make it a little lighter and darker, two per cent at most. Multiplied onto the picture.
uniform highp sampler3D tBillow;
uniform float uCalm, uBeat; // uBeat: seconds in a cycle that suits the noise
in vec2 vUv;
in vec3 vHeat;
out vec4 outColor;
void main() {
  float climb = uBeat * (0.10 + 0.004 * vHeat.z);
  vec3 p = vec3(vUv.x * (0.55 - 0.2 * vUv.y), vUv.y * 0.8 - climb, vHeat.x);
  float a = texture(tBillow, p).r, b = texture(tBillow, p * vec3(2.0, 2.0, 1.0) + vec3(0.3, -climb, 0.5)).r;
  float edge = (1.0 - vUv.x * vUv.x) * smoothstep(0.0, 0.06, vUv.y) * (1.0 - vUv.y) * (1.0 - vUv.y);
  float wobble = (a + b - 1.0) * 0.17 * edge * vHeat.y * (1.0 - uCalm);
  outColor = vec4(vec3(1.0 + clamp(wobble, -0.05, 0.05)), 1.0);
}
