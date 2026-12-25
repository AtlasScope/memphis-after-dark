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
  vec3 ray = w - cameraPosition, up = normalize(n);
  float d = max(length(ray), 0.01);
  vec4 low = toClip(w + ray / d * min(give * up.y / max(-dot(ray, up) / d, 0.01), 0.4 * d));
  if (gl_Position.w > 0.0) gl_Position.z = low.z / low.w * gl_Position.w;
}
