// How bright the lamps of a vehicle are, in kilocandela and colour, for an eye in direction `own` as the driver sees it:
// x to the right, y up, z back. After the test points of the American rules for headlamps and tail lamps (FMVSS 108).
vec3 headlamp(vec3 own, bool lit, float seed) {
  // Low beam: bright below its edge, a glare for those who look into it, and little for whoever flies above
  float ahead = smoothstep(-0.1, 0.45, -own.z), up = own.y;
  float cd = lit ? 0.075 + 0.55 * exp(-max(up, 0.0) / 0.14) + 7.0 * (1.0 - smoothstep(-0.02, 0.012, up)) * exp(-own.x * own.x * 20.0) : 0.55 * exp(-up * up / 0.05);
  vec3 tint = seed * 13.0 - floor(seed * 13.0) < 0.42 ? vec3(1.22, 0.98, 0.62) : vec3(0.95, 1.0, 1.12);
  return tint * cd * ahead;
}

vec3 taillamp(vec3 own, bool lit, bool brake) {
  float behind = smoothstep(-0.12, 0.4, own.z), cd = (lit ? 0.014 : 0.0) + (brake ? 0.11 : 0.0);
  return vec3(4.2, 0.13, 0.05) * cd * behind * (0.3 + 0.7 * exp(-own.y * own.y / 0.07));
}

/** The road in front of the lamps: about two thousand lumens fall on asphalt that returns a twelfth of them. */
vec3 pool(float up, float wet) { return vec3(1.02, 1.0, 0.93) * 0.05 * max(up, 0.0) * (1.0 - 0.5 * wet); }
