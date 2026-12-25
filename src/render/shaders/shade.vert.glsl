#include <mad_vertex>
// The soft dark patch under something heavy that stands on the ground.
in vec4 aPlace; // middle, heading
in vec4 aForm;  // half width, half length, softness, strength
out vec3 vWorld;
out vec2 vAt;
flat out vec4 vForm;
void main() {
  vec2 q = vec2(position.x * 2.0 - 1.0, position.y) * (aForm.xy + aForm.z);
  float c = cos(aPlace.w), s = sin(aPlace.w);
  vWorld = aPlace.xyz + vec3(q.x * c - q.y * s, 0.035, q.x * s + q.y * c);
  vAt = q;
  vForm = aForm;
  gl_Position = toClip(vWorld);
}
