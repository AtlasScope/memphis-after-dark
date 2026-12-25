#include <mad_sky>
in vec3 vWorld;
in vec3 vRay;
flat in vec3 vPower;
flat in vec3 vDir;
uniform float uClipY, uLampOn;
out vec4 outColor;
void main() {
  if (vWorld.y < uClipY) discard;
  float own = mix(1.0, uBelong, uLens.w), far = distance(vWorld, uCam);
  if (vPower.y < -1.5) {
    float s = vRay.x, end = min(s, vPower.z - s);
    float pools = (0.86 + 0.14 * cos(6.2832 * (s / 10.05 - 0.25))) * (1.0 - 0.5 * exp(-end * 0.16)) * (1.0 - 0.25 * vRay.y * vRay.y);
    outColor = vec4(vec3(1.0, 0.96, 0.88) * vPower.x * pools * (0.75 + 0.5 * vnoise(vWorld.xz * 1.3)) * uLampOn * powerAt(vWorld.xz) * uExposure * own, 0.0);
    return;
  }
  if (vPower.y < 0.0) {
    // A blurred propeller: hardly there, a little denser towards the hub, with a ring where the painted tips run.
    float r = length(vRay.xy);
    if (r > 1.0) discard;
    float tip = smoothstep(0.88, 0.91, r) * (1.0 - smoothstep(0.96, 1.0, r));
    float a = mix(0.13, 0.05, smoothstep(0.1, 0.9, r)) + 0.10 * tip;
    // Light runs around the disc with the camera's rate, never quite even.
    float glint = 0.7 + 0.6 * pow(abs(cos(atan(vRay.y, vRay.x) - vPower.x)), 12.0);
    vec3 light = skyIrradiance(vec3(0.0, 1.0, 0.0)) / PI + vec3(0.0011, 0.0010, 0.0008) * uLampOn * uExposure;
    outColor = vec4(light * mix(vec3(0.10), vec3(0.72, 0.66, 0.42), tip) * glint * a, a) * own;
    return;
  }
  float r = vRay.x, sigma = 0.12 + r * vPower.y;
  float air = uHaze.x * exp(-max(vWorld.y, 0.0) / uHaze.y) * 2.2 + uHaze.z * exp(-max(vWorld.y - uFog.x, 0.0) / uHaze.w);
  vec3 V = (vWorld - uCam) / max(far, 0.1);
  // Light scattered toward the eye: brightest when the beam comes our way.
  float c = clamp(dot(vDir, -V), -1.0, 1.0), g = 0.74;
  float phase = 0.0796 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * c, 1.5) + 0.006;
  float drift = 0.74 + 0.52 * fbm(vWorld.xz * 0.05 + vec2(uTime * 0.07, 0.0) + vWorld.y * 0.12);
  float chord = 1.7725 * sigma / max(vRay.z, sigma / 60.0 + 0.02);
  float lum = vPower.x / (r * r + 2.0) * air * drift * phase * chord * exp(-vRay.y * vRay.y);
  lum *= exp(-r * air) * (1.0 - smoothstep(0.75, 1.0, r / vPower.z)) * exp(-far * air) * smoothstep(0.5, 6.0, far);
  outColor = vec4(vec3(1.02, 1.0, 0.92) * lum * uExposure * own, 0.0);
}
