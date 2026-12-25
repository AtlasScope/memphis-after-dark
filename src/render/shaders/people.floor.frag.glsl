#include <mad_sky>
uniform float uClipY;
in vec2 vAt;
in vec3 vWorld;
flat in vec2 vShade;
out vec4 outColor;

void main() {
  if (vWorld.y < uClipY) discard;
  float r = dot(vAt, vAt);
  if (r > 1.0) discard;
  float a = (0.62 * exp(-r * 9.0) + 0.26 * exp(-r * 2.6)) * (1.0 - r);
  outColor = vec4(0.0, 0.0, 0.0, a * vShade.x);
}
