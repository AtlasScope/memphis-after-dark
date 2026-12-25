#ifndef BUILDING_PLACE
#define BUILDING_PLACE
// Where a vertex of a building stands. Shared by the picture and the shadows, so that both agree on what is there.
in vec4 aWorld;                    // east, up, north in steps of the mesh, building number
uniform highp usampler2D tBld;     // three texels of facts per building, see recordOf in buildings.mesh.ts
uniform vec3 uCover;               // x: 1 for the city-wide set, which yields to near tiles; yz: its first near tile
uniform highp sampler2D tNearMask; // near tiles that are drawn
uniform float uMasked;             // 0 for cameras that see the city-wide set alone
uniform float uRange, uGrow;       // where small buildings end, metres; how far a new tile has risen
uvec4 bldA, bldB, bldC;

/** World position. Returns false for a building that this camera should not see. */
bool placeVertex(vec3 eye, out vec3 w) {
  int id = int(aWorld.w + 0.5);
  ivec2 at = ivec2((id & 255) * 3, id >> 8);
  bldA = texelFetch(tBld, at, 0);
  bldB = texelFetch(tBld, at + ivec2(1, 0), 0);
  bldC = texelFetch(tBld, at + ivec2(2, 0), 0);
  w = (modelMatrix * vec4(aWorld.xyz, 1.0)).xyz;
  int cell = int(bldC.y & 255u);
  if (uCover.x > 0.5) {
    // Decided per building, never per vertex, so that one on the edge of a tile is not torn apart.
    return uMasked < 0.5 || texelFetch(tNearMask, ivec2(uCover.yz) + ivec2(cell & 3, cell >> 2), 0).r < 0.5;
  }
  if (cell == 1) return true; // stands in both sets and simply changes over
  vec3 c = (modelMatrix * vec4(float(bldC.w & 65535u), float(bldA.x & 65535u), float(bldC.w >> 16), 1.0)).xyz;
  float k = min(uGrow, 1.0 - smoothstep(0.86, 0.98, distance(c, eye) / uRange));
  w.y = c.y + (w.y - c.y) * k;
  return k > 0.0;
}
#endif
