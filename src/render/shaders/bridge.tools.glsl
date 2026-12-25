// Box-filtered patterns, shared by steel and decks: each gives the share of a pixel of width f that a pattern covers.
/** Stripes w wide, one every p. */
float stripes(float x, float p, float w, float f) {
  f = max(f, 1e-4);
  vec2 u = vec2(x + 0.5 * f, x - 0.5 * f), i = floor(u / p) * w + min(mod(u, p), vec2(w));
  return clamp((i.x - i.y) / f, 0.0, 1.0);
}
/** Everything between -h and h. */
float band(float x, float h, float f) {
  f = max(f, 1e-4);
  return clamp((min(x + 0.5 * f, h) - max(x - 0.5 * f, -h)) / f, 0.0, 1.0);
}
/** 1 below lo, 0 above hi. */
float falling(float lo, float hi, float x) { return 1.0 - smoothstep(lo, hi, x); }
/** Half length and half width of the hand holes in a cover plate: nearly half as wide as the plate, half as long again.
 *  h: half the width of the plate. */
vec2 oval(float h, float period) {
  float wide = min(0.47 * h, 0.16);
  return vec2(min(0.3 * period, 1.4 * wide), wide);
}
/** Paint after decades of sun: paler, and on pale paint as good as white. */
vec3 chalked(vec3 c) { return c * 1.22 + vec3(0.045, 0.045, 0.046) * smoothstep(0.02, 0.30, c.g); }
/** Rust. On the old dark bridges it has aged to maroon, on pale paint it runs orange. m: 0..1, from spot to spot. */
vec3 oxide(vec3 paint, float m) {
  vec3 old = mix(vec3(0.050, 0.027, 0.021), vec3(0.112, 0.056, 0.038), m), young = mix(vec3(0.115, 0.045, 0.022), vec3(0.27, 0.115, 0.05), m);
  return mix(old, young, smoothstep(0.06, 0.30, paint.g));
}
