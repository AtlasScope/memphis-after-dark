// The light shows as Bridges.ts writes them: a row each for the upper floods, the lower floods and the floods of the
// Harahan, in klx at the joint they stand on, and for the strip along the walkway, in kcd a metre. Square roots are stored.
uniform sampler2D tShow;
const vec4 SHOW = vec4(0.075, 0.075, 0.034, 0.008);
vec3 flood(int row, float u) {
  vec3 c = textureLod(tShow, vec2(u, (float(row) + 0.5) / 4.0), 0.0).rgb;
  return c * c * SHOW[row];
}
/** The floods of the M Bridge stand on its joints and shine inward: seen from the river, the nearer truss is dark against
 *  the glow of the one behind it. */
float inward(vec3 N, float z) { return 1.0 - 0.78 * smoothstep(0.25, 0.85, N.z * sign(z + 897.87)); }
