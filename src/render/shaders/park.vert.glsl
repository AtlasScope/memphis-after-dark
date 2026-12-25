// Ground of the river parks. Attributes come from pipeline/ground_detail/build.py through the solid mesh format.
#include <mad_vertex>
in vec4 aPos;
in vec4 aNrm;
in vec4 aCol;   // sRGB colour, material / 255
in vec4 aGlow;  // -, style, distance from the paving (shoulder), -
in vec2 aUv;    // quarter metres along and across the path; on the shoulder the way out
uniform vec4 uQuant;
out vec3 vWorld;
out vec3 vNormal;
out vec3 vTone;
out vec2 vUv;
out float vEdge;
flat out ivec2 vKind;
void main() {
  vec3 w = (modelMatrix * vec4(aPos.xyz * uQuant.w + uQuant.xyz, 1.0)).xyz;
  vNormal = vec3(aNrm.x, 1.0 - abs(aNrm.x) - abs(aNrm.y), aNrm.y);
  vTone = aCol.rgb;
  vKind = ivec2(int(aCol.a * 255.0 + 0.5), int(aGlow.y + 0.5));
  vUv = vKind.x == 11 ? aUv / 3200.0 - 1.0 : aUv / 128.0 - 128.0;
  vEdge = 1.0 - aGlow.z / 255.0; // stored as how closed it is
  vWorld = w;
  gl_Position = toClip(w);
}
