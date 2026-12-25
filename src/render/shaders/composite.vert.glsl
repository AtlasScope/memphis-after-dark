// The last pass, and the eye's answer to the shade of a cloud: with most of the ground in view in shade, it opens wider.
#include <mad_sky>
uniform vec4 uGaze; // xy where the view points on the map, short when it looks down; z height above the ground; w stops for full shade
out vec2 vUv;
flat out float vOpen;

void main() {
  vUv = uv;
  gl_Position = vec4(position.xy, 1.0, 1.0);
  float sun = 1.0;
  if (uGaze.w > 0.0) {
    sun = 0.0;
    for (int i = 0; i < 12; i++) {
      float ring = float(i / 3), side = float(i % 3 - 1) * 0.35;
      // From a street corner 10 to 270 metres ahead, from the air out to six times the height.
      float away = 10.0 * pow(3.0, ring) + uGaze.z * pow(1.8, ring);
      sun += cloudShadeAt(uCam.xz + (uGaze.xy + side * vec2(-uGaze.y, uGaze.x)) * away) / 12.0;
    }
  }
  // Sun and shade in a fair mixture need no answer.
  vOpen = exp2(uGaze.w * clamp(1.0 - sun / 0.6, 0.0, 1.0));
}
