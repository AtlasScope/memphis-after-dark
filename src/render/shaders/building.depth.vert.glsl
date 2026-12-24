in vec4 aWorld;
in vec4 aInfo;
uniform vec3 uCover;
uniform highp sampler2D tNearMask;
void main() {
  vec3 w = (modelMatrix * vec4(aWorld.xyz, 1.0)).xyz * vec3(1.0, 1.0, -1.0);
  gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
  if (uCover.x > 0.5) {
    int cell = int(floor(aInfo.w * 127.0 + 0.5));
    if (texelFetch(tNearMask, ivec2(uCover.yz) + ivec2(cell & 3, cell >> 2), 0).r > 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  }
}
