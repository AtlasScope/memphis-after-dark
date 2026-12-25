// Shadows of towers and poles: strips that face the light. A bar finer than a texel of the map is drawn a texel wide and
// broken into dashes, so that after filtering it takes away as much light as it should.
#include <wire_table>
uniform float uMapSize;
in uint aBar;
out float vRun;
flat out float vKeep;

void main() {
  int n = int(aBar & 32767u) * 3;
  vec4 A = texelFetch(tBar, spot(n), 0), B = texelFetch(tBar, spot(n + 1), 0), C = texelFetch(tBar, spot(n + 2), 0);
  Support s = supportOf(int(aBar >> 15));
  vec3 a = placed(A.xyz, s), b = placed(B.xyz, s), axis = normalize(b - a);
  vec3 V = vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]);
  vec3 side = cross(axis, V);
  float l = length(side), texel = 2.0 / (projectionMatrix[0][0] * uMapSize);
  side = l > 1e-3 ? side / l : vec3(1.0, 0.0, 0.0);
  float r = mix(A.w, B.w, position.x), wide = max(r, 0.6 * texel);
  vKeep = C.y * max(A.w, B.w) / max(max(A.w, B.w), 0.6 * texel);
  vRun = position.x * distance(a, b) / texel + float(n) * 0.37;
  vec3 p = mix(a, b, position.x) + side * position.y * wide;
  gl_Position = vKeep < 0.04 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(p, 1.0);
}
