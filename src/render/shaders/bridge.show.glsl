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
/** Sunlight thrown up by the river, as a share of what falls on it: seen from a pier or from under a deck the image of the
 *  sun in the water is a second sun. At noon it is worth a thirtieth, with a low sun a third. Close above the water the
 *  waves gather it into a moving net. K: toward the sun, foot: size of a pixel in metres. */
float mirrored(vec3 w, vec3 N, vec3 K, float level, float time, float foot) {
  float high = w.y - level, facing = dot(N, vec3(K.x, -K.y, K.z));
  if (K.y < 0.01 || facing <= 0.0 || high <= 0.0) return 0.0;
  vec2 at = w.xz + K.xz * min(high / K.y, 500.0); // the place on the river it comes from
  float east = mix(128.0, -1255.0, (at.y + 898.0) / 2925.0), west = mix(-980.0, -1701.0, (at.y + 898.0) / 2498.0);
  float water = smoothstep(-20.0, 20.0, east - at.x) * smoothstep(-20.0, 20.0, at.x - west);
  if (at.y < 300.0) water = max(water, smoothstep(-20.0, 20.0, 524.0 - at.x) * smoothstep(-20.0, 20.0, at.x - 388.0)); // the harbour
  float net = exp(-high / 5.0) * falling(0.1, 0.4, foot);
  if (net > 0.02) {
    vec2 q = 2.6 * (abs(N.y) > 0.7 ? w.xz : vec2(dot(w.xz, normalize(vec2(-N.z, N.x) + 1e-4)), w.y));
    q += 0.8 * sin(q.yx * 0.7 + time * vec2(1.1, -0.8)) + 0.5 * sin(q.yx * 1.9 + time * vec2(-1.7, 1.3));
    float line = max(1.0 - abs(sin(q.x + 0.4 * time)), 1.0 - abs(sin(q.y - 0.3 * time)));
    water *= mix(1.0, 0.45 + 2.6 * line * line * line * line * line * line, net);
  }
  return water * facing * (0.025 + 0.6 * pow(max(1.0 - K.y, 0.0), 5.0));
}
/** The floods of the M Bridge stand on its joints and shine inward: seen from the river, the nearer truss is dark against
 *  the glow of the one behind it. */
float inward(vec3 N, float z) { return 1.0 - 0.78 * smoothstep(0.25, 0.85, N.z * sign(z + 897.87)); }
