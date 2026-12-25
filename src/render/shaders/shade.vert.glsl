#include <mad_vertex>
// The soft dark patch under something heavy that stands on the ground.
in vec4 aPlace; // middle, heading
in vec4 aForm;  // half width, half length, softness, strength
in vec3 aTilt;  // rise of the ground towards the east and the south; how much wider the rear end is than the middle
uniform vec3 uCam;
out vec3 vWorld;
out vec2 vAt;
flat out vec4 vForm;
flat out float vTaper;
void main() {
  vec2 q = vec2(position.x * 2.0 - 1.0, position.y) * (aForm.xy * vec2(1.0 + abs(aTilt.z), 1.0) + aForm.z);
  float c = cos(aPlace.w), s = sin(aPlace.w);
  vec2 flat_ = vec2(q.x * c - q.y * s, q.x * s + q.y * c);
  vWorld = aPlace.xyz + vec3(flat_.x, 0.035 + dot(aTilt.xy, flat_), flat_.y);
  vAt = q;
  vForm = aForm;
  vTaper = aTilt.z;
  // Aprons are folded towards their drains. Drawn a little nearer along the line of sight, a flat patch clears the folds.
  vec3 view = uCam - vWorld;
  float far = length(view);
  gl_Position = toClip(vWorld + view / far * min(min((0.14 + min(0.004 * far, 0.8)) / max(view.y / far, 0.03), 2.5 + 0.02 * far), far * 0.3));
}
