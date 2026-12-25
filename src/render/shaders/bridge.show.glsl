// The light shows as Bridges.ts writes them: a row each for the upper floods, the lower floods and the floods of the
// Harahan, in klx at the joint they stand on, and for the strip along the walkway, in kcd a metre. Square roots are stored.
uniform sampler2D tShow;
const vec4 SHOW = vec4(0.075, 0.075, 0.068, 0.013);
vec3 flood(int row, float u) {
  vec3 c = textureLod(tShow, vec2(u, (float(row) + 0.5) / 4.0), 0.0).rgb;
  return c * c * SHOW[row];
}
/** The lamps of the Harahan stand on the walkway at the foot of the truss and shine up along it: fierce where a member
 *  begins, faint under the top chord. What lies below the walkway stays dark. v: height above the chord in 30 m. */
float climb(float v) {
  float t = 1.0 - clamp(v, 0.0, 1.0);
  return smoothstep(0.015, 0.045, v) * (0.26 + 0.74 * t * sqrt(t)) * (1.0 + 1.2 * exp(-14.0 * max(v - 0.045, 0.0)));
}
/** The floods of the M Bridge stand on its joints and shine inward: seen from the river, the nearer truss is dark against
 *  the glow of the one behind it. */
float inward(vec3 N, float z) { return 1.0 - 0.78 * smoothstep(0.25, 0.85, N.z * sign(z + 897.87)); }
