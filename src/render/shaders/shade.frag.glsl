#include <mad_sky>
in vec3 vWorld;
in vec2 vAt;
flat in vec4 vForm;
uniform float uClipY;
out vec4 outColor;
void main() {
  if (vWorld.y < uClipY) discard;
  float round_ = min(vForm.x, vForm.y) * 0.55;
  vec2 q = abs(vAt) - vForm.xy + round_;
  float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - round_;
  float a = vForm.w * (1.0 - smoothstep(-vForm.z, vForm.z, d));
  a *= exp(-distance(vWorld, uCam) * (uHaze.x + uHaze.z));
  outColor = vec4(0.0, 0.0, 0.0, a * (1.0 - 0.5 * uLens.w));
}
