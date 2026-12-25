// Flat things that glow or are lit by the signs: the painted boards behind the tubes, the wall, the pavement, light boxes,
// the rooms behind the shop windows, and a small picture of every sign for the distance and for wet asphalt.
#include <mad_sky>
#include <mad_vertex>
in vec2 aUv;
in vec3 aTint;
in vec4 aExtra;
in vec3 aNormal;
in vec4 aKind; // kind, switch, program, phase
uniform vec3 uOrigin;
uniform float uClipY, uPixel, uWet;
uniform vec4 uReach;
out vec2 vUv;
out vec3 vTint, vW, vN;
flat out vec4 vExtra;
flat out float vKind;
out float vOn;
#ifndef MIRROR
in float aPane; // number of a shop window
uniform highp sampler2D tSeen, tPictures; // see src/world/neon.panes.ts
flat out vec4 vSeen, vShine; // the signs this window mirrors, and how brightly each of them burns
#endif
const float BIAS[6] = float[6](0.07, 0.11, 0.0, 0.0, 0.0, 0.12);
void main() {
  int row = int(aKind.y + 0.5), kind = int(aKind.x + 0.5);
  vec4 at = texelFetch(tSigns, ivec2(0, row), 0), state = texelFetch(tSigns, ivec2(1, row), 0);
  vec3 w = position + uOrigin;
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  vec3 to = uCam - w;
  float d = max(length(to), 0.05);
  vOn = state.x * powerAt(kind == 3 ? w.xz : at.xz) * circuit(aKind.z, aKind.w, state.w);
  vUv = aUv;
  vTint = aTint;
  vExtra = aExtra;
  vKind = aKind.x;
  vN = aNormal;
#ifdef MIRROR
  if (vOn <= 0.0) return;
  // Mirrored about the street and laid onto it: the same place on the screen, at the depth of the asphalt.
  float floor_ = state.y + 0.02;
  if (kind != 5 || uCam.y < floor_ + 0.2) return;
  float ds = distance(uCam, at.xyz);
  vOn *= uWet * (1.0 - smoothstep(180.0, 320.0, ds));
  if (vOn <= 0.0) return;
  vec3 m = vec3(w.x, 2.0 * floor_ - w.y, w.z);
  vec3 p = uCam + (m - uCam) * (uCam.y - floor_) / (uCam.y - m.y);
  vW = p;
  // Grazing light is mirrored best.
  float c = (uCam.y - floor_) / max(distance(uCam, m), 0.1);
  vOn *= 0.03 + 0.97 * pow(max(1.0 - c, 0.0), 5.0);
  vTint *= step(0.0, dot(aNormal, uCam - m));
  vec3 q = p + (uCam - p) * 0.02;
  gl_Position = toClip(q);
#else
  vec4 shine = vec4(0.0), seen_ = vec4(-1.0);
  float ds = max(distance(uCam, at.xyz) - at.w, 0.0);
  if (kind == 5) {
    vOn *= smoothstep(uReach.y, uReach.z, ds) * (1.0 - smoothstep(uReach.w * 0.6, uReach.w, ds));
    if (dot(aNormal, to) <= 0.0) return;
  } else if (kind == 4) vOn *= 1.0 - smoothstep(uReach.y, uReach.z, ds); // the pictures hold the light boxes too
  else if (kind == 2) vOn *= 1.0 - smoothstep(700.0, 1100.0, d);
  else if (kind == 3) {
    int pane = int(aPane + 0.5);
    seen_ = texelFetch(tSeen, ivec2(pane, 0), 0);
    for (int k = 0; k < 4; k++) {
      if (seen_[k] < 0.0) continue;
      int i = int(seen_[k] + 0.5), sign_ = int(texelFetch(tPictures, ivec2(0, i), 0).w + 0.5);
      float run = texelFetch(tPictures, ivec2(2, i), 0).w;
      vec4 s = texelFetch(tSigns, ivec2(1, sign_), 0);
      shine[k] = s.x * powerAt(texelFetch(tSigns, ivec2(0, sign_), 0).xz) * circuit(floor(run / 256.0), mod(run, 256.0), s.w);
    }
    shine *= 1.0 - smoothstep(50.0, 75.0, d);
    vTint.z = aPane;
  }
  vSeen = seen_;
  vShine = shine;
  if (vOn + shine.x + shine.y + shine.z + shine.w <= 0.0) return;
  vW = w;
  // Everything is drawn a little nearer than it is: light boxes by less than the centimetre at which letters stand before
  // them, light on the ground where the line of sight is still a hand above it (aExtra.x), so that nothing swallows it and it
  // stays off the feet of walls and posts. From afar the ground is drawn more coarsely and can be a kerb higher.
  float rise = aExtra.x + 0.0012 * d + 0.2 * smoothstep(0.04, 0.09, d * uPixel);
  gl_Position = toClip(w + (kind == 2 ? to * min(rise / max(to.y, 0.01), 0.5) : to / d * min(kind == 4 ? min(0.0006 * d, 0.008) : BIAS[kind] + 0.0006 * d, 0.3 * d)));
#endif
}
