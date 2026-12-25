#include <mad_common>
in vec4 vStrip, vBoat;
in vec2 vIn;
in float vLong, vTexel;
out vec4 outColor; // R turbulence, G foam, B height of the surface in metres; in the light square R cool, G warm, klx
#define G 9.81

/** exp(-x^2), and a flatter top with steeper sides. */
float bell(float x) { return exp(-x * x); }
float plateau(float x) { x *= x; return exp(-x * x); }

/** Share of a wave of this length that the square can still show. */
float shown(float wave) { return smoothstep(2.4, 5.0, wave / vTexel); }

/** Height of the diverging waves along one arm: they run 35 degrees off the track, forward and outward, inside a wedge of 19.5 degrees (Kelvin). */
float arm(float a, float out_, float speed, float steep, inout float rough) {
  if (a <= 0.0) return 0.0;
  float k = 1.5 * G / max(speed * speed, 0.6);
  float wave = 6.2832 / k;
  float wide = 0.9 + wave * 0.16 + 0.055 * a;
  float env = bell((out_ - 0.3536 * a) / wide) * steep / pow(1.0 + a / 14.0, 0.42) * (1.0 - smoothstep(380.0, 620.0, a)) * smoothstep(0.0, 5.0, a);
  // A second set inside the cusp line keeps the arm from looking like a comb.
  float inner = bell((out_ - 0.26 * a) / wide) * 0.45;
  float s = sin(k * (out_ * 0.5774 - a * 0.8165)) * env + sin(k * 1.7 * (out_ * 0.707 - a * 0.707)) * env * inner / 1.7;
  float keep = shown(wave);
  rough += env * (1.0 - keep);
  return s * keep / k;
}

void main() {
  if (max(abs(vIn.x), abs(vIn.y)) > 0.996) discard;
  float a = vStrip.x, b = vStrip.y, speed = vStrip.z, fade = vBoat.w;
  int kind = int(vStrip.w + 0.5);
  if (kind == 8) {
    // One lamp at vBoat.x metres above the water; a and b are the offsets from it.
    float h = vBoat.x, r2 = a * a + b * b, d2 = r2 + h * h;
    float e = vBoat.y * h * h / (d2 * d2) * (1.0 - smoothstep(0.7, 1.0, sqrt(r2) / vLong)) * fade;
    outColor = vec4(vBoat.z < 0.5 ? e : 0.0, vBoat.z < 0.5 ? 0.0 : e, 0.0, 0.0);
    return;
  }
  float half_ = vBoat.x, engine = vBoat.y;
  float off = abs(b), beside = off - half_;
  vec2 water = vec2(vBoat.z, b);          // fixed to the water, so foam stays behind
  float force = clamp(speed / 3.2, 0.0, 1.6);
  float fine = 1.0 - smoothstep(0.5, 1.4, vTexel);
  float lumps = mix(0.5, fbm(water * 0.55), fine), patches = fbm(water * 0.16 + 17.0);
  float turb = 0.0, foam = 0.0, rough = 0.0, height = 0.0;

  // Foam here is the share of the surface it covers; the river shader breaks it up into flecks and lace.
  if (kind == 0) {
    float down = -vBoat.z;
    // Threads of foam leave the middle outward and astern, like the bones of a herring.
    float threads = mix(0.5, fbm(vec2((down + off) * 0.10, (down - off) * 0.48)), 1.0 - smoothstep(0.9, 2.4, vTexel));
    float core = mix(mix(half_ * 0.80, half_ + 3.5, smoothstep(0.0, 28.0, a)), 5.5, smoothstep(36.0, 120.0, a));
    float fringe = mix(half_ * 0.9, half_ + 9.5, smoothstep(0.0, 75.0, a)) + 0.014 * a;
    float open_ = step(0.0, a), inside = plateau(off / core) * open_, lacy = plateau(off / fringe) * open_;
    float solid = 1.0 - smoothstep(18.0, 95.0, a), torn = 1.0 - smoothstep(50.0, 170.0, a), thin = exp(-a / 135.0);
    foam = engine * inside * max(solid * (0.62 + 0.7 * threads), torn * (0.22 + 0.62 * smoothstep(0.30, 0.68, threads)));
    foam = max(foam, engine * lacy * smoothstep(0.0, 14.0, a) * thin * (0.07 + 0.62 * smoothstep(0.42, 0.68, threads * 0.7 + patches * 0.32)));
    turb = engine * lacy * (0.85 * exp(-a / 120.0) + 0.5 * exp(-a / 420.0));
    // Short crests stand on the jet every eleven to fifteen metres and follow it around the bend: over a metre from trough to
    // crest behind a line boat at work, less and closer together behind a tug.
    float size = clamp(half_ / 7.6, 0.45, 1.1);
    float wave = (10.8 + 4.8 * smoothstep(60.0, 380.0, a)) * size;
    float turns = (a + b * b / 46.0) / wave + (patches - 0.5) * 0.38, phase = 6.2832 * turns;
    float own = 0.45 + 0.9 * vnoise(vec2(turns * 1.3, vBoat.z * 0.012));
    float narrow = plateau((b - 3.0 * (vnoise(vec2(turns * 0.7, 4.0)) - 0.5)) / (6.4 * size + 0.016 * a));
    float rise = smoothstep(8.0, 46.0, a) * exp(-a / 150.0) * 0.44 * engine * narrow * own;
    float keep = shown(wave);
    height += (sin(phase) + 0.21 * sin(2.0 * phase + 0.6)) * rise * keep * wave / 6.2832;
    rough += rise * (1.0 - keep);
    foam += rise * 2.6 * exp(-a / 420.0) * pow(0.5 + 0.5 * sin(phase - 0.35), 5.0) * (0.45 + 1.1 * threads) * keep;
    // The water boils up behind the wheels and stays lumpy for a while.
    float boil = engine * plateau(off / (half_ + 1.0)) * open_ * smoothstep(-1.0, 4.0, a) * exp(-a / 34.0) * size;
    height += boil * (0.55 * smoothstep(1.0, 8.0, a) + fine * (1.2 * (vnoise(water * 0.33) - 0.5) + 0.5 * (vnoise(water * 0.8 + 5.0) - 0.5)));
    height += arm(a, max(beside, -half_), speed, 0.085 * force, rough);
    // Along the hull itself the river slides past with a thin seam of foam.
    float hull = smoothstep(-vLong, -vLong + 6.0, a) * (1.0 - smoothstep(-2.0, 6.0, a));
    foam += hull * force * 0.55 * bell((beside - 0.35) / 0.7) * smoothstep(0.36, 0.60, lumps);
    turb += hull * 0.4 * (1.0 - smoothstep(0.0, 5.0, beside));
  } else {
    // The head of a hull or a tow: water piles up under the rake, breaks at the corners and rubs along the sides.
    float push = clamp((speed - 0.5) / 2.4, 0.0, 1.5);
    float front = bell((a - 1.5) / 3.2) * (1.0 - smoothstep(-1.2, 1.6, beside));
    foam = push * front * (0.35 + 0.75 * smoothstep(0.30, 0.62, lumps * 0.7 + patches * 0.4));
    height += push * 0.42 * bell((a - 0.5) / 3.6) * (1.0 - smoothstep(-1.5, 2.5, beside));
    float corner = smoothstep(0.0, 3.0, a) * (1.0 - smoothstep(12.0, 40.0, a));
    foam += push * corner * (1.0 - smoothstep(0.0, 0.30 * a + 1.5, beside)) * step(-0.5, beside) * smoothstep(0.36, 0.6, lumps) * 0.85;
    float line = bell((beside - 0.4) / 0.7) * step(0.0, a) * (1.0 - smoothstep(vLong - 6.0, vLong + 45.0, a));
    foam += push * line * 0.45 * (0.15 + 0.85 * smoothstep(0.44, 0.64, patches * 0.7 + lumps * 0.4));
    // White eddies turn in the corners between the last barges and the boat that pushes them.
    float past = a - (vLong - vBoat.y);
    float eddy = smoothstep(-1.0, 2.0, past) * (1.0 - smoothstep(7.0, 27.0, past)) * (1.0 - smoothstep(-2.5, 1.5, beside)) * smoothstep(6.0, 9.0, off) * step(0.5, vBoat.y);
    foam += min(push, 1.0) * eddy * (0.12 + 0.72 * smoothstep(0.40, 0.62, lumps * 0.6 + patches * 0.45));
    turb += 0.5 * eddy;
    // The slick a wide tow leaves: small waves are gone until the wind makes new ones.
    float behind = smoothstep(vLong - 10.0, vLong + 30.0, a);
    turb += behind * 0.55 * (1.0 - smoothstep(-3.0, 3.0, beside - 0.02 * (a - vLong))) * exp(-(a - vLong) / 520.0) * min(push, 1.0);
    height += arm(a, beside, speed, 0.105 * push, rough);
  }
  turb += rough * 2.2;
  outColor = vec4(turb, clamp(foam, 0.0, 1.2), height, 0.0) * fade;
}
