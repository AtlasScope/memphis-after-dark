#include <mad_common>
#include <mad_atmosphere>
#include <mad_sky>
precision highp sampler3D;
uniform sampler3D tNoise;
uniform sampler2D tTransmittance;
uniform vec3 uSunDir, uMoonDir, uSunE, uMoonE;
uniform vec4 uCloud;   // x cover 0..1, y base km, z thickness km, w density
uniform vec4 uCloud2;  // x cirrus 0..1, y softness (0 cumulus .. 1 stratus), z feature scale km, w seed
uniform vec4 uDrift;   // xy low-level drift km, zw high-level drift km
uniform float uSteps;
in vec2 vUv;
out vec4 outColor;

float remap01(float x, float a, float b) { return saturate((x - a) / (b - a)); }

float coverage(vec2 p) {
  p = p / uCloud2.z + uCloud2.w * 7.13;
  float big = fbm(p * 0.35);
  float mid = fbm(p + 31.7);
  float c = mix(mid * 0.75 + big * 0.45, 0.62 + 0.25 * (mid - 0.5), uCloud2.y * 0.6);
  float th = 1.0 - uCloud.x;
  return smoothstep(th * 0.92, th * 0.92 + 0.22, c);
}
float cloudDensity(vec3 p, float hn, bool detail) {
  vec2 q = p.xz + uDrift.xy;
  float cov = coverage(q + vec2(hn * 0.35, 0.0));
  if (cov < 0.01) return 0.0;
  float prof = mix(remap01(hn, 0.0, 0.08) * remap01(hn, 1.0, 0.35 + 0.4 * cov), remap01(hn, 0.0, 0.15) * remap01(hn, 1.0, 0.6), uCloud2.y);
  vec3 s = vec3(q.x, p.y * 1.4, q.y);
  vec4 n = texture(tNoise, s * 0.22);
  float shape = n.r * 0.65 + n.g * 0.25 + n.b * 0.10;
  float d = saturate((shape * prof - (1.0 - cov * 0.82)) / max(cov * 0.82, 0.05));
  if (detail && d > 0.0) {
    vec4 e = texture(tNoise, s * 1.27 + 0.37);
    float er = e.g * 0.6 + e.b * 0.4;
    d = saturate((d - (1.0 - er) * 0.32 * (1.0 - d)) / 0.9);
  }
  return d * uCloud.w;
}
float hg(float c, float g) { float g2 = g * g; return (1.0 - g2) / (4.0 * PI * pow(1.0 + g2 - 2.0 * g * c, 1.5)); }

vec3 lightAt(vec3 p, float r, float hn, vec3 L, vec3 E, float c, float dens) {
  float mus = L.y;
  float horizon = -sqrt(max(0.0, 1.0 - (RG / r) * (RG / r)));
  if (mus < horizon - 0.01) return vec3(0.0);
  vec3 T = texture(tTransmittance, transmittanceUv(r, max(mus, horizon + 1e-4))).rgb * smoothstep(horizon - 0.008, horizon + 0.008, mus);
  // March towards the light through the layer.
  float od = 0.0, st = 0.07;
  vec3 q = p;
  for (int i = 0; i < 5; i++) {
    q += L * st;
    float h2 = (q.y - uCloud.y) / uCloud.z;
    if (h2 > 1.0 || h2 < 0.0) break;
    od += cloudDensity(q, h2, false) * st;
    st *= 1.75;
  }
  // Light scattered once keeps the sun's direction. Light scattered many times fills the cloud evenly and leaks
  // through slowly: a thick cloud sends back about three quarters of what falls on it.
  float tau = od * 28.0;
  float once = mix(hg(c, -0.18), hg(c, 0.78), 0.62) * exp(-tau) + mix(hg(c, -0.1), hg(c, 0.45), 0.62) * 0.55 * exp(-tau * 0.32);
  float often = 0.19 / (1.0 + 0.13 * tau) * (1.0 - exp(-dens * 6.0 - 0.25));
  return E * T * (once + often);
}

void main() {
  float az = vUv.x * 2.0 * PI;
  float el = vUv.y * vUv.y * 0.5 * PI;
  vec3 dir = vec3(cos(el) * sin(az), sin(el), -cos(el) * cos(az));
  float r = RG + max(uCam.y, 0.0) * 0.001;
  vec3 cam = vec3(uCam.x, uCam.y, uCam.z) * 0.001;
  float cs = dot(dir, uSunDir), cm = dot(dir, uMoonDir);
  vec3 L = vec3(0.0);
  float T = 1.0;
  float meanDist = 0.0, wsum = 0.0;

  if (uCloud.x > 0.01) {
    float t0 = raySphere(r, dir.y, RG + uCloud.y);
    float t1 = raySphere(r, dir.y, RG + uCloud.y + uCloud.z);
    float a = min(t0, t1), b = max(t0, t1);
    // Far off the ray runs through the layer at a slant: longer strides there, and a few more of them.
    float reach = clamp(b - a, 0.0, 14.0 + 0.55 * a);
    b = a + reach;
    float far = 1.0 - smoothstep(60.0, 95.0, a);
    if (a > 0.0 && far > 0.0) {
      int N = int(uSteps * (1.0 + smoothstep(14.0, 50.0, reach)));
      float dt = (b - a) / float(N);
      vec3 up = skyRadiance(vec3(0.0, 1.0, 0.0));
      vec3 side = 0.5 * (skyRadiance(normalize(vec3(dir.x, 0.12, dir.z))) + skyRadiance(normalize(vec3(-dir.x, 0.12, -dir.z))));
      float jitter = hash12(gl_FragCoord.xy);
      for (int i = 0; i < N; i++) {
        float t = a + (float(i) + jitter) * dt;
        vec3 p = cam + dir * t;
        float rr = sqrt(r * r + t * t + 2.0 * r * dir.y * t);
        float hKm = rr - RG;
        p.y = hKm;
        float hn = saturate((hKm - uCloud.y) / uCloud.z);
        float d = cloudDensity(p, hn, t < 45.0) * far;
        if (d > 0.002) {
          vec3 amb = mix(side * 0.55, up * 0.9 + side * 0.35, hn) * 0.30;
          vec3 below = cityGlowAt(vec2(p.x, p.z) * 1000.0) * 0.85 * exp(-hn * 1.8);
          vec3 S = lightAt(p, rr, hn, uSunDir, uSunE, cs, d) + lightAt(p, rr, hn, uMoonDir, uMoonE, cm, d) + amb + below;
          float ext = d * 28.0;
          float tr = exp(-ext * dt);
          L += T * S * (1.0 - tr);
          meanDist += T * (1.0 - tr) * t; wsum += T * (1.0 - tr);
          T *= tr;
          if (T < 0.01) { T = 0.0; break; }
        }
      }
      if (wsum > 0.0) {
        float dist = meanDist / wsum;
        float hz = dist * (0.012 + uHaze.x * 1000.0 * uHaze.y * 0.001 / max(uCloud.y, 0.4) * 0.35);
        vec3 Ta = exp(-(vec3(7.9e-3, 14.6e-3, 30.2e-3) * dist * 0.75 + hz));
        L = L * Ta + skyRadiance(normalize(vec3(dir.x, max(dir.y, 0.01), dir.z))) * uFog.z * (1.0 - Ta) * (1.0 - T);
      }
    }
  }
  if (uCloud2.x > 0.01 && T > 0.01) {
    float hc = 9.5;
    float t = raySphere(r, dir.y, RG + hc);
    if (t > 0.0) {
      vec2 p = (cam + dir * t).xz + uDrift.zw;
      vec2 w = vec2(fbm(p * 0.05 + 3.1), fbm(p * 0.05 + 9.7)) * 6.0;
      vec2 s = mat2(0.94, 0.34, -0.34, 0.94) * (p + w);
      float f = fbm(s * vec2(0.055, 0.32)) * 0.6 + fbm(s * vec2(0.23, 1.05) + 5.0) * 0.4;
      float veil = fbm(p * 0.03 + 11.0);
      float dens = smoothstep(0.78 - uCloud2.x * 0.42, 1.0, f * 0.75 + veil * 0.5) * 0.85;
      float slant = min(3.0, 1.0 / max(dir.y, 0.08));
      float al = 1.0 - exp(-dens * slant * 0.65);
      float rr = RG + hc;
      float horizon = -sqrt(max(0.0, 1.0 - (RG / rr) * (RG / rr)));
      vec3 lit = vec3(0.0);
      if (uSunDir.y > horizon - 0.01) lit += uSunE * texture(tTransmittance, transmittanceUv(rr, max(uSunDir.y, horizon + 1e-4))).rgb * smoothstep(horizon - 0.008, horizon + 0.008, uSunDir.y) * (0.05 + 0.9 * hg(cs, 0.72));
      if (uMoonDir.y > horizon) lit += uMoonE * (0.05 + 0.9 * hg(cm, 0.72));
      lit += skyRadiance(vec3(0.0, 1.0, 0.0)) * 0.5;
      vec3 Ta = exp(-vec3(7.9e-3, 14.6e-3, 30.2e-3) * t * 0.4 - t * 0.004);
      L += T * al * (lit * Ta + skyRadiance(normalize(vec3(dir.x, max(dir.y, 0.01), dir.z))) * (1.0 - Ta));
      T *= 1.0 - al;
    }
  }
  outColor = vec4(min(L * uExposure, vec3(200.0)), T);
}
