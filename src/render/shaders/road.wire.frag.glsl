#include <mad_lightmap>
uniform vec3 uKeyDir, uKeyColor;
uniform float uCloudShadow, uClipY, uPixel;
#include <wire_light>
in vec3 vWorld;
in vec3 vAlong;
in vec3 vPlace;
flat in vec2 vRod;
out vec4 outColor;

void main() {
  if (vWorld.y < uClipY) discard;
  float cover = coverOf(vPlace.x, plain(vRod.x / vPlace.z)) * vRod.y;
  if (cover < 0.0015) discard;
  // Copper gone brown, with the bright line that the pantograph rubs into it; arms wear the green of the poles.
  bool arm = vRod.x > 0.02;
  vec3 albedo = arm ? vec3(0.084, 0.166, 0.142) : vRod.x < 0.008 ? vec3(0.105, 0.078, 0.058) : vec3(0.10);
  vec3 V = normalize(uCam - vWorld);
  vec3 c = cylinder(albedo, arm ? 0.05 : 0.14, arm ? 0.3 : 0.14, normalize(vAlong), V, cloudShadeAt(vWorld.xz));
  if (uLampLevel > 0.0) {
    vec3 lm = lightMapAt(vWorld.xz);
    c += albedo / PI * (lm.r * uLampLevel * uLampColor + lm.g * uWarmLevel * vec3(1.0, 0.78, 0.52)) * 0.4 * powerAt(vWorld.xz) * uExposure;
  }
  outColor = vec4(applyAtmosphere(c, vWorld) * cover, cover);
}
