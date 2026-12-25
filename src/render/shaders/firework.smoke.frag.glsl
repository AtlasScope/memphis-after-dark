#include <mad_common>
in vec2 vP;
in vec4 vTint;
flat in vec3 vForm;
in vec2 vToward;
out vec4 outColor;
void main() {
  float r2 = dot(vP, vP);
  if (r2 > 1.0) discard;
  if (vTint.a <= 0.0) {
    float soft = 1.0 - r2;
    // The flash itself is small; what one sees around it is glare, which falls off fast
    outColor = vec4(soft * soft * (vTint.rgb * soft + vec3(1.0, 0.95, 0.86) * vForm.y * (exp(-r2 * 260.0) + 0.011 / (0.02 + 7.0 * r2))), 0.0);
    return;
  }
  // Curls that widen and turn slowly while the puff grows
  vec2 q = vP * 1.7 + vForm.x + vec2(0.04, -0.03) * vForm.z;
  float n = fbm(q + 0.9 * vec2(vnoise(q * 1.3 + 7.0), vnoise(q * 1.3 + 31.0)));
  float body = 1.0 - sqrt(r2) + (n - 0.5) * 1.35;
  float a = vTint.a * smoothstep(0.02, 0.85, body) * (1.0 - smoothstep(0.7, 1.0, r2));
  float side = 1.0 + 0.6 * dot(vP, vToward) + 1.5 * (n - 0.5);
  outColor = vec4(vTint.rgb * max(side, 0.15) * a, a);
}
