// The dark under somebody's feet, and at night the soft shadow that falls away from the brighter side of the street.
#include <mad_sky>
#include <mad_lightmap>
#include <mad_vertex>
uniform highp usampler2D tList;
uniform highp sampler2D tPeople;
uniform float uPixel, uNight;
out vec2 vAt;         // metres along the shadow and across it
out vec3 vWorld;
flat out vec4 vShade; // how dark the contact is, how far the feet are above the ground; how dark the shadow of the lamps, its length

float bright(vec2 xz) { vec4 a = lightTexel(xz); return dot(lampLight(a), vec3(0.3, 0.6, 0.1)) + warmLight(a); }

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  int slot = int(texelFetch(tList, ivec2(gl_InstanceID & 255, gl_InstanceID >> 8), 0).r);
  ivec2 row = ivec2((slot & 255) * 5, slot >> 8);
  vec4 place = texelFetch(tPeople, row, 0), body = texelFetch(tPeople, row + ivec2(2, 0), 0), stance = texelFetch(tPeople, row + ivec2(4, 0), 0);
  // Seen from above, so the corners run against the clock there
  vec2 c = vec2(gl_VertexID == 2 || gl_VertexID > 3 ? 1.0 : -1.0, gl_VertexID == 1 || gl_VertexID == 2 || gl_VertexID == 4 ? 1.0 : -1.0);
  // On a bench or a bicycle the ground is farther away, and the shadow softer
  float high = clamp(stance.z, 0.0, 1.0), wide = mix(0.62, 0.9, high) * body.y, dark = 0.0, reach = 0.0;
  vec2 way = vec2(1.0, 0.0);
  if (uLampLevel > 0.0) {
    vec2 slope = vec2(bright(place.xz + vec2(4.0, 0.0)) - bright(place.xz - vec2(4.0, 0.0)), bright(place.xz + vec2(0.0, 4.0)) - bright(place.xz - vec2(0.0, 4.0)));
    float here = bright(place.xz), steep = length(slope) / (here * 2.0 + length(slope) + 1e-5);
    way = length(slope) > 1e-6 ? -normalize(slope) : way;
    dark = 0.6 * smoothstep(0.02, 0.35, steep) * uNight * body.w;
    reach = mix(0.9, 2.3, smoothstep(0.05, 0.7, steep)) * body.y;
  }
  vec2 at = vec2(c.x < 0.0 ? -wide : max(wide, reach), c.y * wide);
  vAt = at;
  vShade = vec4(body.w * mix(1.0, 0.5, high), wide, dark, max(reach, 0.01));
  vec2 flat_ = way * at.x + vec2(-way.y, way.x) * at.y;
  vec3 w = place.xyz + vec3(flat_.x, 0.012, flat_.y);
  vWorld = w;
  vec3 v = uCam - w;
  float d = length(v);
  gl_Position = projectionMatrix * viewMatrix * vec4(bend(w) + v / d * min(d * 0.01 + 0.015, 0.8), 1.0);
}
