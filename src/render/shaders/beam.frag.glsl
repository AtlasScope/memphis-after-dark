#include <mad_sky>
in vec3 vWorld;
in vec3 vRay;
flat in vec3 vPower;
flat in vec3 vDir;
uniform float uClipY;
uniform float uDamp;   // scattering near the water, 1/m
out vec4 outColor;
void main() {
  if (vWorld.y < uClipY || vWorld.y < uWaterLevel) discard;
  float r = vRay.x, sigma = 0.24 + r * vPower.y;
  if (vPower.x <= 0.0) discard;
  vec3 V = normalize(vWorld - uCam);
  // Light scattered toward the eye: brightest when the beam comes our way.
  float c = clamp(dot(vDir, -V), -1.0, 1.0), g = 0.72;
  float phase = 0.0796 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * c, 1.5) + 0.006;
  // Drifting damp air gives the beam its grain.
  float damp = 0.72 + 0.56 * fbm(vWorld.xz * 0.045 + vec2(uTime * 0.06, 0.0) + vWorld.y * 0.11);
  float chord = 1.7725 * sigma / max(vRay.z, sigma / 60.0 + 0.02);
  float lum = vPower.x / (r * r + 9.0) * uDamp * damp * phase * chord * exp(-vRay.y * vRay.y);
  // It loses itself toward its end, in the glare of the thing it lights.
  lum *= exp(-r * uDamp * 2.0) * (1.0 - smoothstep(0.78, 1.0, r / vPower.z));
  lum *= exp(-distance(vWorld, uCam) * (uHaze.x + uHaze.z)) * mix(1.0, uBelong, uLens.w);
  outColor = vec4(vec3(0.86, 0.95, 1.10) * lum * uExposure, 0.0);
}
