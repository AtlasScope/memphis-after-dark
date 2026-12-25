// A light seen as a point: its luminous intensity is spread over a small disc of pixels, so the
// brightness reaching the eye is right at any distance and distant lamps do not shimmer.
#include <mad_sky>
#include <mad_vertex>
in vec4 aPlace;  // east, up, south (world metres), radius of the luminous part
in vec4 aGlow;   // linear colour x intensity in kcd (rgb), share visible from outside the beam
in vec4 aBeam;   // beam axis (unit, world), cosine of the half angle; w < -1 means every direction
in vec4 aBlink;  // period s (0 steady), duty 0..1, phase 0..1, switch: 0 always, 1 with street lamps, 2 with building power
uniform float uPixel;
uniform float uLampOn, uWindowLevel, uClipY;
out vec2 vP;
out vec3 vL;
out float vCore;
void main() {
  vec3 w = aPlace.xyz;
  vec3 toCam = uCam - w;
  float d = max(length(toCam), 0.5);
  vec3 v = toCam / d;
  float on = 1.0;
  if (aBlink.x > 0.0) {
    float ph = fract(uTime / aBlink.x + aBlink.z);
    on = smoothstep(0.0, 0.04, ph) * (1.0 - smoothstep(aBlink.y, aBlink.y + 0.06, ph));
  }
  if (aBlink.w > 1.5) on *= uWindowLevel * powerAt(w.xz);
  else if (aBlink.w > 0.5) on *= saturate(uLampOn * 1.6 - 0.6 * hash12(w.xz)) * powerAt(w.xz);
  float c = dot(v, aBeam.xyz);
  // A narrow beam has narrow edges, too.
  float slim = 1.0 - aBeam.w;
  float beam = aBeam.w < -1.0 ? 1.0 : mix(aGlow.w, 1.0, smoothstep(aBeam.w - min(0.18, 0.9 * slim), aBeam.w + min(0.1, 0.5 * slim), c));
  float size = aPlace.w / (d * uPixel);          // radius in pixels
  float r = max(size, 1.15) + 0.6;
  float px = r * uPixel * d;
  vec3 power = aGlow.rgb * beam * on;
  // Intensity over projected area gives luminance; the disc profile below integrates to about 0.46 of a full disc.
  vec3 L = power / (PI * px * px * 0.46);
  float airM = layerDepth(uCam.y, w.y, uHaze.y, d) * uHaze.x + layerDepth(uCam.y - uFog.x, w.y - uFog.x, uHaze.w, d) * uHaze.z;
  L *= exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * d + airM)) * uExposure;
  // Under the lens, lights of other channels sink away.
  L *= mix(1.0, mix(0.03, 1.6, uBelong), uLens.a);
  vL = L;
  vP = position.xy;
  vCore = size / r;
  vec3 b = bend(w) + v * min(0.6 + aPlace.w, d * 0.5);
  vec4 clip = projectionMatrix * viewMatrix * vec4(b, 1.0);
  vec2 ndc = vec2(2.0 * r * uPixel) * vec2(projectionMatrix[0][0], projectionMatrix[1][1]) * 0.5;
  clip.xy += position.xy * ndc * clip.w;
  if (max(L.r, max(L.g, L.b)) < 2e-4 || w.y < uClipY) clip = vec4(2.0, 2.0, 2.0, 1.0);
  gl_Position = clip;
}
