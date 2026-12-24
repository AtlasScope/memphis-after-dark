// The visible sky: atmosphere, sun, moon, stars, city glow and clouds.
#include <mad_common>
#include <mad_atmosphere>
#include <mad_sky>
#include <mad_clouds>
uniform sampler2D tTransmittance;
uniform sampler2D tMoon;
uniform vec3 uSunDir, uMoonDir, uSunE;
uniform vec4 uMoonInfo;   // x angular radius, y visual gain, z illumination, w unused
uniform vec3 uMoonRight;  // orientation of the lunar disc
uniform mat3 uStarMat;    // world to equatorial
uniform float uMilky;
uniform vec4 uFlash;      // xyz direction of lightning, w intensity
in vec3 vDir;
out vec4 outColor;

vec3 sunDisc(vec3 d) {
  float c = dot(d, uSunDir);
  const float R = 0.004654;
  float ang = acos(min(c, 1.0));
  if (ang > R * 1.2 || uSunDir.y < -0.03) return vec3(0.0);
  float mu = sqrt(max(0.0, 1.0 - (ang / R) * (ang / R)));
  float edge = 1.0 - smoothstep(R * 0.96, R * 1.04, ang);
  vec3 limb = pow(vec3(max(mu, 1e-3)), vec3(0.397, 0.503, 0.652));
  float r = RG + max(uCam.y, 0.0) * 0.001;
  vec3 T = texture(tTransmittance, transmittanceUv(r, d.y)).rgb;
  return uSunE / 6.8e-5 * T * limb * edge;
}
vec4 moonDisc(vec3 d) {
  float c = dot(d, uMoonDir);
  float R = uMoonInfo.x;
  if (c < cos(R * 1.15)) return vec4(0.0);
  vec3 up = cross(uMoonDir, uMoonRight);
  vec2 p = vec2(dot(d, uMoonRight), dot(d, up)) / sin(R);
  float r2 = dot(p, p);
  float edge = 1.0 - smoothstep(0.94, 1.04, sqrt(r2));
  vec3 n = normalize(uMoonRight * p.x + up * p.y - uMoonDir * sqrt(max(0.0, 1.0 - r2)));
  float lit = smoothstep(-0.03, 0.12, dot(n, uSunDir));
  vec2 uv = vec2(0.5 + asin(clamp(p.x / sqrt(max(1e-3, 1.0 - p.y * p.y)), -1.0, 1.0)) / (2.0 * PI), 0.5 + asin(clamp(p.y, -1.0, 1.0)) / PI);
  float tex = texture(tMoon, uv).r;
  float r = RG + 0.05;
  vec3 T = texture(tTransmittance, transmittanceUv(r, max(d.y, 0.0))).rgb;
  float alb = 0.35 + 1.15 * tex;
  return vec4(T * alb * (lit * 4.2 + 0.0006) * edge, edge);
}
void main() {
  vec3 d = normalize(vDir);
  vec3 sky = skyRadiance(d) * uExposure;
  if (d.y < -0.02) { outColor = vec4(sky, 1.0); return; }
  float airmass = 1.0 / (max(d.y, 0.0) + 0.15 * pow(max(93.885 - degrees(acos(clamp(d.y, 0.0, 1.0))), 1.0), -1.253));
  // Milky Way band in galactic latitude, faint enough to need a dark city.
  vec3 eq = uStarMat * d;
  const vec3 GP = vec3(-0.8677, -0.1981, 0.4560); // north galactic pole, equatorial
  const vec3 GC = vec3(-0.0549, -0.8734, -0.4839);
  float gb = dot(eq, GP);
  float gl = dot(eq, GC);
  float band = exp(-gb * gb * 26.0) * (0.45 + 0.9 * smoothstep(-0.4, 1.0, gl));
  vec2 gp = vec2(atan(dot(eq, cross(GP, GC)), gl) * 3.0, gb * 9.0);
  float dust = smoothstep(0.28, 0.75, fbm(gp * 1.7 + 4.0) + abs(gb) * 1.8);
  vec3 milky = vec3(0.85, 0.92, 1.0) * band * (0.35 + 0.65 * dust) * (0.7 + 0.6 * fbm(gp * 6.0)) * uMilky * exp(-0.18 * airmass);
  sky += (milky + vec3(0.7, 1.0, 0.85) * 1.6e-7 * min(airmass, 4.0)) * uExposure;
  vec3 glow = skyGlow(normalize(vec3(d.x, max(d.y, 0.0), d.z))) * uExposure;
  vec4 m = moonDisc(d);
  sky = sky + m.rgb * uMoonInfo.y * uExposure;
  sky += min(sunDisc(d) * uExposure, vec3(4000.0));
  vec4 cl = cloudLayer(normalize(vec3(d.x, max(d.y, 0.004), d.z)));
  // Most of the city's glow hangs in the lowest kilometre, in front of the clouds.
  sky = (sky + glow * 0.2) * cl.a + cl.rgb + glow * 0.8;
  if (uFlash.w > 0.0) {
    float f = pow(max(dot(d, uFlash.xyz), 0.0), 14.0) + 0.05;
    sky += vec3(0.72, 0.8, 1.0) * uFlash.w * f * (0.15 + (1.0 - cl.a));
  }
  outColor = vec4(lens(sky), 1.0);
}
