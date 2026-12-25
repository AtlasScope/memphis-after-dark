#include <mad_vertex>
// Radio masts and their guy ropes: strips that turn to the camera, never thinner than a pixel but paler instead.
in vec4 aFrom;  // lower end, half width
in vec4 aTo;    // upper end, half width
in vec2 aKind;  // 0 painted mast, 1 bare steel mast, 2 rope; metres above the ground at the lower end
uniform vec3 uCam;
uniform float uPixel;
out vec3 vWorld;
out vec3 vAt;   // across -1..1, metres along, cover
flat out vec4 vKind; // kind, length, half width, sideways to the camera
void main() {
  vec3 a = aFrom.xyz, b = aTo.xyz, axis = normalize(b - a);
  vec3 w = mix(a, b, position.x);
  float wide = mix(aFrom.w, aTo.w, position.x);
  vec3 side = cross(axis, normalize(w - uCam));
  side /= max(length(side), 1e-3);
  float px = distance(w, uCam) * uPixel * 0.6, drawn = max(wide, px);
  // Ropes hang a little.
  if (aKind.x > 1.5) w.y -= 4.0 * position.x * (1.0 - position.x) * 0.012 * distance(a, b);
  w += side * position.y * drawn;
  vWorld = w;
  vAt = vec3(position.y, position.x * distance(a, b) + aKind.y, wide / drawn);
  vKind = vec4(aKind.x, distance(a, b), wide, atan(side.z, side.x));
  gl_Position = toClip(w);
}
