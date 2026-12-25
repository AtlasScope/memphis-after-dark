// Eleven thousand satellites, each one found from its orbit: the same formula as src/geo/orbits.ts, in kilometres.
uniform mat3 uTurn;          // the frame of the orbits to east, up, south
uniform vec3 uHere;          // from the centre of the Earth to the eye
uniform vec3 uSunward;       // in the frame of the orbits
uniform vec3 uSunHere;       // in the scene's
uniform vec4 uEra;           // days in the count, turns of the slowest orbit until then, extra height, 1 while these are the real satellites
uniform float uShare[6];     // by group of orbits: the share that is up,
uniform float uTurned[6];    // and how far the planes have turned
uniform float uMix[6];       // running total of the shares of the models
uniform vec4 uCurve[7];      // brightness of a model against its phase angle,
uniform vec2 uMeasured[7];   // and the angles between which that is known
uniform vec3 uLost[LOST];    // magnitudes sunlight has lost by the height at which it passed the ground
uniform vec2 uLow;           // the lowest of those heights and the step
uniform vec3 uShow;          // how far they are made visible, seconds of trail, seconds in one frame
in vec4 aOrbit;              // node, angle, rate, tilt
in vec4 aSeat;               // place in the queue, lot for the model, radius, group and model
in vec4 aFine;               // change of the rate, change of that, eccentricity in two parts, own brightness

const float TAU = 6.28318530718;

void main() {
  nowhere();
  int group = int(aSeat.w) / 16, model = int(aSeat.w) - group * 16;
  if (aSeat.x >= uShare[group] * 65536.0) return;
  float t = uEra.x;
  float rate = SLOWEST + aOrbit.z * RATE_STEP, tilt = radians(aOrbit.w / 500.0);
  float change = aFine.x * abs(aFine.x) * CHANGE_STEP, bend = aFine.y * abs(aFine.y) * BEND_STEP;
  float c = cos(tilt), s = sin(tilt);
  float a = FLOOR + aSeat.z * RADIUS_STEP, k = 0.5 * J2 * (EARTH / a) * (EARTH / a);
  float u = TAU * fract(aOrbit.y / 65536.0 + uEra.y + aOrbit.z * RATE_STEP * t + t * t * (0.5 * change + bend * t / 6.0));
  float q = TAU * (aOrbit.x / 65536.0 - 3.0 * k * (1.0 + k * (0.862 * c * c - 1.298)) * c * rate * t) + uTurned[group];
  // A satellite that sinks goes round faster, until it is down; one at work was higher before 2026.
  a = a * (1.0 - 0.6666667 * t * (change + 0.5 * bend * t) / rate) + (a > EARTH + 430.0 ? uEra.z : 0.0);
  if (a < EARTH + FALLEN) return;
  float cu = cos(u), su = sin(u), s2 = 2.0 * su * cu, c2 = 1.0 - 2.0 * su * su;
  float cq = cos(q), sq = sin(q);
  // Most are behind the Earth: a rough place is enough to know.
  vec3 up = vec3(uTurn[0][1], uTurn[1][1], uTurn[2][1]);
  if (dot(vec3(cu * cq - su * c * sq, cu * sq + su * c * cq, su * s), up) < 0.905) return;

  float ex = floor(aFine.z / 256.0);
  vec2 e = vec2(ex, aFine.z - ex * 256.0 - 128.0) * SHAPE_STEP;
  float r = a * (1.0 - e.x * cu - e.y * su + 0.5 * k * s * s * c2);
  float w = u + 2.0 * (e.x * su - e.y * cu) - 0.25 * k * (7.0 * c * c - 1.0) * s2;
  q += 1.5 * k * c * s2;
  tilt += 1.5 * k * c * s * c2;
  float cw = cos(w), sw = sin(w), ci = cos(tilt), si = sin(tilt);
  cq = cos(q); sq = sin(q);
  vec3 p = r * vec3(cw * cq - sw * ci * sq, cw * sq + sw * ci * cq, sw * si);
  vec3 speed = r * rate * TAU / 86400.0 * vec3(-sw * cq - cw * ci * sq, -sw * sq + cw * ci * cq, cw * si);
  speed -= 7.2921e-5 * vec3(-p.y, p.x, 0.0); // the ground turns with us

  vec3 away = uTurn * p - uHere;
  float range = length(away);
  vec3 d = away / range;
  if (d.y < 0.0) return;

  // Sunlight, or the last of it.
  float sunward = dot(p, uSunward);
  vec3 lost = vec3(0.0);
  if (sunward < 0.0) {
    vec3 low = p - sunward * uSunward;
    float far = length(low);
    float at = clamp((far - 6378.14 + 21.4 * low.z * low.z / (far * far) - uLow.x) / uLow.y, 0.0, float(LOST) - 1.001);
    lost = mix(uLost[int(at)], uLost[int(at) + 1], fract(at));
  }
  if (uEra.w < 0.5 && group < 5) {
    float lot = aSeat.y / 65536.0;
    for (int i = 0; i < 6; i++) if (lot < uMix[i]) { model = i; break; }
  }
  float phase = clamp(degrees(acos(clamp(-dot(d, uSunHere), -1.0, 1.0))), uMeasured[model].x, uMeasured[model].y);
  vec4 curve = uCurve[model];
  float mag = curve.x + phase * (curve.y + phase * (curve.z + phase * curve.w)) + 2.17147 * log(range / 1000.0) + aFine.w * TINT_STEP;

  // The air takes most of the blue: magnitudes per air mass, for a sky as hazy as the stars see it.
  vec3 air = vec3(0.11, 0.16, 0.27) + uHaze.x * 2500.0;
  vec3 light = pow(vec3(10.0), -0.4 * (lost + air / (d.y + 0.08)));
  float clear = through(d);

  float show = uShow.x;
  float size = uEye.z * mix(1.25, 1.6, show);
  float back = uShow.y * show + uShow.z; // seconds, negative when the clock runs backwards
  vec3 tail = normalize(away - uTurn * speed * back);
  if (!streak(d, tail, size, abs(back) > 1e-4 ? clamp(uShow.z / back, 0.0, 1.0) : 0.0, 2.0)) { nowhere(); return; }
  vSeen = shine(vec3(1.0, 1.0, 0.9) * light * 2.54e-9 * pow(10.0, -0.4 * mag), size) * clear;

  // Made visible: every one as clear as a bright star, whatever the hour, still brighter and fainter among themselves.
  // On the way into the shadow of the Earth they glow red for some seconds, and then stay as faint blue sparks.
  vec3 ember = pow(vec3(10.0), -0.1 * lost.r - 0.25 * (lost - lost.r));
  vec3 lit = vec3(1.0, 0.93, 0.80) * ember, dark = vec3(0.10, 0.19, 0.42) * smoothstep(8.0, 13.0, lost.g);
  float rank = clamp(1.45 - 0.13 * mag, 0.42, 1.3);
  // Clouds still hide them.
  vMade = (lit * rank + dark) * show * clear * added() * smoothstep(0.0, 0.12, d.y);
}
