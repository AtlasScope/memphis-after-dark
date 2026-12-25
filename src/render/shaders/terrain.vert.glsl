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
  // Streets, cars and walls stand on the measured ground, which this mesh misses by up to about a fifth of its
  // grid spacing. In depth alone it gives way as if it lay that much lower, except along the waterline.
  float give = (0.04 + 0.22 * length(modelMatrix[0].xyz)) * smoothstep(0.5, 3.0, w.y - uWaterLevel);
  // The share of the distance is the same all over a plane, so that corners behind the camera may take part: the
  // triangle one stands on would else not give way at all.
  vec3 ray = w - cameraPosition, up = normalize(n);
  gl_Position.z /= 1.0 + min(give * up.y / max(-dot(ray, up), 0.01 * length(ray) + 0.001), 0.4);
}
