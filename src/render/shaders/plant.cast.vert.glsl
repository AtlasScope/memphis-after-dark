#define CASTING
#include <plant_place>
void main() {
  vec3 n;
  float up, gone;
  vec3 w = placed(n, up, gone);
  gl_Position = gone > 0.0 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(w, 1.0);
}
