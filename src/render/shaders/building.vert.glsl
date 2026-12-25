#include <mad_vertex>
#include <building_place>
in vec2 aWall;                   // distance along the wall in 2 cm, wall number
in vec4 aInfo;                   // octahedral normal x and z, material, occlusion; all times 127 but the material
uniform highp usampler2D tWall;  // one texel per wall, see addWall in buildings.mesh.ts
out vec3 vWorld;
out float vAlong;
out float vAo;
flat out vec3 vNormal;
flat out int vMat;
flat out uvec4 vA, vB, vC, vW;
void main() {
  vec3 w;
  bool there = placeVertex(uBendCenter, w);
  vec2 o = aInfo.xy / 127.0;
  vec3 n = vec3(o.x, 1.0 - abs(o.x) - abs(o.y), o.y);
  if (n.y < 0.0) n.xz = (1.0 - abs(n.zx)) * vec2(n.x < 0.0 ? -1.0 : 1.0, n.z < 0.0 ? -1.0 : 1.0);
  vNormal = normalize(n);
  vWorld = w;
  vAlong = aWall.x / 50.0;
  vAo = aInfo.w / 127.0;
  vMat = int(aInfo.z + 0.5);
  vA = bldA; vB = bldB; vC = bldC;
  int id = int(aWall.y + 0.5);
  vW = vMat == 0 ? texelFetch(tWall, ivec2(id % 768, id / 768), 0) : uvec4(0u);
  gl_Position = there ? toClip(w) : vec4(2.0, 2.0, 2.0, 1.0);
}
