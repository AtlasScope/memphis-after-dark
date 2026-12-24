#include <mad_common>
#include <mad_atmosphere>
uniform sampler2D tTransmittance;
in vec2 vUv;
out vec4 outColor;
void main() {
  float cs = vUv.x * 2.0 - 1.0;
  float r = RG + 0.01 + vUv.y * (RT - RG - 0.02);
  vec3 sun = vec3(sqrt(max(0.0, 1.0 - cs * cs)), cs, 0.0);
  vec3 L2 = vec3(0.0), fms = vec3(0.0);
  const int SQ = 8;
  for (int i = 0; i < SQ; i++) for (int j = 0; j < SQ; j++) {
    float th = PI * 2.0 * (float(i) + 0.5) / float(SQ);
    float ph = acos(clamp(1.0 - 2.0 * (float(j) + 0.5) / float(SQ), -1.0, 1.0));
    vec3 dir = vec3(sin(ph) * cos(th), cos(ph), sin(ph) * sin(th));
    float tG = raySphere(r, dir.y, RG);
    float tT = raySphere(r, dir.y, RT);
    float tM = tG > 0.0 ? tG : tT;
    vec3 T = vec3(1.0), L = vec3(0.0), Lf = vec3(0.0);
    float t = 0.0;
    const int N = 20;
    for (int k = 0; k < N; k++) {
      float nt = (float(k) + 0.3) / float(N) * tM;
      float dt = nt - t; t = nt;
      vec3 p = vec3(0.0, r, 0.0) + dir * t;
      float rr = length(p);
      vec3 sR; float sM; vec3 e;
      medium(rr - RG, sR, sM, e);
      vec3 s = sR + sM;
      vec3 st = exp(-e * dt);
      float mus = dot(p, sun) / rr;
      vec3 Ts = raySphere(rr, mus, RG) > 0.0 ? vec3(0.0) : texture(tTransmittance, transmittanceUv(rr, mus)).rgb;
      vec3 Sc = s * Ts / (4.0 * PI);
      L += T * (Sc - Sc * st) / e;
      Lf += T * (s - s * st) / e;
      T *= st;
    }
    if (tG > 0.0) {
      vec3 p = vec3(0.0, r, 0.0) + dir * tG;
      float mus = dot(normalize(p), sun);
      if (mus > 0.0) L += T * texture(tTransmittance, transmittanceUv(RG, mus)).rgb * mus * uAtmo.w / PI;
    }
    L2 += L / float(SQ * SQ);
    fms += Lf / float(SQ * SQ);
  }
  outColor = vec4(L2 / (1.0 - fms), 1.0);
}
