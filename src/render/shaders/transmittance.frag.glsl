#include <mad_common>
#include <mad_atmosphere>
in vec2 vUv;
out vec4 outColor;
void main() {
  float H = sqrt((RT - RG) * (RT + RG));
  float rho = H * vUv.y;
  float r = sqrt(rho * rho + RG * RG);
  float dMin = RT - r, dMax = rho + H;
  float d = dMin + vUv.x * (dMax - dMin);
  float mu = d <= 0.0 ? 1.0 : clamp((H * H - rho * rho - d * d) / (2.0 * r * d), -1.0, 1.0);
  const int N = 40;
  vec3 tau = vec3(0.0);
  float dt = d / float(N);
  for (int i = 0; i < N; i++) {
    float t = (float(i) + 0.5) * dt;
    float rr = sqrt(r * r + t * t + 2.0 * r * mu * t);
    vec3 sR; float sM; vec3 e;
    medium(rr - RG, sR, sM, e);
    tau += e * dt;
  }
  outColor = vec4(exp(-tau), 1.0);
}
