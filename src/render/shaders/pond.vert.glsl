// A circle of light on the ground. Its area says how much is used around its middle.
#include <mad_vertex>
in vec4 aPond;  // middle: east, up, south; radius in metres
in float aPhase;
out vec2 vAt;
flat out vec2 vPond; // phase, how much of it shows
void main() {
  // Room for the soft rim, more of it for small ones
  float room = 1.04 + 20.0 / max(aPond.w, 20.0);
  vAt = position.xy * room;
  // From the street a circle would only lie in the way; it comes in as the eye rises above the roofs
  vPond = vec2(aPhase, smoothstep(50.0, 260.0, cameraPosition.y - aPond.y));
  gl_Position = projectionMatrix * viewMatrix * vec4(bend(aPond.xyz + vec3(vAt.x, 0.0, vAt.y) * aPond.w), 1.0);
  if (aPond.w < 5.0 || vPond.y <= 0.0) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}
