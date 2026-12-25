// Lanes as lines of light, see src/workers/traffic.ribbons.ts. A quad from point to point, always turned to the eye and never
// thinner than a pixel. traffic.light.glsl comes before this file.
#include <mad_sky>
#include <mad_vertex>
uniform highp usampler2D tLines;
uniform vec2 uTide[6]; // vehicles an hour for one of the average day, and how much more come in than go out
uniform vec2 uLevel;   // share of the light that comes from the lines, downtown and outside
uniform vec2 uDark;    // height of the sun in degrees, 1 when rain or fog make everybody switch on the lamps
uniform vec2 uNow;     // hours of the day, seconds that this picture is exposed
uniform float uPixel, uClipY, uWet;
out vec2 vAcross;      // -1 to 1 across the line, and half its width in metres
out vec3 vL;
out vec3 vRun;         // place, in lengths that a vehicle covers during this picture; how uneven the light is
flat out float vLane;  // a number of its own for each lane
const vec2 CORNER[6] = vec2[6](vec2(0.0, -1.0), vec2(1.0, -1.0), vec2(1.0, 1.0), vec2(0.0, -1.0), vec2(1.0, 1.0), vec2(0.0, 1.0));

float dense(uint w) { return exp2(float((w >> 13) & 4095u) / 200.0 - 14.0); }

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  vAcross = vec2(0.0, 1.0); vL = vec3(0.0); vRun = vec3(0.0); vLane = 0.0;
  int i = gl_VertexID / 6;
  vec2 corner = CORNER[gl_VertexID % 6];
  uvec4 a = texelFetch(tLines, ivec2(i & 1023, i >> 10), 0);
  if ((a.w & 1u) == 0u) return;
  uvec4 b = texelFetch(tLines, ivec2((i + 1) & 1023, (i + 1) >> 10), 0);
  float level = (a.w & 16u) != 0u ? uLevel.x : uLevel.y;
  // Lamps go on one after the other while it gets dark
  float lit = uDark.y > 0.5 ? 1.0 : clamp((3.0 - uDark.x) / 7.0, 0.0, 1.0);
  int tide = int((a.w >> 1) & 7u);
  float many = uTide[tide].x * (1.0 + (float((a.w >> 5) & 255u) / 127.0 - 1.0) * uTide[tide].y) * level * lit;
  if (many <= 0.0) return;
  vec3 p = uintBitsToFloat(a.xyz), q = uintBitsToFloat(b.xyz), ahead = normalize(q - p);
  vec3 w = (corner.x > 0.0 ? q : p) + vec3(0.0, 0.7, 0.0);
  many *= dense(corner.x > 0.0 ? b.w : a.w);
  vec3 toCam = uCam - w;
  float d = max(length(toCam), 0.5);
  vec3 v = toCam / d, right = normalize(cross(ahead, vec3(0.0, 1.0, 0.0))), aside = cross(v, ahead);
  float slant = max(length(aside), 0.03);
  vec3 own = vec3(dot(v, right), dot(v, cross(right, ahead)), -dot(v, ahead));
  vec3 power = 2.0 * mix(headlamp(own, true, 0.0), headlamp(own, true, 0.05), 0.55) + 2.0 * taillamp(own, true, false) + pool(v.y, uWet);

  float half_ = max(0.95, 1.5 * uPixel * d);
  float airM = layerDepth(uCam.y, w.y, uHaze.y, d) * uHaze.x + layerDepth(uCam.y - uFog.x, w.y - uFog.x, uHaze.w, d) * uHaze.z;
  // Light of a metre of road, spread over the width of the line as the eye sees it
  vec3 L = power * many / (half_ * slant) * exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * d + airM)) * uExposure;
  L *= mix(1.0, mix(0.03, 1.6, uBelong), uLens.a);
  if (w.y < uClipY) return;
  vL = L;
  vAcross = vec2(corner.y, half_);
  vLane = fract(float(a.w >> 5) * 0.754877666);
  float stretch = clamp((tide == 0 ? 12.0 : 27.0) * uNow.y, 60.0, 2500.0);
  vRun = vec3(w.xz / stretch, min(0.75, 0.9 / sqrt(max(many * stretch, 0.1))));
  gl_Position = toClip(w + v * min(0.8, d * 0.5) + aside / slant * half_ * corner.y);
}
