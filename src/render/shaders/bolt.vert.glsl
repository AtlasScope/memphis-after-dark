// A lightning channel: straight pieces drawn as ribbons a few pixels wide, whatever their distance.
#include <mad_sky>
#include <mad_vertex>
in vec4 aFrom; // east, up, south, brightness
in vec4 aTo;
uniform float uPixel, uClipY, uPower;
out vec2 vP;
out vec3 vL;
void main() {
  vec4 a = projectionMatrix * viewMatrix * vec4(bend(aFrom.xyz), 1.0), b = projectionMatrix * viewMatrix * vec4(bend(aTo.xyz), 1.0);
  float glow = mix(aFrom.w, aTo.w, position.x);
  vec3 w = mix(aFrom.xyz, aTo.xyz, position.x);
  if (a.w < 1.0 || b.w < 1.0 || uPower <= 0.0 || w.y < uClipY) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vec2 px = uPixel * vec2(projectionMatrix[0][0], projectionMatrix[1][1]); // half screen heights per pixel
  vec2 along = (b.xy / b.w - a.xy / a.w) / px;
  along /= max(length(along), 1e-3);
  float wide = mix(0.9, 1.8, saturate(glow)) + 1.5 / (length(uCam - w) * uPixel);
  vec4 c = mix(a, b, position.x);
  c.xy += (vec2(-along.y, along.x) * position.y + along * (position.x * 2.0 - 1.0) * 0.5) * wide * px * c.w;
  gl_Position = c;
  vP = vec2(position.y, 0.0);
  float d = length(uCam - w);
  float airM = layerDepth(uCam.y, w.y, uHaze.y, d) * uHaze.x + layerDepth(uCam.y - uFog.x, w.y - uFog.x, uHaze.w, d) * uHaze.z;
  vL = vec3(0.80, 0.86, 1.0) * uPower * glow * exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * d + airM) * 0.6);
}
