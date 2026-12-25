// How warm moist air rises from a bank of openings and bends over with the wind (after Briggs: height grows with the
// two-thirds power of time). Cuts across its way are circles, one for each opening.
flat varying vec4 vAt;    // middle of the bank, radius of one opening
flat varying vec4 vGrid;  // openings along and across, their spacing
flat varying vec4 vFlow;  // heading of the bank, speed at the opening, rise in m per s^(2/3), greatest height the steam reaches
flat varying vec4 vMore;  // time in periods of the middle and the fine noise, strength, size of the middle noise in metres
flat varying vec4 vLook;  // light of the lamps below in klx, height where it begins, seed, inside (whole part) and time in periods of the coarse noise
uniform vec2 uDrift;       // wind up there, east and south, m/s

vec2 plumeWind() { float u = length(uDrift); return u > 0.01 ? uDrift / u : vec2(1.0, 0.0); }
float plumeRadius(float h) { return vAt.w * (0.92 + 0.08 * min(h / vAt.w, 1.0)) + 0.40 * max(h - 0.6 * vAt.w, 0.0); }
/** Seconds the wind has carried the air that is at height h. */
float plumeAge(float h) { return pow(max(h, 0.0) / vFlow.z, 1.5); }
/** Metres the way of the air goes sideways for each metre up, at height h. */
float plumeSlope(float h) { return min(length(uDrift) * 1.5 * sqrt(max(h, 0.0) / vFlow.z) / vFlow.z, 4.4); }
