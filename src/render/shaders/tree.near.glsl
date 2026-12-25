// Branches and twig sprays of the trees close by, read from the skeleton of their model.
in uvec4 aBlock; // tree, first element of the block, its place in the tree's list, how many of the list are drawn

mat3 stand(Tree t) { // model to world without the scale: a turn about the trunk, mirrored or not
  float c = cos(t.yaw), s = sin(t.yaw);
  return mat3(c * t.flip, 0.0, -s * t.flip, 0.0, 1.0, 0.0, s, 0.0, c);
}
vec3 octDecode(uint a, uint b) {
  vec2 e = (vec2(float(a), float(b)) - 127.0) / 127.0;
  vec3 n = vec3(e.x, 1.0 - abs(e.x) - abs(e.y), e.y);
  if (n.y < 0.0) n.xz = (1.0 - abs(n.zx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.z >= 0.0 ? 1.0 : -1.0);
  return normalize(n);
}
vec3 placeOf(uint xy, uint z) { return vec3(float(xy & 65535u) - 32768.0, float(xy >> 16u), float(z & 65535u) - 32768.0) / 2000.0; }
/** Fine wood far from the trunk moves most. It depends on the place alone, so twigs stay on their limb. */
float flexAt(Tree t, vec3 p) {
  float o = min(1.0, length(p.xz) / t.size.y);
  return o * (0.7 + 0.3 * min(1.0, p.y / t.size.x));
}
/** The tree leans as a whole; its finer parts shiver on their own. */
vec3 blown(Tree t, vec3 p, float flex) {
  float h = p.y - t.foot.y, v = length(uWind);
  vec2 s = sway(t.foot.xz, h, t.H, t.late + t.yaw);
  float q = uTime * 6.2831853;
  vec3 k = vec3(dot(p, vec3(0.9, 0.7, 0.8)), dot(p, vec3(-0.6, 0.8, 1.1)), dot(p, vec3(1.2, -0.4, 0.5)));
  vec3 shiver = sin(k * 0.9 + q * vec3(0.55, 0.70, 0.62)) * flex * flex * min(0.004 * v * v, 0.14);
  return p + vec3(s.x, 0.0, s.y) + shiver;
}
/** The branches are complete before the picture of the tree begins to go: half of each would be a ghost. */
float nearFade(Tree t) {
  float real = distance(uBendCenter, t.foot + vec3(0.0, t.H * 0.5, 0.0));
  float near = uNear[t.model];
  return 1.0 - smoothstep(near * 0.92, near, real);
}
