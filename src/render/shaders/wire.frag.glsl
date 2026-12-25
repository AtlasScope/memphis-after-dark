#include <mad_lightmap>
uniform vec3 uKeyDir, uKeyColor;
uniform float uCloudShadow, uClipY, uPixel;
#include <wire_light>
in vec3 vWorld;
in vec3 vAlong;
in vec3 vPlace;
flat in vec4 vEnds;
flat in ivec2 vKind;
flat in vec2 vLoad;
out vec4 outColor;
const float RADIUS[8] = float[8](0.0145, 0.0150, 0.0058, 0.0070, 0.0085, 0.0230, 0.0120, 0.0160);

void main() {
  if (vWorld.y < uClipY) discard;
  float r = RADIUS[vKind.x], s = vPlace.y, px = vPlace.z;
  vec3 albedo = vec3(0.155, 0.158, 0.16); // aluminium gone dull, which still flashes where it mirrors the sun
  float shine = 0.17, spread = 0.12;
  if (vKind.x == 2) { albedo = vec3(0.13); shine = 0.11; }
  else if (vKind.x == 4) { albedo = vec3(0.12); shine = 0.10; spread = 0.2; }
  else if (vKind.x == 5) { albedo = vec3(0.028); shine = 0.035; spread = 0.16; }
  float rest = min(vEnds.y > 0.0 ? s - vEnds.y : 1e3, vEnds.z > 0.0 ? vEnds.x - s - vEnds.z : 1e3);
  if (rest < 0.0) {
    // A string of discs, 15 cm apart
    float disc = abs(fract(s / 0.146) - 0.5) * 2.0, fine = saturate(1.6 - px / 0.05);
    r = mix(0.085, mix(0.127, 0.05, smoothstep(0.35, 0.75, disc)), fine);
    albedo = vec3(0.20, 0.17, 0.155);
    shine = 0.10; spread = 0.25;
  }
  // The eye tells finer lines apart than a screen does, so what is thinner than a pixel is drawn up to 1.7 times as wide:
  // then a wire stays as plain against the sky as it is to somebody who stands there
  float wide = r / px;
  wide *= mix(clamp(uPixel / 0.00038, 1.0, 1.7), 1.0, smoothstep(0.15, 0.6, wide));
  float cover = coverOf(vPlace.x, wide) * vLoad.y;
  if (cover < 0.0015) discard;
  vec3 V = normalize(uCam - vWorld), T = normalize(vAlong);
  vec3 c = cylinder(albedo, shine, spread, T, V, cloudShadeAt(vWorld.xz));
  if (uLampLevel > 0.0) {
    vec3 lm = lightMapAt(vWorld.xz);
    float under = 1.0 - smoothstep(6.5, 12.0, vEnds.w);
    c += albedo / PI * (lm.r * uLampLevel * uLampColor + lm.g * uWarmLevel * vec3(1.0, 0.78, 0.52)) * (0.35 * under + 0.03) * powerAt(vWorld.xz) * uExposure;
  }
  outColor = vec4(applyAtmosphere(c, vWorld) * cover, cover);
}
