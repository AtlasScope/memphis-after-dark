#include <mad_common>
// What a circuit does with time. The numbers are those of pipeline/models/beale/neon.py.
uniform highp sampler2D tSigns; // one row per switch: middle and radius; how far it is on, height of the ground, distance bias, seed
uniform float uCalm;            // 1 when time runs too fast for blinking, or the visitor asked for less motion
const float MEAN[10] = float[10](1.0, 0.4, 0.5, 0.65, 0.95, 0.7, 0.8, 0.62, 0.6, 0.14);

/** 0..1: how brightly a circuit burns now. prog and phase are whole numbers, seed is the sign's own. */
float circuit(float prog, float phase, float seed) {
  if (prog < 0.5) return 1.0;
  float k = floor(phase / 16.0), n = max(mod(phase, 16.0), 1.0);
  float t = uTime + seed * 97.0;
  float on = 1.0;
  if (prog < 1.5) { // lamps that run along a border, three or four circuits; a filament takes a moment to go dark
    float x = fract(t * 3.4 / n - k / n) * n;
    on = x < 1.0 ? smoothstep(0.0, 0.16, x) : exp(-(x - 1.0) * 5.0);
  } else if (prog < 2.5) on = step(fract(t / 1.5 + phase * 0.5), 0.5); // two pictures in turn
  else if (prog < 3.5) { // letter after letter, a pause, and again
    float x = mod(t, n * 0.34 + 3.1);
    on = step(k * 0.34 + 0.4, x) * step(x, n * 0.34 + 2.8);
  } else if (prog < 4.5) { // a tired transformer
    float fit = step(0.8, hash11(floor(t / 1.9) + 3.0));
    on = mix(1.0, 0.18 + 0.82 * step(0.42, hash11(floor(t * 17.0))), fit);
  } else if (prog < 5.5) on = 0.3 + 0.7 * step(0.42, hash12(vec2(k * 7.0 + n, floor(t * 2.7 + hash11(k + 1.0)))));
  else if (prog < 6.5) on = 0.76 + 0.24 * sin(t * 2.0);
  else if (prog < 7.5) on = step(fract(t / 1.7 + phase * 0.25), 0.62);
  else if (prog < 8.5) on = step(k * 0.15 + 0.2, mod(t, n * 0.15 + 1.9)); // a glass that fills up
  else { // two quick flashes, then its neighbour's turn
    float x = fract(t / 1.6 + phase * 0.5) * 1.6;
    on = step(x, 0.09) + step(abs(x - 0.27), 0.045);
  }
  return mix(on, MEAN[int(prog + 0.5)], uCalm);
}

// The tone curve pulls strong colours towards white. This is what it takes away, given back beforehand.
const mat3 PURE = mat3(1.115, -0.371, -0.166, -1.027, 0.553, -0.255, -0.087, -0.182, 0.421);
vec3 pure(vec3 c) { return c + 0.35 * (PURE * c); }

/**
 * A colour that is `much` times too strong for film: the strongest layer is full, the others go on filling up. That is why
 * neon has a yellow heart, blue argon a pale one and green a minty one.
 */
vec3 film(vec3 c, float much) {
  vec3 f = 1.0 - exp(-c * much);
  return f / max(f.r, max(f.g, f.b));
}

/** How a camera set for the street sees something much brighter: it burns out, colours (`least` of the cap) sooner than white. */
vec3 seen(vec3 e, float cap, float hue, float least) {
  float m = max(e.r, max(e.g, e.b)) + 1e-6;
  cap *= mix(1.0, least, saturate((1.0 - min(e.r, min(e.g, e.b)) / m) * 1.25));
  return pure(mix(cap * (1.0 - exp(-e / cap)), e / m * cap * (1.0 - exp(-m / cap)), hue));
}
