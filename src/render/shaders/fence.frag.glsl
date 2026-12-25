#include <mad_surface>
// Chain link with posts and rails, drawn as what it covers of each pixel: a veil from afar, wires close by.
in vec3 vWorld;
in vec3 vRun;
out vec4 outColor;
float lines(float x, float period, float wide, float foot) {
  float f = max(foot, 1e-4) / period, w = wide / period;
  vec2 e = x / period + f * vec2(0.5, -0.5), k = floor(e + 0.5), q = w * k + clamp(e - k, -0.5 * w, 0.5 * w);
  return saturate((q.x - q.y) / f);
}
void main() {
  if (vWorld.y < uClipY) discard;
  vec2 p = vRun.xy;
  vec2 f = fwidth(p) + 1e-4;
  vec2 d = vec2(p.x + p.y, p.x - p.y);
  float link = 1.0 - (1.0 - lines(d.x, 0.075, 0.0055, f.x + f.y)) * (1.0 - lines(d.y, 0.075, 0.0055, f.x + f.y));
  float top = vRun.z;
  float mesh = link * step(p.y, top - 0.02);
  float post = lines(p.x, 3.05, 0.062, f.x);
  float rail = saturate((min(p.y + 0.5 * f.y, top) - max(p.y - 0.5 * f.y, top - 0.045)) / f.y) + saturate((0.06 - p.y) / f.y) * 0.5;
  float a = saturate(1.0 - (1.0 - mesh) * (1.0 - post) * (1.0 - saturate(rail)));
  // Beyond half a kilometre it is thinner than anything the eye makes out.
  a *= 1.0 - smoothstep(500.0, 900.0, length(uCam - vWorld));
  if (a < 0.004) discard;
  vec3 n = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
  if (dot(n, uCam - vWorld) < 0.0) n = -n;
  vec3 light = uKeyColor * uExposure * uCloudShadow * keyShadow(vWorld, n) * 0.45 + skyIrradiance(n) * 0.8;
  light += lampLight(lightTexel(vWorld.xz)) * uExposure * 0.5 * powerAt(vWorld.xz);
  vec3 c = applyAtmosphere(vec3(0.045, 0.046, 0.045) / PI * light, vWorld);
  outColor = vec4(c * a, a);
}
