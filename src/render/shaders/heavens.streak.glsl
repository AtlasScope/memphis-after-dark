// A point of light and the way it has just come: a soft dot of `size` pixels at one direction, and a band back to another.
#include <mad_common>
#include <mad_sky>
#include <mad_clouds>
uniform float uPixel;
uniform vec3 uEye;  // the faintest magnitude the eye makes out in this sky, how bright the picture shows that, how fine its pixels are
out vec3 vP;     // pixels back along the band, pixels across it, size of the dot
out vec3 vLen;   // length of the band, how much of it is motion within one frame, and how far the glare reaches in sizes of the dot
out vec3 vSeen;  // light as the eye gets it
out vec3 vMade;  // light added to make it visible

void nowhere() { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vP = vec3(0.0, 0.0, 1.0); vLen = vSeen = vMade = vec3(0.0); }

/** What clouds and ground fog leave of a light in the sky. */
float through(vec3 d) {
  float fog = uHaze.z * uHaze.w * exp(-max(uCam.y - uFog.x, 0.0) / uHaze.w);
  return cloudLayer(d).a * exp(-fog / max(d.y, 0.01));
}

/** `blur` is the share of the way between tail and head that passes in one frame. False when it is behind the camera. */
bool streak(vec3 head, vec3 tail, float size, float blur, float reach) {
  mat4 look = projectionMatrix * mat4(mat3(viewMatrix));
  vec4 a = look * vec4(head, 1.0), b = look * vec4(tail, 1.0);
  if (min(a.w, b.w) < 0.02) return false;
  vec2 px = uPixel * vec2(projectionMatrix[0][0], projectionMatrix[1][1]);
  vec2 from = a.xy / (a.w * px), back = b.xy / (b.w * px) - from;
  float len = length(back), far = reach * size;
  vec2 way = len > 0.01 ? back / len : vec2(1.0, 0.0);
  vP = vec3(position.x > 0.0 ? len + far : -far, position.y * far, size);
  vLen = vec3(len, len * blur, reach);
  gl_Position = vec4((from + way * vP.x + vec2(-way.y, way.x) * vP.y) * px * a.w, 0.0, a.w);
#ifndef USE_REVERSED_DEPTH_BUFFER
  gl_Position.z = a.w;
#endif
  return true;
}

/** How strong the added light may be: under the lens on one channel all else is quiet. */
float added() { return 1.0 - 0.75 * uLens.a; }

/**
 * Light of `lux` in the picture, drawn out by its motion within the frame. The camera spreads it over the dot. The eye adds
 * light up over a patch of the sky that is often wider, ten minutes of arc at night: what it can see in this sky must not
 * drown in a small picture. So a light at the limit of the eye gets `uEye.y`, and brighter ones more.
 */
vec3 shine(vec3 lux, float size) {
  float sum = max(dot(lux, vec3(0.2126, 0.7152, 0.0722)), 1e-20), wide = 2.0 * size + 1.4 * vLen.y;
  float above = uEye.x + 1.0857 * log(sum / 2.54e-9); // magnitudes above the limit
  float eye = uEye.y * pow(10.0, RISE * above) * smoothstep(-0.7, 0.3, above) * 2.0 * size / wide;
  return lux / sum * max(sum * uExposure / (uPixel * uPixel * size * wide), eye);
}
