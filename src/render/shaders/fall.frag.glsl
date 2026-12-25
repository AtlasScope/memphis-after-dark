in vec2 vP;
in vec4 vC;
uniform float uSnowing;
out vec4 outColor;
void main() {
  float f = uSnowing > 0.5 ? 1.0 - smoothstep(0.5, 1.0, length(vP)) : (1.0 - vP.x * vP.x) * (1.0 - vP.y * vP.y);
  outColor = vec4(vC.rgb, vC.a * f);
}
