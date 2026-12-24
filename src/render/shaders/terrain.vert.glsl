#include <mad_vertex>
in vec4 aNormal;
out vec3 vWorld;
out vec3 vNormal;
void main() {
  vec3 w = (modelMatrix * vec4(position.xyz, 1.0)).xyz * vec3(1.0, 1.0, -1.0);
  vec3 n = vec3(aNormal.x, 1.0 - abs(aNormal.x) - abs(aNormal.y), aNormal.y);
  vNormal = n;
  vWorld = w;
  gl_Position = toClip(w);
}
