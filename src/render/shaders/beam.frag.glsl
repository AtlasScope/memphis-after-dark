#include <mad_sky>
// What a searchlight beam scatters toward the eye: damp air in a narrow cone, added up along the line of sight.
in vec3 vWorld;
flat in vec4 vFrom;   // lamp, thousands of candela
flat in vec4 vTo;     // unit direction, reach in metres
flat in float vSpread;
uniform float uClipY;
uniform float uPixel;
uniform float uDamp;   // scattering near the water, 1/m
out vec4 outColor;
void main() {
  if (vFrom.w <= 0.0 || vWorld.y < uClipY || vWorld.y < uWaterLevel) discard;
  vec3 V = normalize(vWorld - uCam), D = vTo.xyz, eye = uCam - vFrom.xyz;
  // Where the line of sight comes closest to the axis: r metres along the beam, s metres from the eye.
  float b = dot(V, D), sine = sqrt(max(1.0 - b * b, 1e-6));
  float r = clamp((dot(D, eye) - b * dot(V, eye)) / (sine * sine), 0.0, vTo.w);
  float s = dot(vFrom.xyz + D * r - uCam, V);
  float sigma = 0.24 + r * vSpread, wide = max(sigma, s * uPixel);
  float q = distance(eye + V * s, D * r) / wide;
  // The way through the beam from the eye on. Seen almost end on it is long, but the light thins out along it.
  float x = clamp(s * sine / sigma, -3.0, 3.0);
  float way = 0.886 * sigma / max(sine, sigma / 60.0 + 0.02) * (1.0 + tanh(x * (1.128 + 0.1 * x * x)));
  // Haze throws most light forward: a beam that comes our way is brighter than one that leaves.
  float g = 0.65;
  float phase = 0.0796 * (1.0 - g * g) / pow(1.0 + g * g + 2.0 * g * b, 1.5) + 0.006;
  // Drifting damp air gives the beam its grain.
  float damp = 0.72 + 0.56 * fbm(vWorld.xz * 0.045 + vec2(uTime * 0.06, 0.0) + vWorld.y * 0.11);
  float lum = vFrom.w / (r * r + 9.0) * uDamp * damp * phase * way * max(exp(-q * q) - 0.008, 0.0) * sigma / wide;
  // It loses itself toward its end, in the glare of the thing it lights.
  lum *= exp(-r * uDamp * 2.0) * (1.0 - smoothstep(0.78, 1.0, r / vTo.w));
  lum *= exp(-max(s, 0.0) * (uHaze.x + uHaze.z)) * mix(1.0, uBelong, uLens.w);
  outColor = vec4(vec3(0.86, 0.95, 1.10) * lum * uExposure, 0.0);
}
