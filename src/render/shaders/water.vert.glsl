#include <mad_common>
#include <mad_vertex>
uniform float uRiverSlope; // surface fall per metre going south
out vec3 vWorld;
void main() {
  vec3 p = (modelMatrix * vec4(position, 1.0)).xyz;
  p.y = uWaterLevel - p.z * uRiverSlope;
  vWorld = p;
  gl_Position = toClip(p);
}
