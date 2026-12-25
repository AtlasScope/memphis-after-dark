#define CASTING
#include <plant_place>
void main() {
  vec3 n;
  float up, gone;
  vec3 w = placed(n, up, gone);
#ifdef WIDE_FILTER
  // The filter of high quality reaches so far that wide roofs find themselves in their own shadow, and rings appear on them. So
  // whatever faces up throws its shadow from a texel further down. Walls keep their height, and with it the outline on the ground.
  if (n.y > 0.9) w.y -= 2.1 / (projectionMatrix[0][0] * float(WIDE_FILTER));
#endif
  gl_Position = gone > 0.0 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(w, 1.0);
}
