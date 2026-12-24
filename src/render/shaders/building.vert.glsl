#include <mad_vertex>
in vec4 aWorld;   // east, up, north (quantised), building id
in vec2 aWall;    // metres along the wall x32, wall length x32
in vec4 aInfo;    // octahedral normal x, z (normalised), kind / 127, owning near tile / 127
uniform vec3 uCover; // x: 1 when this is a distant set that yields to loaded near tiles, yz: its first near tile
uniform highp sampler2D tNearMask; // which 1.28 km tiles are drawn in full
out vec3 vWorld;
flat out vec3 vNormal;
out vec2 vWall;
flat out ivec2 vIds; // building, kind
void main() {
  vec3 w = (modelMatrix * vec4(aWorld.xyz, 1.0)).xyz * vec3(1.0, 1.0, -1.0);
  vec3 n = vec3(aInfo.x, 1.0 - abs(aInfo.x) - abs(aInfo.y), aInfo.y);
  vNormal = normalize(n);
  vWorld = w;
  vWall = aWall / 32.0;
  vIds = ivec2(int(aWorld.w + 0.5), int(floor(aInfo.z * 127.0 + 0.5)));
  gl_Position = toClip(w);
  if (uCover.x > 0.5) {
    // Decided per building, never per vertex, so a building on a tile edge is not torn apart.
    int cell = int(floor(aInfo.w * 127.0 + 0.5));
    if (texelFetch(tNearMask, ivec2(uCover.yz) + ivec2(cell & 3, cell >> 2), 0).r > 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  }
}
