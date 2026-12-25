// Gathers grey planes that lie side by side in one downloaded picture into the channels of a texture.
uniform sampler2D tFrom;
uniform vec4 uPlanes[4]; // corner of each plane; z 1: stored as a square root
uniform vec2 uPlane;     // size of a plane
in vec2 vUv;
out vec4 outColor;
void main() {
  vec4 c;
  for (int i = 0; i < 4; i++) {
    float v = textureLod(tFrom, uPlanes[i].xy + vUv * uPlane, 0.0).r;
    c[i] = uPlanes[i].z > 0.5 ? v * v : v;
  }
  outColor = c;
}
