// How every bird flies, from time alone. Goes before the vertex shaders of the birds near by and far away, so that both find
// a bird at the same place with its wings in the same position. The tables are written by src/world/Birds.ts; the way of the
// leader is the same sum as alongWay() in src/city/nature.ts.
uniform highp sampler2D tFlocks; // one row for each group, then rows with the places of those that stand
uniform highp sampler2D tKinds;  // one row for each kind: its measures, its beat, its colours
uniform float uTick;             // seconds, starting anew every 900: for the beat of the wings
uniform vec2 uWind;              // metres a second towards east and south
uniform vec3 uEye;               // the visitor, also while the river's mirror image is drawn

struct Flock {
  vec3 at;                               // the point of its way, or whatever it stays with
  float t;                               // seconds since it was there
  float heading, speed, radius, turns;   // direction of flight clockwise from north; metres a second; circle in rising air
  float hand, climb, sink;               // `sink` of those that stay in one place: height of the ground or the water below them
  int style;                             // STYLES in Birds.ts
  vec2 drift, gap;                       // what carries the circle along; metres between birds, or size of the crowd
  int kind;
  float count, seed, near;               // `near`: how many of them the detailed mesh draws
  float alarm, fade, spots, stay;        // how frightened; share shown; first row of places; half the time it stays, seconds
  vec4 more;                             // what it follows: velocity towards east and south; radius and height of the flight from danger
};
// For those that stand or float, `drift` is how fast their alarm rises and how fast they come or leave, and `gap.y` how far away they are
Flock flockAt(float row) {
  int y = int(row + 0.5);
  vec4 a = texelFetch(tFlocks, ivec2(0, y), 0), b = texelFetch(tFlocks, ivec2(1, y), 0), c = texelFetch(tFlocks, ivec2(2, y), 0), d = texelFetch(tFlocks, ivec2(3, y), 0);
  vec4 e = texelFetch(tFlocks, ivec2(4, y), 0), f = texelFetch(tFlocks, ivec2(5, y), 0), g = texelFetch(tFlocks, ivec2(6, y), 0);
  return Flock(a.xyz, a.w, b.x, b.y, b.z, b.w, c.x, c.y, c.z, int(c.w + 0.5), d.xy, d.zw, int(e.x + 0.5), e.y, e.z, e.w, f.x, f.y, f.z, f.w, g);
}
struct Kind {
  float half_, at, wrist, joint;     // wing: metres from shoulder to tip, shoulder off the middle, place of the wrist, axis it bends about
  vec3 chord; float blunt;
  vec3 lead; float trail;
  float nose, end, wide, tall;
  float tail, fan, reach, stand;
  float beat, stroke, glide, arm;    // beats a second, half the arc in radians, share of time it glides, how the arm is held then
  float hand, sweep, cruise, soaring; // droop and backward sweep of the hand; metres a second; share of gliding in rising air
  float head, vary;                   // height of the head of one that stands; how unlike each other they are
};
Kind kindAt(int k) {
  vec4 a = texelFetch(tKinds, ivec2(0, k), 0), b = texelFetch(tKinds, ivec2(1, k), 0), c = texelFetch(tKinds, ivec2(2, k), 0), d = texelFetch(tKinds, ivec2(3, k), 0);
  vec4 e = texelFetch(tKinds, ivec2(4, k), 0), f = texelFetch(tKinds, ivec2(5, k), 0), g = texelFetch(tKinds, ivec2(6, k), 0), h = texelFetch(tKinds, ivec2(7, k), 0);
  return Kind(a.x, a.y, a.z, a.w, b.xyz, b.w, c.xyz, c.w, d.x, d.y, d.z, d.w, e.x, e.y, e.z, e.w, f.x, f.y, f.z, f.w, g.x, g.y, g.z, g.w, h.x, h.z);
}

/** Slow and never the same, between -1 and 1. */
float sway(float t, float h) {
  return 0.6 * sin(t * (0.21 + 0.13 * fract(h * 7.3)) + h * 40.0) + 0.4 * sin(t * (0.47 + 0.21 * fract(h * 3.1)) + h * 91.0);
}
vec2 ahead(float h) { return vec2(sin(h), -cos(h)); }
vec2 beside(float h) { return vec2(cos(h), sin(h)); }

/** The leader's way: straight to a point, round and up on rising air, straight on. */
vec3 along(Flock f, float t, out float h) {
  h = f.heading;
  vec3 p = f.at;
  if (t <= 0.0 || f.speed <= 0.0) return p + vec3(ahead(h) * f.speed * t, f.sink * min(-t, 240.0)).xzy;
  float circling = f.radius > 0.0 ? f.turns * 6.2831853 * f.radius / f.speed : 0.0, k = min(t, circling);
  if (circling > 0.0) {
    h += f.hand * f.speed * k / f.radius;
    p.xz += f.drift * k + f.hand * f.radius * vec2(cos(f.heading) - cos(h), sin(f.heading) - sin(h));
    p.y += f.climb * k;
  }
  if (t > circling) {
    p.xz += ahead(h) * f.speed * (t - circling);
    p.y = max(p.y - f.sink * (t - circling), f.at.y * 0.6);
  }
  return p;
}

// What spotOf finds out besides the place
float gRest;   // 1 on the ground or on the water, 0 in the air
float gYaw;    // where it looks while it rests
float gRhythm; // the clock by which it beats and glides: birds in a line do it one after the other
float gSoar;   // 1 while it circles on rising air
float gFear;   // 1 while it flees
bool gGone;

/** Where one bird is, t seconds after the flock was at its point. */
vec3 spotOf(Flock f, Kind kind, float i, float t) {
  vec3 u = hash32(vec2(i + 1.0, f.seed)), v = u * 2.0 - 1.0;
  gRest = 0.0; gYaw = f.heading; gRhythm = u.x * 50.0; gSoar = 0.0; gFear = 0.0; gGone = false;
  float h;
  vec3 p;
  if (f.style == 0) {
    // Long lines: geese, cranes and cormorants, some thirty behind each leader. The two arms are never equally long, waves
    // run down them, and nobody keeps his place quite.
    float size = floor(24.0 + 18.0 * hash12(vec2(f.seed, 1.0))), g = floor(i / size), j = i - g * size, n = min(size, f.count - g * size);
    vec2 q = hash22(vec2(g + 3.0, f.seed));
    float left = floor((n - 1.0) * (0.1 + 0.8 * q.x)), side = j < 0.5 ? 0.0 : j <= left ? -1.0 : 1.0, rank = j <= left ? j : j - left;
    float loose_ = min(rank * 0.1, 1.5), wave = sin(rank * 0.31 - t * 0.5 + f.seed + side) * loose_;
    float across = side * rank * f.gap.y * (0.8 + 0.4 * q.y) + wave * f.gap.y * 1.3 + 0.24 * f.gap.y * sway(t, u.x) + g * (mod(g, 2.0) * 2.0 - 1.0) * 17.0 + 26.0 * (q.x - 0.5) * min(g, 1.0);
    float lag = (rank * f.gap.x + g * (24.0 + 60.0 * q.y)) / f.speed + 0.04 * sway(t * 0.8, u.y);
    p = along(f, t - lag, h);
    p.xz += beside(h) * across;
    p.y += 0.7 * sin(rank * 0.24 - t * 0.37 + f.seed * 0.7) * loose_ + 0.22 * sway(t * 1.2, u.z) + (q.x - 0.5) * 12.0 * min(g, 1.0);
    gRhythm = u.x * 50.0;
  } else if (f.style == 1) {
    // One behind the other: pelicans. In a thermal the chains wind up it like threads of a screw.
    float size = floor(9.0 + 10.0 * hash12(vec2(f.seed, 2.0))), g = floor(i / size), j = i - g * size, more = min(g, 1.0);
    vec2 q = hash22(vec2(g + 9.0, f.seed));
    float lag = j * f.gap.x / f.speed + g * (3.5 + 5.0 * q.x) + 0.05 * sway(t * 0.7, u.y);
    p = along(f, t - lag, h);
    p.xz += beside(h) * ((q.y - 0.5) * 24.0 * more + f.gap.y * sway(t * 0.8, u.x));
    p.y += (q.x - 0.5) * 16.0 * more + 0.5 * sin(j * 0.3 - t * 0.4 + g) + 0.25 * sway(t, u.z);
    gRhythm = f.seed * 0.01 + g * 7.0 - lag;
    float circling = f.turns * 6.2831853 * f.radius / f.speed;
    gSoar = smoothstep(-4.0, 3.0, t - lag) * (1.0 - smoothstep(circling, circling + 6.0, t - lag));
  } else if (f.style == 2) {
    // Each a little apart from the others, drifting about in the crowd: gulls, crows, pigeons on the wing
    float wide = f.gap.x * pow(max(f.count, 1.0) / 12.0, 0.33);
    float lag = (v.x * 1.1 + 0.2 * sway(t, u.y)) * wide / f.speed;
    p = along(f, t - lag, h);
    p.xz += beside(h) * (v.y * 0.9 + 0.2 * sway(t, u.z)) * wide;
    p.y += (v.z + 0.35 * sway(t, u.x)) * f.gap.y;
    gSoar = f.climb > 0.0 ? smoothstep(-3.0, 3.0, t - lag) : 0.0;
  } else if (f.style == 3 && f.speed > 0.0) {
    // Each finds its own way round the same column of rising air
    f.radius *= 0.7 + 0.6 * u.y;
    float circling = f.turns * 6.2831853 * f.radius / f.speed, lag = v.x * min(circling * 0.3, 24.0);
    p = along(f, t - lag, h);
    p.xz += beside(h) * 0.35 * f.gap.x * v.z;
    p.y += (v.z + 0.2 * sway(t, u.x)) * f.gap.y;
    gSoar = smoothstep(-3.0, 3.0, t - lag) * (1.0 - smoothstep(circling, circling + 5.0, t - lag));
  } else if (f.style == 3) {
    // Swifts over the chimney they will sleep in: round and round, and then one after the other drops into it
    float turn = f.hand * kind.cruise / (0.72 * f.gap.x) * (0.85 + 0.3 * u.z), r = f.gap.x * (0.28 + 0.7 * u.x) * (1.0 + 0.25 * sway(t, u.y)), a = turn * t + u.y * 40.0;
    p = f.at + vec3(r * cos(a), v.z * 0.5 * f.gap.y + 2.0 * sway(t * 1.5, u.x), r * sin(a));
    float leave = f.stay * (0.3 + 0.65 * u.z), q = smoothstep(leave - 6.0, leave, t), come = smoothstep(0.0, 1.0, (t + f.stay) / (120.0 + 500.0 * u.y));
    p.xz = mix(p.xz, f.at.xz, q);
    p.y = mix(p.y, f.sink, q * q);
    p += normalize(vec3(cos(u.x * 40.0), 0.1, sin(u.x * 40.0))) * 900.0 * (1.0 - come);
    gGone = t > leave;
  } else if (f.style == 4) {
    // Thousands as one body. It bends along the way it has flown, flattens, twists and ripples while its birds change places.
    float r = pow(u.z, 0.4), y = v.x, a = u.y * 6.2831853 + t * 0.13 + sway(t, u.x) * 0.5;
    vec3 q = r * vec3(sqrt(1.0 - y * y) * cos(a), y, sqrt(1.0 - y * y) * sin(a));
    // Waves of alarm run through it: where they pass the birds crowd together and the cloud turns dark
    q.z += 0.1 * sin(q.z * 8.0 - t * 2.1 + 2.0 * q.x);
    float late = q.z * (1.3 + 0.6 * sin(t * 0.17 + f.seed)) * f.gap.x / 34.0, s = t - late, R = f.gap.x * 1.7, w = kind.cruise * 0.72 / R;
    vec3 c = vec3(R * (sin(w * s) + 0.35 * sin(2.3 * w * s + 1.0)), f.gap.y * (0.7 * sin(w * 1.7 * s) + 0.3 * sin(w * 3.1 * s + 2.0)), R * (0.8 * cos(w * 1.3 * s + 0.6) + 0.3 * sin(2.9 * w * s)));
    vec3 e = vec3(cos(w * s) + 0.8 * cos(2.3 * w * s + 1.0), 0.0, -1.04 * sin(w * 1.3 * s + 0.6) + 0.87 * cos(2.9 * w * s));
    vec2 side = normalize(vec2(-e.z, e.x) + 1e-4);
    float twist = 0.27 * t + 1.1 * q.z, A = f.gap.x * (0.26 + 0.12 * sin(t * 0.21) + 0.09 * sin(q.z * 4.0 - t * 0.9)), B = f.gap.y * (0.33 + 0.15 * sin(t * 0.31 + 2.0));
    vec2 x = vec2(q.x * A * cos(twist) - q.y * B * sin(twist), 0.6 * q.x * A * sin(twist) + q.y * B * cos(twist));
    x.y += 0.09 * f.gap.y * sin(q.z * 5.0 - t * 1.5);
    p = f.at + c + vec3(side * x.x, x.y).xzy;
    float leave = f.stay * (0.55 + 0.42 * u.y), down = smoothstep(leave - 9.0, leave, t), come = smoothstep(0.0, 1.0, (t + f.stay) / (150.0 + 700.0 * u.x));
    p = mix(p, vec3(f.at.x + v.y * 38.0, f.sink + 5.0 + 6.0 * u.z, f.at.z + v.z * 38.0), down);
    p += normalize(vec3(cos(floor(u.x * 9.0) * 2.3), 0.05, sin(floor(u.x * 9.0) * 2.3))) * 1500.0 * (1.0 - come) + vec3(0.0, 30.0 * (1.0 - come), 0.0);
    gGone = t > leave;
    gRhythm = u.x * 50.0;
  } else if (f.style == 5) {
    // Alone, hunting: a wide slow loop with tight quick ones on it
    float R = f.gap.x, r = R * (0.14 + 0.16 * u.y), w = 0.42 * kind.cruise / R, q = kind.cruise * 0.72 / r * (u.z < 0.5 ? 1.0 : -1.0);
    p = f.at + vec3(v.x * 0.4 * R + 0.62 * R * cos(w * t + u.x * 40.0) + r * cos(q * t + u.y * 40.0), 0.0, v.y * 0.4 * R + 0.62 * R * sin(1.13 * w * t + u.y * 40.0) + r * sin(q * t + u.y * 40.0));
    p.y += f.gap.y * (0.45 * v.z + 0.35 * sin(1.7 * w * t + u.z * 40.0) + 0.2 * sin(0.37 * q * t + u.x * 40.0));
    if (f.climb > 0.0) {
      // Terns hang in the air, then fall on a fish
      float turn_ = t / (7.0 + 8.0 * u.z) + u.x, x = fract(turn_), dive = smoothstep(0.80, 0.9, x) * (1.0 - smoothstep(0.905, 0.99, x)) * step(0.45, hash12(vec2(floor(turn_), i)));
      p.y = mix(p.y, f.sink, dive);
    }
    float far_ = 1.0 - smoothstep(0.0, 1.0, (t + f.stay) / 160.0) * smoothstep(0.0, 1.0, (f.stay - t) / 160.0);
    p += vec3(cos(u.x * 40.0), 0.12, sin(u.x * 40.0)) * 1200.0 * far_ * far_;
  } else if (f.style == 6) {
    // Behind a boat: up along the wake, back again, down to the water for whatever the propellers have turned up
    // The clock starts anew every two hours: each of these curves then ends where it began
    vec2 w = floor((0.13 + 0.09 * u.z) * vec2(1.0, 1.31) * 1145.9156 + 0.5) / 1145.9156;
    float back = 9.0 + 46.0 * u.x * u.x + 9.0 * sin(w.x * t + u.y * 40.0), across = (4.0 + 15.0 * u.y) * sin(w.y * t + u.x * 40.0) + 3.0 * sin(3.0 * w.x * t + u.z * 40.0);
    float dip = smoothstep(0.93, 0.995, sin(2.0 * w.x * t + u.z * 40.0));
    p = f.at + vec3(f.more.x, 0.0, f.more.y) * (t - f.t);
    p.xz += beside(f.heading) * across - ahead(f.heading) * back;
    p.y += mix(2.6 + 7.5 * u.z + 1.8 * sin(2.0 * w.y * t + u.x * 40.0), 0.3, dip);
  } else if (f.style == 9) {
    // Carp that jump at the noise of an engine
    float every = f.stay, k = t / every + u.x, slot = floor(k), s = (k - slot) * every, up = 0.5 + 1.9 * hash12(vec2(slot, i)) * u.y, air = 0.9 * sqrt(up);
    vec2 q = hash22(vec2(slot + 0.5, i + f.seed)), way = ahead(q.x * 40.0);
    float then_ = t - s - f.t; // seconds from now to the moment it left the water
    p = f.at + vec3(f.more.x, 0.0, f.more.y) * then_;
    p.xz += beside(f.heading) * (q.y - 0.5) * 34.0 - ahead(f.heading) * (4.0 + 40.0 * q.x) + way * 2.2 * s;
    p.y += 4.0 * up * (s / air) * (1.0 - s / air) - 0.25;
    gGone = s > air;
  } else {
    // On its feet or on the water; frightened, it takes off, circles until the coast is clear and comes back
    int k = int(i + 0.5);
    vec4 spot = texelFetch(tFlocks, ivec2(k % 8, int(f.spots + 0.5) + k / 8), 0);
    p = spot.xyz;
    gYaw = spot.w;
    if (f.style == 8) {
      p.y += 0.02 * sin(t * 1.3 + u.x * 40.0);
      p.xz += 0.5 * vec2(sway(t * 0.6, u.x), sway(t * 0.6, u.y));
      gYaw += 0.5 * sway(t * 0.4, u.z);
    } else if (f.count > 1.5) {
      // A few steps, a stop, a few steps
      float k_ = t * 0.11 + u.x * 9.0, s = floor(k_) + smoothstep(0.55, 0.9, fract(k_));
      vec2 q = vec2(sin(s * 2.1 + u.y * 40.0), cos(s * 1.7 + u.z * 40.0));
      p.xz += 0.55 * q;
      gYaw += 1.6 * sin(s * 1.9 + u.x * 40.0);
    } else gYaw += 0.25 * sway(t * 0.15, u.z);
    float alarm = clamp(f.alarm + f.drift.x * (t - f.t), 0.0, 1.0);
    if (alarm > 0.0) {
      // Up steeply, away from whoever came too close, then round in a loose bunch until the coast is clear
      float late = f.count > 1.5 ? min(0.3, 9.0 / f.more.z) * u.x : 0.0, a = smoothstep(late, late + 0.7, alarm);
      float off_ = max(f.gap.y + f.drift.y * (t - f.t), 0.0), r = f.more.z * (0.75 + 0.5 * u.y), w = kind.cruise * 0.8 / r * (hash11(f.seed) < 0.5 ? 1.0 : -1.0), b = w * t + (f.count > 1.5 ? 0.9 * v.z : 0.0);
      vec3 air = f.at + vec3(vec2(cos(b), sin(b)) * r * exp(-off_ / 90.0) + ahead(f.seed * 2.4) * off_, f.more.w * (0.8 + 0.4 * u.z) + 0.05 * off_).xzy;
      if (f.count > 1.5) air += vec3(v.x, 0.3 * v.y, v.z) * 7.0;
      vec2 flee = spot.xz - uEye.xz;
      float d = length(flee);
      p = vec3(mix(p.xz, air.xz, a) + flee / max(d, 1.0) * 9.0 * a * (1.0 - a) * exp(-d * d / 400.0), mix(p.y, max(air.y, p.y), mix(a, sqrt(a), 0.6))).xzy;
      gRest = 1.0 - smoothstep(0.0, 0.05, a);
      gFear = 0.6 * a * exp(-off_ / 90.0);
    } else gRest = 1.0;
  }
  if (f.alarm > 0.0 && f.style < 7) {
    // They make way for whoever flies into them
    vec3 off = p - uEye;
    float d = length(off);
    gFear = f.alarm * exp(-d * d / 500.0);
    p += (off / max(d, 1.0) + vec3(0.0, 0.25, 0.0)) * 15.0 * gFear;
  }
  return p;
}

struct Pose {
  vec3 p, ahead_, right, up; // place and axes
  float arm, hand, fold, twist, lift; // angles of the wings in radians, and how far the beat lifts the body, metres
};
/** One bird at this moment: where it is, how it lies in the air and what its wings do. */
Pose poseOf(Flock f, Kind kind, float i) {
  // A jump of a fish is over too soon to look a quarter of a second back
  bool fish = f.style == 9;
  float D = fish ? 0.02 : 0.22;
  vec3 a = spotOf(f, kind, i, f.t - (fish ? 0.0 : D)), c = spotOf(f, kind, i, f.t + D), b = spotOf(f, kind, i, f.t);
  float rest = gRest;
  vec3 v = (c - a) / (fish ? D : 2.0 * D), pull = fish ? vec3(0.0) : (c - 2.0 * b + a) / (D * D);
  // It points into the air it flies through, not along the ground
  vec3 air = v - vec3(uWind.x, 0.0, uWind.y) * (fish ? 0.0 : f.style == 5 || f.style == 6 ? 0.6 : 0.15);
  if (f.style == 6) air.xz += ahead(f.heading) * 3.5;
  if (f.style == 7 || f.style == 8) air.xz = mix(air.xz, ahead(gYaw), smoothstep(0.0, 1.0, rest));
  air.y *= fish ? 1.0 : 0.55 * (1.0 - rest);
  Pose o;
  o.ahead_ = normalize(air + vec3(ahead(gYaw).x, 0.0, ahead(gYaw).y) * 1e-3);
  o.right = normalize(vec3(-o.ahead_.z, 0.0, o.ahead_.x));
  o.up = cross(o.right, o.ahead_);
  float h = hash12(vec2(i + 7.0, f.seed)), bank = clamp(atan(dot(pull, o.right) / 9.81), -1.15, 1.15) * (1.0 - rest);
  bank += (1.0 - rest) * 0.06 * sin(uTick * 0.9 + h * 40.0);
  float cb = cos(bank), sb = sin(bank);
  vec3 r = o.right * cb - o.up * sb;
  o.up = o.up * cb + o.right * sb;
  o.right = r;
  // Beats that fit into the clock without a jump
  float beat = floor(kind.beat * (0.93 + 0.14 * h) * 900.0 + 0.5) / 900.0, phase = 6.2831853 * fract(beat * uTick + h);
  float share = mix(kind.glide, kind.soaring, gSoar), rhythm = f.t + gRhythm;
  float slow = 0.5 + 0.3 * sin(rhythm * 0.42) + 0.2 * sin(rhythm * 0.97 + 2.0), work = share >= 1.0 ? 0.0 : share <= 0.0 ? 1.0 : smoothstep(share - 0.16, share + 0.1, slow);
  // Climbing and fleeing are hard work
  work = kind.beat < 0.5 ? 0.0 : max(work, max(gFear, smoothstep(1.2, 3.0, v.y) * (1.0 - gSoar)));
  float stroke = kind.stroke * work * (0.9 + 0.2 * sin(rhythm * 1.3)) * (1.0 + 0.35 * gFear), beatUp = max(cos(phase), 0.0);
  o.arm = mix(kind.arm, 0.12, work) + stroke * 0.78 * sin(phase);
  o.hand = mix(kind.hand, -0.05, work) + stroke * 0.62 * sin(phase - 1.05);
  o.fold = mix(kind.sweep, 0.1, work) + stroke * 0.75 * beatUp;
  o.twist = -stroke * 0.42 * cos(phase + 3.14159265);
  o.lift = -0.09 * stroke * kind.half_ * sin(phase + 0.5) * (1.0 - rest);
  o.p = b + o.up * o.lift;
  return o;
}

/** Moves a point of the flat wing to where it is in the beat, in the bird's own axes; n is turned with it. */
vec3 beatWing(vec3 p, inout vec3 n, Kind k, Pose o) {
  float side = p.x < 0.0 ? -1.0 : 1.0, x = abs(p.x) - k.at, j = k.wrist * k.half_, bent = smoothstep(-0.16, 0.16, (x - j) / k.half_), out_ = max(x, 0.0) / k.half_;
  float z = p.z - k.joint, y = p.y + z * o.twist * out_;
  // The hand swings back about the wrist, the elbow gives a little the other way
  float c = cos(o.fold * bent), s = sin(o.fold * bent), dx = x - j;
  vec2 q = bent > 0.0 ? vec2(j + dx * c - z * s * 0.6, dx * s + z * c) : vec2(x, z);
  q = vec2(q.x, q.y - 0.3 * o.fold * min(max(q.x, 0.0), j));
  float flex = o.hand * bent + 0.35 * o.twist * max(out_ - k.wrist, 0.0), a = o.arm, b = o.arm + flex, in_ = min(q.x, j), rest_ = max(q.x - j, 0.0);
  if (q.x < 0.0) a = b = 0.0;
  float sb = sin(b), cb = cos(b);
  vec3 r = vec3(k.at + in_ * cos(a) + rest_ * cb - y * sb, in_ * sin(a) + rest_ * sb + y * cb, q.y + k.joint);
  n = vec3(side * (abs(n.x) * sign(n.x * side + 1e-6) * cb - n.y * sb), n.x * side * sb + n.y * cb, n.z);
  r.x *= side;
  return r;
}
vec3 inWorld(Pose o, vec3 v) { return o.right * v.x + o.up * v.y - o.ahead_ * v.z; }
/** Where the detailed mesh gives way to the plain one: the wings span some thirty pixels there. Few stand, and they look like nothing else. */
float nearLimit(Kind k, Flock f, float pixel) { return k.half_ / (15.0 * pixel) * (f.style == 7 || f.style == 8 ? 4.0 : 1.0); }
