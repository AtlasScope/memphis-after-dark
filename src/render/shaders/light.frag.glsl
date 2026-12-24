in vec2 vP;
in vec3 vL;
in float vCore;
out vec4 outColor;
void main() {
  float r = length(vP);
  float soft = 1.0 - smoothstep(0.0, 1.0, r);
  float disc = 1.0 - smoothstep(vCore * 0.92, vCore * 1.04 + 0.02, r);
  float f = mix(soft * soft * 2.2, disc * 0.46, smoothstep(0.75, 0.97, vCore));
  outColor = vec4(min(vL * f, vec3(6000.0)), 0.0);
}
