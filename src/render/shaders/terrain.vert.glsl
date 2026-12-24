#include <mad_vertex>
in vec4 aNormal;
uniform float uWaterLevel;
out vec3 vWorld;
out vec3 vNormal;
void main() {
  vec3 w = (modelMatrix * vec4(position.xyz, 1.0)).xyz * vec3(1.0, 1.0, -1.0);
  vec3 n = vec3(aNormal.x, 1.0 - abs(aNormal.x) - abs(aNormal.y), aNormal.y);
  vNormal = n;
  vWorld = w;
  gl_Position = toClip(w);
  // Streets, cars and walls stand on the measured ground, which a coarse mesh misses by up to a two-thousandth
  // of its tile. Yield to them in depth alone, except along the waterline.
  float give = (0.05 + 0.115 * length(modelMatrix[0].xyz)) * smoothstep(0.5, 3.0, w.y - uWaterLevel);
  vec4 low = toClip(w - vec3(0.0, give, 0.0));
  gl_Position.z = low.z * clamp(gl_Position.w / low.w, 0.5, 1.5);
}
