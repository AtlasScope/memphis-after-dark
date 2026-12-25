// The lights of all signals as points, from where their glass is smaller than a pixel. The same optics as light.vert.glsl;
// which lamp burns stands in tPhase, see src/world/roads/Signs.ts.
#include <mad_sky>
#include <mad_vertex>
in vec4 aPlace;   // east, up, south of the middle lamp; the direction it speaks to, radians from east to north
in float aSignal; // texel of its light
uniform sampler2D tPhase;
uniform vec2 uTake; // metres over which the points take over from the mesh
uniform float uPixel, uClipY;
out vec2 vP;
out vec3 vL;
out float vCore;
void main() {
  int k = int(aSignal + 0.5);
  vec3 lit = texelFetch(tPhase, ivec2(k % 256, k / 256), 0).rgb;
  float all = lit.r + lit.g + lit.b;
  vec3 w = aPlace.xyz + vec3(0.0, 0.357 * (lit.r - lit.b) / max(all, 0.01), 0.0);
  vec3 toCam = uCam - w;
  float d = max(length(toCam), 0.5);
  vec3 v = toCam / d;
  // LED modules of 300 mm: about 400 cd ahead and a little down, next to nothing behind the hood.
  float c = dot(v, vec3(cos(aPlace.w), 0.0, -sin(aPlace.w)));
  float beam = 0.006 + 0.994 * smoothstep(0.55, 0.98, c) * (1.0 - 0.9 * smoothstep(0.05, 0.4, v.y));
  vec3 power = (vec3(4.2, 0.13, 0.05) * lit.r * 0.4 + vec3(2.2, 0.72, 0.03) * lit.g * 0.8 + vec3(0.05, 1.32, 0.38) * lit.b * 0.45) * beam;
  power *= powerAt(w.xz) * smoothstep(uTake.x, uTake.y, d);
  float size = 0.15 / (d * uPixel);
  float r = max(size, 1.15) + 0.6;
  float px = r * uPixel * d;
  vec3 L = power / (PI * px * px * 0.46);
  float airM = layerDepth(uCam.y, w.y, uHaze.y, d) * uHaze.x + layerDepth(uCam.y - uFog.x, w.y - uFog.x, uHaze.w, d) * uHaze.z;
  L *= exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * d + airM)) * uExposure;
  L *= mix(1.0, mix(0.03, 1.6, uBelong), uLens.a);
  vL = L;
  vP = position.xy;
  vCore = size / r;
  vec4 clip = projectionMatrix * viewMatrix * vec4(bend(w) + v * min(0.75, d * 0.5), 1.0);
  clip.xy += position.xy * vec2(2.0 * r * uPixel) * vec2(projectionMatrix[0][0], projectionMatrix[1][1]) * 0.5 * clip.w;
  if (max(L.r, max(L.g, L.b)) < 2e-4 || w.y < uClipY) clip = vec4(2.0, 2.0, 2.0, 1.0);
  gl_Position = clip;
}
