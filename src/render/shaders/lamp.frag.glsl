in vec2 vP;
in vec3 vL;
in vec3 vHalo;
in vec3 vShape;
out vec4 outColor;
void main() {
  float all = length(vP);
  float r = all / vShape.x;
  float soft = 1.0 - smoothstep(0.0, 1.0, r);
  float disc = 1.0 - smoothstep(vShape.y * 0.92, vShape.y * 1.04 + 0.02, r);
  vec3 c = vL * mix(soft * soft * 2.2, disc * 0.46, smoothstep(0.75, 0.97, vShape.y));
  if (vHalo.r > 0.0 && all < 1.0) {
    float b = max(all * vShape.z, 0.12);
    c += vHalo * max(1.0 / b - 1.0 / vShape.z, 0.0);
  }
  outColor = vec4(min(c, vec3(6000.0)), 0.0);
}
