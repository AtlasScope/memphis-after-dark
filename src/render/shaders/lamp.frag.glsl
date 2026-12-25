in vec2 vP;
in vec3 vL;
in vec3 vHalo;
in vec4 vPool;
in vec4 vShape;
out vec4 outColor;
void main() {
  float all = length(vP);
  float r = all / vShape.x;
  float soft = 1.0 - smoothstep(0.0, 1.0, r);
  float disc = 1.0 - smoothstep(vShape.y * 0.92, vShape.y * 1.04 + 0.02, r);
  vec3 c = vL * mix(soft * soft * 2.2, disc * 0.46, smoothstep(0.75, 0.97, vShape.y));
  if (vHalo.r > 0.0 && all < 1.0) {
    float b = max(all * vShape.z, 0.12);
    c += vHalo * max(1.0 / b - 1.0 / vShape.z, 0.0);
  }
  if (vPool.a > 0.0) {
    // On the ground below the head, seen at a slant.
    vec2 m = vP * vShape.z / vPool.a;
    m.y = (m.y + 0.55 * sqrt(1.0 - vShape.w * vShape.w)) / vShape.w;
    float q = dot(m, m);
    c += vPool.rgb * pow(1.0 + q, -2.4) * (1.0 - smoothstep(2.0, 4.5, q));
  }
  // The bloom cuts each colour off at 600. A lamp near by is much brighter, and would have a white halo whatever its colour.
  outColor = vec4(c * min(1.0, 500.0 / max(max(c.r, max(c.g, c.b)), 1e-3)), 0.0);
}
