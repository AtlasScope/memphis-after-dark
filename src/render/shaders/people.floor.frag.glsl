#include <mad_sky>
uniform float uClipY;
in vec2 vAt;
in vec3 vWorld;
flat in vec4 vShade;
out vec4 outColor;

void main() {
  if (vWorld.y < uClipY) discard;
  float r = dot(vAt, vAt) / (vShade.y * vShade.y), k = clamp(vAt.x / vShade.w, 0.0, 1.0);
  float a = r < 1.0 ? (0.62 * exp(-r * 9.0) + 0.26 * exp(-r * 2.6)) * (1.0 - r) * vShade.x : 0.0;
  // A lamp is no point: the shadow of the shoulders is softer than that of the feet
  float across = abs(vAt.y) / (0.17 + 0.2 * k), b = vShade.z * smoothstep(1.0, 0.25 - 0.2 * k, across) * smoothstep(-0.08, 0.1, vAt.x) * (1.0 - k) * (1.0 - 0.4 * k);
  outColor = vec4(0.0, 0.0, 0.0, 1.0 - (1.0 - a) * (1.0 - b));
}
