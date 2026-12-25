// Pavement of the airfield and the paint on it. src/workers/airfield.decode.ts lays out the corners.
#include <mad_vertex>
in vec4 aPos;  // world position, kind
in vec4 aWay;  // lines: direction across, signed half width, metres along; stains: place on the stand and its size
uniform vec3 uCam;
uniform float uPixel;
out vec3 vWorld;
out vec4 vWay;
flat out int vKind;
void main() {
  vec3 w = aPos.xyz;
  vKind = int(aPos.w + 0.5);
  vWay = aWay;
  vec3 view = w - uCam;
  float d = length(view);
  if (vKind >= 48) {
    // A line thinner than a pixel is drawn a pixel wide and paler, so it never breaks up into dots.
    float along = dot(view.xz, aWay.xy) / max(d, 0.01);
    float px = d * uPixel / sqrt(max(1.0 - along * along, 0.0009));
    float wide = aWay.z + min(0.75 * px, 6.0) * sign(aWay.z);
    w.xz += aWay.xy * wide;
    vWay.xy = vec2(wide, abs(aWay.z));
  }
  vWorld = w;
  gl_Position = toClip(w);
  if (vKind >= 16) {
    // Paint wins over the concrete it lies on, also where two triangles bend differently.
    float step = vKind < 48 ? 0.0 : (vKind >> 1) == 26 ? 0.5 : 1.0; // yellow lies on its black border
    vec4 q = toClip(w - view / max(d, 0.01) * min(0.03 + 0.02 * step + (0.0012 + 0.0003 * step) * d, 0.4 * d));
    gl_Position.z = q.z * clamp(gl_Position.w / q.w, 0.5, 2.0);
  }
}
