#ifndef MAD_ATMOSPHERE
#define MAD_ATMOSPHERE
// Physically based atmosphere after Hillaire (2020), "A Scalable and Production Ready
// Sky and Atmosphere Rendering Technique". Lengths in km, luminance in kcd/m2.
const float RG = 6371.0;
const float RT = 6471.0;
// Coefficients at 630, 540 and 450 nm, close to the sRGB primaries. The usual 680 nm red misses most of
// the ozone band that turns twilight blue and leaves the zenith purple.
const vec3 RAYLEIGH = vec3(7.87e-3, 14.59e-3, 30.25e-3);
const vec3 OZONE = vec3(2.15e-3, 1.65e-3, 0.09e-3);
uniform vec4 uAtmo; // x Mie scattering at ground (1/km), y Mie scale height (km), z Mie g, w ground albedo

void medium(float h, out vec3 sR, out float sM, out vec3 ext) {
  h = max(h, 0.0);
  sR = RAYLEIGH * exp(-h / 8.0);
  sM = uAtmo.x * exp(-h / uAtmo.y) + 1.2e-3 * exp(-h / 1.2);
  ext = sR + vec3(sM * 1.11) + OZONE * max(0.0, 1.0 - abs(h - 25.0) / 15.0);
}
float phaseR(float c) { return 3.0 / (16.0 * PI) * (1.0 + c * c); }
float phaseM(float c, float g) {
  float g2 = g * g;
  return 3.0 / (8.0 * PI) * ((1.0 - g2) * (1.0 + c * c)) / ((2.0 + g2) * pow(max(1.0 + g2 - 2.0 * g * c, 1e-4), 1.5));
}
float raySphere(float r, float mu, float R) {
  float b = r * mu;
  float d = b * b - (r - R) * (r + R);
  if (d < 0.0) return -1.0;
  float s = sqrt(d);
  float t0 = -b - s, t1 = -b + s;
  return t0 > 0.0 ? t0 : (t1 > 0.0 ? t1 : -1.0);
}
vec2 transmittanceUv(float r, float mu) {
  float H = sqrt((RT - RG) * (RT + RG));
  float rho = sqrt(max(0.0, (r - RG) * (r + RG)));
  float d = max(0.0, -r * mu + sqrt(max(0.0, r * r * mu * mu + (RT - r) * (RT + r))));
  float dMin = RT - r, dMax = rho + H;
  return vec2((d - dMin) / (dMax - dMin), rho / H);
}
#endif
