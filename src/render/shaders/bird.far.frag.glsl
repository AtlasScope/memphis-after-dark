#include <mad_common>
in vec3 vOver, vUnder;
in float vSeen;
out vec4 outColor;
void main() {
  // Premultiplied: what is thinner than a pixel covers only a share of it
  outColor = vec4(gl_FrontFacing ? vOver : vUnder, 1.0) * saturate(vSeen);
}
