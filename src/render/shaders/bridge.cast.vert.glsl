// Shadows of steel: strips that face the light. A member finer than a texel of the map is drawn a texel wide and
// broken into dashes, so that after filtering it takes away as much light as it should.
in uint aBar;
uniform float uMapSize;
out float vAlong;
flat out float fKeep;
void main() {
  Bar r = barOf(aBar & 0xffffffu);
  if (r.below) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; } // in the shadow of its deck anyway
  int corner = gl_VertexID & 3;
  float end = corner == 1 || corner == 2 ? 1.0 : 0.0, v = corner >= 2 ? 1.0 : -1.0;
  vec3 V = vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]);
  vec3 side = cross(r.a, V);
  float s = length(side), texel = 2.0 / (projectionMatrix[0][0] * uMapSize);
  side = s > 1e-3 ? side / s : r.n;
  float faceN = r.d * abs(dot(r.b, side)), faceB = r.shape == SCREEN ? 0.0 : r.w * abs(dot(r.n, side));
  float cn = meanCover(r.pat.x, 0.5 * r.d, r.period), cb = meanCover(r.pat.y, 0.5 * r.w, r.period);
  if (r.shape == OPEN) { cn = 1.0 - (1.0 - cn) * (1.0 - cn); cb = 1.0 - (1.0 - cb) * (1.0 - cb); }
  float hw = 0.5 * (faceN + faceB), wide = max(hw, 0.6 * texel);
  fKeep = (cn * faceN + cb * faceB) / max(faceN + faceB, 1e-4) * hw / wide;
  vec3 p = mix(r.p0, r.p1, end) + side * v * wide;
  vAlong = end * r.len / texel + r.seed * 7.0;
  gl_Position = fKeep < 0.04 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(p, 1.0);
}
