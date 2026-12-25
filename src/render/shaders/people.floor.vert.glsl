// The dark under somebody's feet.
#include <mad_sky>
#include <mad_vertex>
uniform highp usampler2D tList;
uniform highp sampler2D tPeople;
uniform float uPixel;
out vec2 vAt;
out vec3 vWorld;
flat out vec2 vShade; // how dark, how wide

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  int slot = int(texelFetch(tList, ivec2(gl_InstanceID & 255, gl_InstanceID >> 8), 0).r);
  ivec2 row = ivec2((slot & 255) * 5, slot >> 8);
  vec4 place = texelFetch(tPeople, row, 0), body = texelFetch(tPeople, row + ivec2(2, 0), 0), stance = texelFetch(tPeople, row + ivec2(4, 0), 0);
  // Seen from above, so the corners run against the clock there
  vec2 c = vec2(gl_VertexID == 2 || gl_VertexID > 3 ? 1.0 : -1.0, gl_VertexID == 1 || gl_VertexID == 2 || gl_VertexID == 4 ? 1.0 : -1.0);
  // On a bench or a bicycle the ground is farther away, and the shadow softer
  float high = clamp(stance.z, 0.0, 1.0), wide = mix(0.62, 0.9, high) * body.y;
  vAt = c;
  vShade = vec2(body.w * mix(1.0, 0.5, high), high);
  vec3 w = place.xyz + vec3(c.x * wide, 0.012, c.y * wide);
  vWorld = w;
  vec3 v = uCam - w;
  float d = length(v);
  gl_Position = projectionMatrix * viewMatrix * vec4(bend(w) + v / d * min(d * 0.01 + 0.015, 0.8), 1.0);
}
