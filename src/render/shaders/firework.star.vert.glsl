// firework.table.glsl goes before this. A star and the light it leaves behind it: a ribbon from where it is to where it was
// a moment ago. The path is that of a burning pellet in air: thrown out fast, braked at once, then sinking and drifting off.
// position: x along the ribbon (0 its end, 1 the star), y across
in vec2 aStar; // row of the shell, number of the star; 0 is the shell on its way up
uniform float uPixel, uClipY;
out vec2 vUv;         // across; behind the star in half widths
out vec3 vHead;
out vec3 vTrail;
out float vBorn;      // when this part of the trail was thrown off
flat out vec4 vSpark; // how much the trail glitters, seed, picture (0 star, 1 crackling, 2 paper), when it was drawn

// peony, chrysanthemum, willow, brocade, palm, ring, crossette, strobe, crackle, salute, comet, mine, confetti
const float DRAG[13] = float[13](2.3, 2.0, 1.45, 1.7, 1.3, 2.2, 1.9, 2.6, 2.3, 7.5, 1.0, 1.5, 3.0);
const float FALL[13] = float[13](3.6, 4.0, 8.2, 6.6, 7.0, 3.6, 4.4, 3.0, 3.6, 1.0, 5.0, 6.5, 1.1);
const float TAIL[13] = float[13](0.46, 1.25, 3.5, 2.8, 2.1, 0.46, 0.95, 0.05, 0.6, 0.3, 1.1, 0.7, 0.01); // seconds of light behind it
const float LINE[13] = float[13](5.0, 9.0, 14.0, 17.0, 26.0, 5.0, 14.0, 0.0, 4.0, 26.0, 34.0, 10.0, 0.0);  // candela a metre of it
const float HEAD[13] = float[13](260.0, 200.0, 26.0, 48.0, 200.0, 270.0, 240.0, 620.0, 210.0, 500.0, 320.0, 230.0, 0.0);
const float DUST[13] = float[13](0.0, 0.3, 0.85, 1.0, 0.75, 0.0, 0.5, 0.0, 0.2, 0.9, 0.8, 0.45, 0.0);     // how far it breaks up into sparks

vec3 gFrom, gDir, gPiece;
float gReach, gDrag, gFall, gSplit, gLee = 1.0;
vec3 fly(float s) {
  float e = 1.0 - exp(-gDrag * s), slip = s - e / gDrag;
  vec3 p = gFrom + gDir * gReach * e;
  p.y -= gFall * slip;
  p.xz += uGale * gLee * slip;
  if (s > gSplit) p += gPiece * (1.0 - exp(-3.4 * (s - gSplit)));
  return p;
}
Shell gShell;
vec3 climb(float s) {
  float q = 1.0 - saturate(s / gShell.rise);
  return vec3(mix(gShell.mortar.xz, gShell.burst.xz, 1.0 - pow(q, 1.35)), mix(gShell.mortar.y, gShell.burst.y, 1.0 - q * q)).xzy;
}
/** Where the sparks are that came off at s, w seconds ago. */
vec3 ember(bool rising, float s, float w) {
  vec3 p = rising ? climb(s) : fly(s);
  float slip = w - (1.0 - exp(-2.6 * w)) / 2.6;
  p.y -= 1.1 * slip;
  p.xz += uGale * slip;
  return p;
}

void main() {
  gShell = shellAt(aStar.x);
  int kind = gShell.kind;
  float k = aStar.y, u = position.x, age = gShell.age, now = age + gShell.rise;
  bool rising = k < 0.5;
  vec3 hue = gShell.color, dust = vec3(1.0, 0.36, 0.055);
  float head, line = LINE[kind], tail = TAIL[kind], until, glitter = DUST[kind], width = 0.22 + 0.012 * gShell.reach / 5.0, spread = 0.3, picture = 0.0;
  float clock = age, h = hash12(vec2(k, gShell.seed));
  vec2 g = hash22(vec2(k + 0.5, gShell.seed + 7.0));
  if (rising) {
    bool comet = kind == 10, gold = kind == 2 || kind == 3 || kind == 4;
    clock = now;
    until = gShell.rise * (comet ? 1.0 : 0.99);
    tail = comet ? 1.1 : gold ? 0.9 : 0.6;
    head = comet ? 420.0 : gold ? 60.0 : 26.0;
    line = comet ? 34.0 : gold ? 7.0 : 1.6;
    glitter = 0.85;
    hue = comet ? gShell.color : dust;
    if (kind == 11 || kind == 12) head = line = 0.0;
  } else {
    float n = max(gShell.count - 1.0, 1.0);
    k -= 1.0;
    gFrom = gShell.burst; gDrag = DRAG[kind]; gFall = FALL[kind]; gReach = gShell.reach; gSplit = 1e6; gPiece = vec3(0.0);
    // Evenly packed, as in the shell, but not quite, and every shell turned its own way
    float y = 1.0 - 2.0 * (k + 0.5) / n, a = k * 2.3999632, r = sqrt(max(1.0 - y * y, 0.0));
    vec3 axis = toward(1.0, gShell.seed), other = normalize(cross(axis, abs(axis.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0))), third = cross(axis, other);
    vec3 d = other * (r * cos(a)) + axis * y + third * (r * sin(a));
    d = normalize(d + (vec3(h, g) - 0.5) * 2.2 / sqrt(n));
    gReach *= 0.95 + 0.1 * g.x + (h > 0.95 ? 0.16 : 0.0);
    until = gShell.life * (0.86 + 0.22 * g.y);
    head = HEAD[kind];
    float style = fract(gShell.seed * 0.61803);
    if (kind == 0 || kind == 1) {
      if (style < 0.42 && fract(k * 0.618) < 0.34) { gReach *= 0.5; until *= 0.92; hue = gShell.second; } // a heart of another colour
      else if (style > 0.72) hue = mix(hue, gShell.second, smoothstep(0.46, 0.54, clock / until));        // all of them change at once
      dust = mix(hue, dust, kind == 1 ? 0.45 : 0.0);
    } else if (kind == 2 || kind == 3) {
      hue = kind == 2 ? dust : mix(dust, vec3(1.0, 0.7, 0.3), 0.6);
      dust = kind == 2 ? vec3(1.0, 0.36, 0.035) : vec3(1.0, 0.5, 0.11);
      // The tips light up once more before the end
      if (style > 0.5) { float tip = smoothstep(0.7, 0.76, clock / until); hue = mix(hue, gShell.second, tip); head *= 1.0 + 2.2 * tip; }
      width *= 0.8;
      spread = 0.42;
    } else if (kind == 4) {
      d = normalize(vec3(d.x, d.y * 0.7 + 0.28, d.z));
      hue = mix(dust, gShell.second, smoothstep(0.55, 0.7, clock / until));
      width *= 1.7;
      spread = 0.7;
    } else if (kind == 5) {
      a = (k + 0.3 * h) / n * 6.2831853;
      d = other * cos(a) + third * sin(a);
      if (style > 0.6 && mod(k, 3.0) < 0.5) { d = other * cos(a) + axis * sin(a); hue = gShell.second; }
      gReach = gShell.reach * (0.98 + 0.03 * g.x);
    } else if (kind == 6) {
      float parent = floor(k / 4.0), piece = k - parent * 4.0;
      vec2 q = hash22(vec2(parent + 31.0, gShell.seed));
      y = 1.0 - 2.0 * (parent + 0.5) / max(floor(n / 4.0), 1.0);
      a = parent * 2.3999632 + q.x;
      r = sqrt(max(1.0 - y * y, 0.0));
      d = normalize(other * (r * cos(a)) + axis * y + third * (r * sin(a)));
      vec3 one = normalize(cross(d, vec3(0.31, 0.9, -0.3))), two = cross(d, one);
      gReach = gShell.reach;
      gSplit = gShell.life * (0.42 + 0.03 * q.y);
      a = piece * 1.5707963 + q.y * 3.0;
      gPiece = (one * cos(a) + two * sin(a)) * gShell.reach * 0.42;
      until = gShell.life * (0.92 + 0.12 * q.x);
      if (piece > 0.5 && clock < gSplit) head = line = 0.0;
      hue = mix(gShell.color, gShell.second, smoothstep(gSplit, gSplit + 0.05, clock));
    } else if (kind == 7) {
      // Each star flares up several times a second, all of them out of step
      gReach *= 0.45 + 0.6 * sqrt(h);
      float f = 2.4 + 3.6 * g.x;
      head *= mix(step(0.78, fract(clock * f + g.y * 7.0)) * smoothstep(0.35, 0.9, clock), 0.35, uCalm);
      hue = mix(hue, vec3(0.95, 0.97, 1.0), 0.6);
    } else if (kind == 9) {
      hue = vec3(0.95, 0.93, 0.9); dust = vec3(1.0, 0.72, 0.4);
      gReach *= 0.5 + 0.9 * h;
      until *= 0.5 + 0.8 * g.y;
    } else if (kind == 11) {
      a = 6.2831853 * h;
      r = 0.05 + 0.24 * sqrt(g.x);
      d = normalize(vec3(cos(a) * r, 1.0, sin(a) * r));
      gReach = gShell.reach * (0.55 + 0.6 * g.y);
      dust = mix(hue, dust, 0.5);
    } else if (kind == 12) {
      a = 6.2831853 * h;
      r = 0.12 + 0.7 * g.x;
      d = normalize(vec3(cos(a) * r, 1.0, sin(a) * r));
      gReach = gShell.reach * (0.4 + 0.75 * g.y);
      gFall = 0.5 + 0.5 * hash12(vec2(k, 5.0));
      gLee = 0.12; // between houses there is hardly any wind
      if (mod(k, 2.0) < 0.5) hue = gShell.second;
      picture = 2.0;
    }
    gDir = d;
  }

  // The light behind it goes on glowing for a while after the star itself has burnt out
  float s1 = min(clock, until), s0 = max(clock - tail, !rising && kind == 6 && mod(k, 4.0) > 0.5 ? gSplit : 0.0);
  bool gone = clock <= 0.0 || s0 >= s1 || head + line <= 0.0;
  float s = mix(min(s0, s1), s1, u), w = max(clock - s, 0.0);
  vec3 p = ember(rising, s, w);
  float e = 0.012 + 0.01 * tail;
  vec3 t = ember(rising, s + e, w - e) - ember(rising, max(s - e, 0.0), min(w + e, clock));
  vec3 eye = uCam - p;
  float d = max(length(eye), 0.5), px = uPixel * d;
  eye /= d;
  t = normalize(t + vec3(1e-4, 2e-4, 0.0));
  vec3 across = cross(t, eye);
  float flat_ = length(across);
  across = flat_ > 0.02 ? across / flat_ : normalize(cross(eye, vec3(0.0, 1.0, 0.01)));
  float half_ = max(width + spread * w, 0.8 * px) + 0.45 * px;

  float born = rising ? 1.0 : smoothstep(0.0, 0.05, s), over = 1.0 - smoothstep(until * 0.84, until, s);
  float bright = rising ? 1.0 : gShell.strength * (0.8 + 0.4 * h) * gShell.each;
  // From afar fewer stars are drawn, and the eye takes them for one light
  bright *= 1.0 + 3.0 * smoothstep(1200.0, 5000.0, d);
  vec3 air = airBetween(p, d) * uExposure * 0.001 * mix(1.0, 0.25, uLens.a);
  // White hot for the first moment
  hue = mix(hue, vec3(1.0, 0.9, 0.75), rising ? 0.0 : 0.75 * exp(-clock * 9.0));
  vHead = clock < until ? hue * head * bright * (1.0 - smoothstep(until * 0.86, until, clock)) / (1.6 * half_ * half_) * air : vec3(0.0);
  vec3 cool = mix(dust, vec3(1.0, 0.16, 0.01), saturate(w / tail * 1.1 - 0.1) * glitter * 0.7);
  // While it flies fast its dust is spread thin
  float haste = rising ? 1.0 : pow(1.0 + gReach * gDrag * exp(-gDrag * s) / 26.0, -0.4);
  vTrail = mix(hue, cool, saturate(glitter * 1.4 + 0.1)) * line * haste * (glitter > 0.5 ? 1.0 : bright) * born * over * exp(-w * 2.2 / tail) * smoothstep(0.0, 0.3, u) / (2.0 * half_) * air;
  float behind = length(p - ember(rising, s1, max(clock - s1, 0.0)));
  vUv = vec2(position.y, behind / half_);
  vBorn = s;
  vSpark = vec4(glitter, gShell.seed + k * 3.7, picture, uNow);
  vec3 world = p + across * position.y * half_;
  if (u > 0.999) { world += t * half_; vUv.y = -1.0; }

  if (!rising && kind == 8 && clock > until * 0.8) {
    // Every star ends in a handful of small cracks
    float c = clock - until * 0.8 - 0.12 * g.x;
    gone = c < 0.0 || c > 0.6;
    vec3 middle = fly(until * 0.8);
    float size = max(1.6 + 3.4 * sqrt(max(c, 0.0)), 1.6 * px);
    vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), eye)), up = cross(eye, right);
    world = middle + (right * position.y + up * (u * 2.0 - 1.0)) * size;
    vUv = vec2(position.y, u * 2.0 - 1.0);
    vHead = vec3(1.0, 0.83, 0.55) * 200.0 * (1.0 - smoothstep(0.3, 0.6, c)) / (size * size * 0.3) * air;
    vTrail = vec3(0.0);
    vSpark.z = 1.0;
  } else if (picture > 1.5) {
    vec3 middle = fly(clock) + 0.35 * vec3(sin(clock * 1.7 + h * 40.0), 0.0, cos(clock * 1.3 + g.x * 40.0));
    float size = max(0.045, 0.75 * px), turn = clock * (3.0 + 5.0 * g.x) + h * 20.0;
    gone = clock <= 0.0 || middle.y < gShell.mortar.y || d > 260.0;
    vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), eye)), up = cross(eye, right);
    world = middle + (right * (position.y * cos(turn) - (u * 2.0 - 1.0) * sin(turn)) + up * (position.y * sin(turn) + (u * 2.0 - 1.0) * cos(turn))) * size;
    vUv = vec2(position.y, u * 2.0 - 1.0);
    // Paper in the light of the stage: it flashes whenever it turns its face
    vHead = hue * (0.0009 + 0.0085 * pow(abs(sin(turn * 1.7 + k)), 6.0)) * min(0.0016 / (size * size), 1.0) * air * 1000.0;
    vTrail = vec3(0.0);
  }
  if (world.y < uClipY || max(max(vHead.r, max(vHead.g, vHead.b)), max(vTrail.r, max(vTrail.g, vTrail.b))) < 1e-4) gone = gone || u > 0.999 || u < 0.001;
  gl_Position = gone ? vec4(2.0, 2.0, 2.0, 1.0) : toClip(world);
}
