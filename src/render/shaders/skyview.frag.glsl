#include <mad_common>
#include <mad_atmosphere>
uniform sampler2D tTransmittance;
uniform sampler2D tMultiScatter;
uniform vec3 uSunDir;
uniform vec3 uMoonDir;
uniform vec3 uSunE;   // illuminance above the atmosphere, klx
uniform vec3 uMoonE;
in vec2 vUv;
out vec4 outColor;

vec3 lightSource(vec3 p, float rr, vec3 ldir, vec3 E, vec3 sR, float sM, float pr, float pm) {
  float mus = dot(p, ldir) / rr;
  // Soft penumbra of the planet's shadow, about half a degree wide.
  float horizon = -sqrt(max(0.0, 1.0 - (RG / rr) * (RG / rr)));
  float vis = smoothstep(horizon - 0.006, horizon + 0.006, mus);
  vec3 Ts = vis > 0.0 ? texture(tTransmittance, transmittanceUv(rr, max(mus, horizon + 1e-4))).rgb * vis : vec3(0.0);
  vec3 ms = texture(tMultiScatter, vec2(mus * 0.5 + 0.5, saturate((rr - RG) / (RT - RG)))).rgb;
  return E * (Ts * (sR * pr + sM * pm) + ms * (sR + sM));
}

void main() {
  float az = vUv.x * 2.0 * PI;
  float c = vUv.y * 2.0 - 1.0;
  float el = sign(c) * c * c * 0.5 * PI;
  vec3 dir = vec3(cos(el) * sin(az), sin(el), -cos(el) * cos(az));
  float r = RG + 0.02 + max(uCam.y, 0.0) * 0.001;
  float tG = raySphere(r, dir.y, RG);
  float tM = tG > 0.0 ? tG : raySphere(r, dir.y, RT);
  float cs = dot(dir, uSunDir), cm = dot(dir, uMoonDir);
  float prS = phaseR(cs), pmS = phaseM(cs, uAtmo.z), prM = phaseR(cm), pmM = phaseM(cm, uAtmo.z);
  vec3 T = vec3(1.0), L = vec3(0.0);
  const int N = 36;
  float t = 0.0;
  for (int k = 0; k < N; k++) {
    float x = (float(k) + 1.0) / float(N);
    float nt = tM * x * x;
    float dt = nt - t;
    float tm = t + dt * 0.4;
    t = nt;
    vec3 p = vec3(0.0, r, 0.0) + dir * tm;
    float rr = length(p);
    vec3 sR; float sM; vec3 e;
    medium(rr - RG, sR, sM, e);
    vec3 S = lightSource(p, rr, uSunDir, uSunE, sR, sM, prS, pmS) + lightSource(p, rr, uMoonDir, uMoonE, sR, sM, prM, pmM);
    vec3 st = exp(-e * dt);
    L += T * (S - S * st) / e;
    T *= st;
  }
  if (tG > 0.0) {
    vec3 n = normalize(vec3(0.0, r, 0.0) + dir * tG);
    float ms = dot(n, uSunDir), mm = dot(n, uMoonDir);
    vec3 E = vec3(0.0);
    if (ms > 0.0) E += uSunE * texture(tTransmittance, transmittanceUv(RG, ms)).rgb * ms;
    if (mm > 0.0) E += uMoonE * texture(tTransmittance, transmittanceUv(RG, mm)).rgb * mm;
    L += T * E * uAtmo.w / PI;
  }
  outColor = vec4(L, 1.0);
}
