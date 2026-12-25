// How warm moist air leaves a bank of openings and bends over with the wind (after Briggs). First the push of the jet counts,
// then its warmth: height^3 = push * time + rise^3 * time^2. Cuts across its way are circles, one for each opening.
flat varying vec4 vAt;    // middle of the bank, radius of one opening
flat varying vec4 vGrid;  // openings along and across, their spacing
flat varying vec4 vFlow;  // heading of the bank, speed at the opening, rise by warmth in m per s^(2/3), greatest height the steam reaches
flat varying vec2 vRise;  // push of the jet in m^3 per s, four times the cube of the rise by warmth
flat varying vec4 vMore;  // time in periods of the middle and the fine noise, extinction per metre where most water is held, size of the middle noise in metres
flat varying vec4 vMix;   // shares of tower air at which the last droplet goes and most water is held; parts of outside air at the end, power with which they grow
flat varying vec4 vLook;  // light of the lamps below in klx, height where it begins, seed, inside (whole part) and time in periods of the coarse noise
uniform vec2 uDrift;       // wind up there, east and south, m/s

vec2 plumeWind() { float u = length(uDrift); return u > 0.01 ? uDrift / u : vec2(1.0, 0.0); }
float plumeRadius(float h) { return vAt.w * (0.92 + 0.08 * min(h / vAt.w, 1.0)) + 0.40 * max(h - 0.6 * vAt.w, 0.0); }
float plumeDrive(float h) { return sqrt(vRise.x * vRise.x + vRise.y * h * h * h); }
/** Seconds the wind has carried the air that is at height h. */
float plumeAge(float h) { h = max(h, 0.0); return 2.0 * h * h * h / (vRise.x + plumeDrive(h)); }
/** Metres the way of the air goes sideways for each metre up, at height h. */
float plumeSlope(float h) { h = max(h, 0.0); return min(3.0 * length(uDrift) * h * h / plumeDrive(h), 4.4); }
/** Metres along that way up to height h: the slope grows with a power of the height, 2 while the jet pushes and 1/2 after. */
float plumeWay(float h) {
  float d = plumeDrive(h), m = 3.0 * length(uDrift) * h * h / d, p = 3.0 - 1.5 * vRise.y * h * h * h / (d * d);
  return h * sqrt(1.0 + m * m / (p * p));
}
