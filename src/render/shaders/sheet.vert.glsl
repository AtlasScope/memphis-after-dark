// Distant rain: three open cylinders around the camera, each with its own falling strands.
#include <mad_vertex>
uniform vec3 uCam;
out vec3 vAt;
out float vRadius;
void main() {
  vec3 p = position * vec3(uv.x, 1.0, uv.x);
  vAt = p;
  vRadius = uv.x;
  gl_Position = toClip(uCam + p);
}
