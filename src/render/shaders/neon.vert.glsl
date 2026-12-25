// One piece of glass tube or one bulb: a ribbon turned to the eye that covers everything within a radius of the line
// from one end to the other. A tube thinner than a pixel is drawn a pixel wide and paler, so it never breaks up.
#define MAD_NO_SHADE
#include <mad_surface>
#include <mad_vertex>
in vec4 aFrom; // millimetres from the middle of the sign; centimetres along the tube
in vec4 aTo;   // the same; radius in hundredths of a millimetre
in vec4 aKind; // sign, colour of the gas, program, phase
uniform vec3 uGas[GASES];
uniform float uCoarse; // pieces before this number are the simplified ones
uniform vec4 uReach;   // the simplified ones take over here; tubes give way to pictures between these two
uniform vec4 uGlass;
uniform float uHalo;   // width of the glare, in radii of the tube
out vec2 vP;           // metres along and across
flat out vec4 vTube;   // radius, length as seen, metres per pixel, light through glass and air, exposed
flat out vec4 vGas;    // colour of the gas; how far the glare reaches
out vec3 vDay;         // daylight on the glass, exposed
void main() {
  int row = int(aKind.x + 0.5);
  vec4 at = texelFetch(tSigns, ivec2(0, row), 0), state = texelFetch(tSigns, ivec2(1, row), 0);
  float ds = max(distance(uCam, at.xyz) - at.w, 0.0);
  bool simple = float(gl_InstanceID) < uCoarse;
  float fade = 1.0 - smoothstep(uReach.y, uReach.z, ds);
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  if (simple != (ds > uReach.x) || fade <= 0.0) return;
  vec3 a = at.xyz + aFrom.xyz * 0.001, b = at.xyz + aTo.xyz * 0.001;
  vec3 mid = (a + b) * 0.5, to = uCam - mid;
  float d = max(length(to), 0.05);
  if (mid.y < uClipY) return;
  vec3 v = to / d;
  vec3 ab = b - a;
  ab -= v * dot(ab, v);
  float len = length(ab);
  vec3 u = len > 1e-4 ? ab / len : normalize(cross(abs(v.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0), v));
  vec3 s = cross(v, u);
  float r = aTo.w * 1e-5, px = d * uPixel;
  float air = layerDepth(uCam.y, mid.y, uHaze.y, d) * uHaze.x + layerDepth(uCam.y - uFog.x, mid.y - uFog.x, uHaze.w, d) * uHaze.z;
  float on = state.x * powerAt(at.xz) * circuit(aKind.z, aKind.w, state.w);
  float light = uGlass.x * uExposure * on * fade * exp(-air) * mix(1.0, mix(0.03, 1.6, uBelong), uLens.a);
  vTube = vec4(r, len, px, light);
  vGas = vec4(uGas[int(aKind.y + 0.5)], light * uGlass.w > 0.03 ? clamp(uHalo * r, 3.5 * px, 48.0 * px) : 0.0);
  float hw = max(max(r, 0.55 * px) + px, vGas.w);
  vec3 w = (position.x < 0.0 ? a : b) + u * position.x * hw + s * position.y * hw;
  vP = vec2(position.x < 0.0 ? -hw : len + hw, position.y * hw);
  // The glass by day: pale, lit from the side the sun is on.
  vec3 n = normalize(v + s * position.y * 0.7);
  vDay = skyIrradiance(n) * 0.75;
  if (uKeyColor.g > 0.5) vDay += uKeyColor * uExposure * max(dot(n, uKeyDir), 0.0) * keyShadow(mid + v * 0.05, v) * uCloudShadow;
  vDay *= exp(-air);
  gl_Position = toClip(w + v * (0.012 + 0.0004 * d));
}
