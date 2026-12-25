#ifndef MAD_OCCUPANCY
#define MAD_OCCUPANCY
// When people are home, at work or asleep. x: this window lit (0..1), y: expected share of lit windows.
// use: 0 house, 1 office, 2 shop or restaurant, 3 warehouse, 4 civic, 5 hotel, 6 hospital, 7 church, 8 flats, 9 garage, 10 school
float gate(float h, float a, float b, float s) { return smoothstep(a - s, a + s, h) * (1.0 - smoothstep(b - s, b + s, h)); }
float litShare(int use, bool shop, float h) {
  float late = h < 12.0 ? h + 24.0 : h; // hours running past midnight
  if (shop) return use == 2 ? 0.85 * gate(late, 15.0, 26.0, 0.8) + 0.25 : 0.55 * gate(late, 15.0, 22.5, 1.0) + 0.22;
  if (use == 1) return 0.045 + 0.62 * gate(h, 6.6, 18.0, 1.0) + 0.11 * gate(late, 17.5, 21.5, 1.4);
  if (use == 2) return 0.10 + 0.5 * gate(late, 9.0, 23.0, 1.0);
  if (use == 3) return 0.12;
  if (use == 4) return 0.07 + 0.45 * gate(h, 6.8, 17.6, 0.8);
  if (use == 5) return 0.07 + 0.17 * gate(late, 17.0, 24.2, 1.2) + 0.10 * gate(h, 5.5, 8.5, 0.8); // one in five at 10 pm, counted on a photograph of two hotels (4 July 2007, 267 windows)
  if (use == 6) return 0.42 + 0.30 * gate(h, 6.0, 21.5, 1.2);
  if (use == 7) return 0.03;
  if (use == 10) return 0.04 + 0.4 * gate(h, 6.8, 16.5, 0.6);
  // Homes: up early, busy evening, a few night owls.
  return 0.035 + 0.30 * gate(h, 5.6, 7.9, 0.7) + 0.50 * gate(late, 17.3, 22.6, 1.1) + 0.12 * gate(late, 22.0, 25.0, 0.9);
}
vec2 occupancy(int use, bool shop, vec2 cell, float seed, vec3 rnd) {
  float share = litShare(use, shop, uHour);
  float r = hash13(vec3(cell * 1.7 + 0.5, seed * 311.0));
  // Offices are lit floor by floor while cleaners move through; homes window by window.
  if (use == 1 && !shop) r = mix(r, hash12(vec2(cell.y * 3.1, seed * 57.0)), 0.55);
  return vec2(smoothstep(-0.012, 0.012, share - r), share);
}
#endif
