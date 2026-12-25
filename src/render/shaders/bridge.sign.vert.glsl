#include <mad_vertex>
in float aLit; // light after dark against that on a sign over the road
out vec3 vWorld;
out vec3 vNormal;
out vec2 vUv;
flat out float vLit;
void main() {
  vLit = aLit;
  vWorld = position;
  vNormal = normal;
  vUv = uv;
  gl_Position = toClip(position);
}
