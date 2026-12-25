#include <mad_sky>
in vec3 vWorld;
in vec3 vAt;
flat in vec4 vKind;
uniform vec3 uKeyDir, uKeyColor;
uniform float uClipY, uCloudShadow, uPixel;
out vec4 outColor;
void main() {
  if (vWorld.y < uClipY) discard;
  float y = vAt.x, cover = 0.9;
  vec3 paint = vec3(0.30, 0.31, 0.32);
  if (vKind.x < 1.5) {
    // Three legs and the zigzag between them, seen from any side; far away only how much of it there is.
    float r = distance(vWorld, uCam) * uPixel / vKind.z;
    float cell = vAt.y / (vKind.z * 3.2), f = abs(fract(cell) * 2.0 - 1.0) * 2.0 - 1.0;
    float s = max(r, 0.02);
    float bars = max(1.0 - smoothstep(0.10, 0.10 + s, abs(y - f)), 1.0 - smoothstep(0.08, 0.08 + s, abs(fract(cell * 1.0 + 0.5) - 0.5) * 3.2));
    float legs = max(smoothstep(0.80 - s, 0.80, abs(y)), 1.0 - smoothstep(0.11, 0.11 + s, abs(y - 0.35 * sin(vKind.w * 3.0))));
    cover = mix(max(legs, bars * 0.9), 0.46, smoothstep(0.25, 0.8, r));
    // Seven bands of orange and white, orange at both ends.
    if (vKind.x < 0.5) paint = mod(floor(vAt.y / vKind.y * 7.0), 2.0) < 0.5 ? vec3(0.62, 0.11, 0.02) : vec3(0.72, 0.72, 0.70);
  }
  vec3 V = normalize(uCam - vWorld);
  vec3 n = normalize(vec3(V.x, 0.0, V.z) + vec3(V.z, 0.0, -V.x) * y * 0.8);
  vec3 lit = skyIrradiance(n) + uKeyColor * uExposure * uCloudShadow * (0.25 + 0.6 * max(dot(n, uKeyDir), 0.0));
  vec3 c = applyAtmosphere(paint / PI * lit, vWorld);
  float a = cover * vAt.z * mix(1.0, 0.25, uLens.w * (1.0 - uBelong));
  outColor = vec4(c * a, a);
}
