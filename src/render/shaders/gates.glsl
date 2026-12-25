// Floodlights on the roof edge of the passenger concourse light the gates beside it. Prepended to the shaders of the
// pavement and of the aircraft; src/world/air/field.ts holds the arms and puts the lamps themselves in place.
uniform vec4 uGates[3]; // middle lines of the arms: east and south of both ends
/** Direction towards the lamps, and in w the light on a surface that faces them, klx. */
vec4 gateLight(vec3 w, float foot) {
  vec4 best = vec4(0.0, 1.0, 0.0, 0.0);
  for (int i = 0; i < 3; i++) {
    vec2 a = uGates[i].xy, b = uGates[i].zw - a, p = w.xz - a;
    float l = length(b), s = clamp(dot(p, b) / l, 0.0, l);
    vec2 to = b / l * s - p;
    float d = length(to), off = max(d - 14.0, 0.0), k = (off - 9.0) / 33.0;
    float e = 0.026 * exp(-k * k) * (0.78 + 0.22 * cos(s * 0.16535)) * smoothstep(8.0, 13.0, d);
    if (e > best.w) best = vec4(normalize(vec3(to.x / max(d, 0.1) * max(off, 2.0), max(foot + 10.0 - w.y, 1.0), to.y / max(d, 0.1) * max(off, 2.0))), e);
  }
  return best;
}
