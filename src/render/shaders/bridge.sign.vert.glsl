#include <mad_vertex>
out vec3 vWorld;
out vec3 vNormal;
out vec2 vUv;
void main() {
  vWorld = position;
  vNormal = normal;
  vUv = uv;
  gl_Position = toClip(position);
}
