// Equirectangular environment: sky, clouds, sun glow and an averaged ground, for reflections and ambient light.
#include <mad_common>
#include <mad_sky>
#include <mad_clouds>
uniform sampler2D tIrrPrev;
uniform vec3 uKeyDir, uKeyColor;
uniform float uCloudShadow;
in vec2 vUv;
out vec4 outColor;
void main() {
  float az = vUv.x * 2.0 * PI, el = (vUv.y - 0.5) * PI;
  vec3 d = vec3(cos(el) * sin(az), sin(el), -cos(el) * cos(az));
  vec3 c = skyRadiance(d) * uExposure;
  if (d.y > 0.0) {
    vec4 cl = cloudLayer(d);
    vec3 g = skyGlow(d) * uExposure;
    c = (c + g * 0.2) * cl.a + cl.rgb + g * 0.8;
  } else {
    vec3 E = uKeyColor * max(uKeyDir.y, 0.0) * uCloudShadow * uExposure + texture(tIrrPrev, vec2(0.5)).rgb * uEnvScale;
    vec3 ground = vec3(0.105, 0.10, 0.082) * E / PI + cityGlowAt(uCam.xz + d.xz * 400.0) * uExposure;
    c = mix(c, ground, (1.0 - smoothstep(-0.06, 0.0, d.y)));
  }
  outColor = vec4(min(c, vec3(400.0)), 1.0);
}
