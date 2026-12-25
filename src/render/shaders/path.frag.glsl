#include <mad_common>
uniform vec4 uLens;
uniform float uBelong;
uniform vec3 uTone;
uniform vec4 uFlow; // timed 0 or 1; pulse spacing m or trail length s; speed m/s; steady share
uniform float uNow;
uniform float uEven; // 1: neighbours share the light where they overlap
in float vAlong;
in float vSide;
flat in vec2 vStyle;
in vec3 vEnds;
out vec4 outColor;
void main() {
  float core = exp(-vSide * vSide * 5.0) * (1.0 - smoothstep(0.75, 1.0, abs(vSide)));
  vec2 ends = clamp(vEnds.xy / vEnds.z, 0.0, 1.0);
  core *= mix(1.0, ends.x - ends.y, uEven);
  float on;
  if (uFlow.x > 0.5) {
    // Long exposure: the path glows where something has just been.
    float age = uNow - vAlong;
    on = age < 0.0 ? 0.0 : uFlow.w + (1.0 - uFlow.w) * exp(-age / uFlow.y);
    if (age > uFlow.y * 6.0) on = 0.0;
  } else {
    float f = fract((vAlong - uNow * uFlow.z) / uFlow.y + vStyle.y);
    on = uFlow.w + (1.0 - uFlow.w) * pow(f, 5.0) * (1.0 - smoothstep(0.97, 1.0, f));
  }
  vec3 c = uTone * on * core * (0.25 + 0.75 * vStyle.x) * uBelong * uLens.a;
  outColor = vec4(c, 0.0);
}
