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
