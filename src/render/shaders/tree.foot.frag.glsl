precision highp float;
#include <mad_common>
uniform float uClipY;
in vec4 vFoot;
flat in vec4 vShade;
in float vHigh;
out vec4 outColor;
void main() {
  if (vHigh < uClipY) discard;
  float d = length(vFoot.xy), k = d / vFoot.w;
  if (k > 1.0) discard;
  float soft = (1.0 - k * k) * (1.0 - k * k);
  float trunk = exp(-pow(d / (vFoot.z * 1.9), 2.0));
  // Leaves gather in drifts, thickest round the trunk.
  float drift = vnoise(vFoot.xy * 0.9 + vShade.w * 37.0) * 0.6 + vnoise(vFoot.xy * 3.7 + vShade.w * 91.0) * 0.4;
  float litter = vShade.z * smoothstep(0.75 - 0.75 * soft, 1.1 - 0.75 * soft, drift);
  vec3 c = mix(vec3(1.0), vec3(0.94, 0.77, 0.56), litter * 0.8);
  outColor = vec4(c * (1.0 - vShade.x * soft) * (1.0 - vShade.y * trunk), 1.0);
}
