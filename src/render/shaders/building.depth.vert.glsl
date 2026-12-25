#include <building_place>
uniform vec3 uBendCenter;
void main() {
  vec3 w;
  bool there = placeVertex(uBendCenter, w);
  gl_Position = there ? projectionMatrix * viewMatrix * vec4(w, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
}
