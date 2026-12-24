#include <mad_common>
#include <mad_sky>
#include <mad_clouds>
uniform mat3 uStarMat;
uniform float uPixel;
uniform float uGain;
in vec4 aStar;   // equatorial unit vector, visual magnitude
in vec3 aColor;
out vec2 vP;
out vec3 vCol;
void main() {
  vec3 d = aStar.xyz * uStarMat; // transpose multiply: equatorial back to world
  vP = position.xy * 1.6;
  vCol = vec3(0.0);
  if (d.y < 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  float airmass = 1.0 / (d.y + 0.08);
  float ext = pow(10.0, -0.4 * (0.16 + uHaze.x * 2500.0) * airmass);
  float illum = 2.54e-9 * pow(10.0, -0.4 * aStar.w) * ext;       // klx
  float tw = 1.0 + 0.55 * (1.0 - smoothstep(0.0, 0.55, d.y)) * sin(uTime * (7.0 + 5.0 * hash11(aStar.x * 917.0)) + aStar.y * 400.0);
  float cloud = cloudLayer(d).a;
  float size = 1.25 + clamp(1.6 - aStar.w * 0.35, 0.0, 2.2);      // pixels, bright stars bloom a little
  float omega = uPixel * uPixel * size * size * 2.2;
  vCol = aColor * illum / omega * tw * cloud * uExposure * uGain;
  vec4 c = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(d, 1.0);
  c.xy += position.xy * 1.6 * size * uPixel * vec2(projectionMatrix[0][0], projectionMatrix[1][1]) * c.w;
#ifdef USE_REVERSED_DEPTH_BUFFER
  c.z = 0.0;
#else
  c.z = c.w;
#endif
  gl_Position = c;
}
