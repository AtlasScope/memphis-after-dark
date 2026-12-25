#include <mad_vertex>
in vec4 aWall; // where the wall faces, east and south; panes along it; height
out vec3 vWorld;
out vec2 vAt;
flat out vec2 vFace;
void main() {
  vWorld = position;
  vAt = aWall.zw;
  vFace = aWall.xy;
  gl_Position = toClip(position);
}
