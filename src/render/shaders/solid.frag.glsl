// One material for everything modelled by hand. Material ids and switch programs match pipeline/mesh_format.py.
#include <mad_surface>
#ifdef GLAZED
#include <mad_facade>
uniform highp sampler2D tGlazing; // one row of six texels per pattern
#endif
#ifdef FADED
uniform float uFade; // 1 near, 0 where this detail ends
#endif
uniform float uLampOn;
uniform vec4 uShow; // current colour and level of the light programme this object follows
uniform vec4 uSeason; // x dormant grass
in vec3 vWorld;
in vec3 vNormal;
in vec3 vColor;
in vec2 vUv;
in float vHeight;
in vec2 vShine;
flat in ivec3 vKind;
flat in vec4 vInst;
flat in int vState;
out vec4 outColor;

float on(int program) {
  if (program == 0) return uLampOn * powerAt(vWorld.xz);
  if (program == 1) return 1.0;
  if (program == 2) return uWindowLevel * powerAt(vWorld.xz);
  if (program == 3) return powerAt(vWorld.xz); // its level is in uShow
  bool lamps = (vState & 1) != 0;
  if (program == 4) return lamps ? 1.0 : 0.0;
  if (program == 5) return (vState & 2) != 0 ? 1.0 : lamps ? 0.12 : 0.0;
  if (program == 6) return lamps ? 1.0 : 0.0;
  float blink = step(0.5, fract(uTime * 1.5 + vInst.a));
  if (program == 7) return (vState & 4) != 0 ? blink : 0.0;
  if (program == 8) return (vState & 8) != 0 ? blink : 0.0;
  return 1.0;
}

vec3 hsv(vec3 c) {
  vec3 p = abs(fract(c.xxx + vec3(1.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0);
  return c.z * mix(vec3(1.0), saturate(p - 1.0), c.y);
}

void main() {
#ifdef FADED
  if (uFade < 1.0 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= uFade) discard;
#endif
  vec3 w = vWorld;
  float dist = length(uCam - w);
  int mat = vKind.x;
  Surface s;
  s.albedo = srgbToLinear(vColor);
  s.normal = normalize(gl_FrontFacing ? vNormal : -vNormal);
  s.rough = 0.88; s.metal = 0.0; s.ao = 1.0; s.translucency = 0.0; s.height = vHeight; s.emissive = vec3(0.0);
  float near = 1.0 - smoothstep(30.0, 140.0, dist);
  float paint = 0.0; // white lines on a deck
  vec2 px = fwidth(vUv) + 1e-4;
  float grime = fbm(w.xz * 0.7 + w.y * 0.45);

  if (mat == 1) { s.rough = 0.42; s.albedo *= 1.0 - 0.18 * near * smoothstep(0.45, 0.8, grime); }
  else if (mat == 2) { s.metal = 1.0; s.rough = 0.34; }
  else if (mat == 3) { s.albedo = s.albedo * 0.08; s.rough = 0.05; }
  else if (mat == 5) { s.albedo = vInst.rgb; s.rough = 0.24; }
  else if (mat == 6) { s.rough = 0.95; }
  else if (mat == 7) {
    // Glazing with rooms behind it, about 2.4 m by 3 m each.
    vec2 cell = floor(vUv / vec2(2.4, 3.0));
    float r = hash12(cell + vInst.a * 77.0 + floor(vNormal.xz * 3.0));
    float lit = smoothstep(0.0, 0.05, 0.72 - r);
    s.emissive = mix(blackbody(2900.0), blackbody(4200.0), hash12(cell * 1.7)) * lit * uWindowLevel * mix(0.004, 0.022, uNight);
    s.albedo = vec3(0.012); s.rough = 0.05;
  }
  else if (mat == 8) { s.translucency = 0.35; s.rough = 1.0; s.albedo *= 0.75 + 0.5 * vnoise(w.xz * 3.0 + w.y * 2.0); }
  else if (mat == 9) {
    vec2 br = vUv / vec2(0.215, 0.075);
    br.x += 0.5 * mod(floor(br.y), 2.0);
    vec2 bf = fract(br);
    float aa = near * saturate(1.0 - max(px.x / 0.1, px.y / 0.035));
    s.albedo *= 1.0 + aa * (0.25 * (hash12(floor(br)) - 0.5) + 0.3 * max(smoothstep(0.94, 0.98, bf.x), smoothstep(0.86, 0.94, bf.y)));
    s.albedo *= 0.88 + 0.24 * fbm(vUv * 0.4);
  }
  else if (mat == 10 || mat == 11) {
    vec2 j = vUv / (mat == 10 ? vec2(1.2, 0.6) : vec2(3.6, 2.4));
    if (mat == 10) j.x += 0.5 * mod(floor(j.y), 2.0);
    vec2 f = abs(fract(j) - 0.5);
    float line = max(smoothstep(0.485, 0.497, f.x), smoothstep(0.475, 0.495, f.y));
    s.albedo *= 1.0 - near * line * 0.35 * saturate(1.0 - max(px.x, px.y) * 12.0);
    s.albedo *= 0.86 + 0.28 * fbm(vUv * vec2(0.5, 0.18) + 3.0);
  }
  else if (mat == 12) { s.rough = 0.5; s.albedo *= 1.0 - near * 0.25 * smoothstep(0.5, 1.0, abs(fract(vUv.x / 0.28) - 0.5) * 2.0); }
  else if (mat == 13) {
    // Laced steel: zig-zag bars between two solid flanges.
    float t = abs(fract(vUv.x / 0.62 + vUv.y / 0.75) - 0.5), q = abs(fract(vUv.x / 0.62 - vUv.y / 0.75) - 0.5);
    float bars = min(t, q);
    float hole = smoothstep(0.10, 0.13, bars) * (1.0 - smoothstep(40.0, 120.0, dist));
    if (hole > 0.5) discard;
    s.rough = 0.6;
    s.albedo *= mix(0.72, 1.0, 1.0 - smoothstep(40.0, 120.0, dist));
  }
  else if (mat == 14 && vUv.x > 1800.0) {
    // Log siding at the Pyramid's foot: courses a third of a metre tall with a pale joint between them, every log weathered
    // its own way. uv in metres; the joint is an exact average over the pixel, so that the lines fade without flicker.
    const float tall = 0.336, wide = 0.115;
    float row = vUv.y / tall, foot = max(px.y / tall, 1e-3), id = floor(row), keep = saturate(1.5 - 2.5 * foot);
    vec2 e = row + foot * vec2(0.5, -0.5), k = floor(e + 0.5), q = 2.0 * wide * k + clamp(e - k, -wide, wide);
    float joint = saturate((q.x - q.y) / foot), x = vUv.x / 4.6 + 0.37 * id;
    float tone = 0.5 + 0.55 * hash12(vec2(floor(x), id)) + 0.45 * vnoise(vec2(vUv.x * 0.8, vUv.y * 19.0));
    s.normal = normalize(s.normal + vec3(0.0, 1.3 * (row - id - 0.5) * keep * (1.0 - joint), 0.0));
    s.albedo = mix(s.albedo * mix(1.0, tone, keep), vec3(0.70, 0.60, 0.50), joint);
    s.rough = 0.85;
  }
  else if (mat == 14 && vUv.x > 1536.0) {
    // Painted parts of the Pyramid in the light of coloured lamps: uv carries the hue, green to blue, and how strong.
    float k = vUv.y / 1024.0;
    s.rough = 0.6;
    if (uLampOn > 0.0) s.emissive = mix(vec3(0.003, 1.0, 0.24), vec3(0.0, 0.14, 1.0), (vUv.x - 1536.0) / 256.0) * k * k * 0.016 * on(vKind.z);
  }
  else if (mat == 14) {
    // Polished steel sheets 1.6 wide and 3.3 tall in uv, each a hair out of true, hung in strips. The level joints are
    // raised battens: a half round lip that catches the sun along its whole length and reads as a thin dark line without it.
    // uv.y raised by 320 sheets: the piece behind a sign, whose ao channel says how close the light at its back is.
    bool behind = vUv.y > 1024.0;
    vec2 size = vec2(1.6, 3.3), lay = vec2(vUv.x, vUv.y - (behind ? 1056.0 : 0.0)), c = lay / size, foot = max(px / size, vec2(1e-4)), f = fract(c) - 0.5;
    float keep = saturate(1.6 - 2.4 * max(foot.x, foot.y));
    vec3 T = normalize(vec3(s.normal.z, 0.0, -s.normal.x) + vec3(1e-5, 0.0, 0.0)), B = cross(s.normal, T);
    float strip = floor(c.x / 4.0);
    vec2 lean = (vec2(hash12(vec2(strip, 3.0)), hash12(vec2(strip, 8.0))) - 0.5) * 0.012 * saturate(1.5 - foot.x * 0.6);
    vec2 bow = lean + (f * 0.018 + (vec2(hash12(floor(c)), hash12(floor(c) + 71.0)) - 0.5) * 0.012) * keep;
    vec3 flatN = s.normal;
    s.normal = normalize(s.normal + T * bow.x + B * bow.y);
    s.metal = 1.0;
    s.rough = mix(0.2, 0.12, keep);
    // How much of the pixel a batten covers: the exact average of a pulse, so that lines thin out without flicker.
    const float wide = 0.017;
    vec2 e = c.y + foot.y * vec2(0.5, -0.5), k = floor(e + 0.5), q = 2.0 * wide * k + clamp(e - k, -wide, wide);
    float lip = saturate((q.x - q.y) / foot.y);
    float seam = smoothstep(0.5 - 0.004 - foot.x, 0.5 - 0.002, abs(f.x)) * keep;
    float sunny = saturate(dot(flatN, uKeyDir) * 4.0) * smoothstep(0.4, 4.0, uKeyColor.g * uCloudShadow);
    s.albedo *= 1.0 - 0.16 * seam - 0.55 * lip * (1.0 - sunny);
    s.metal -= 0.5 * lip;
    if (sunny > 0.0 && lip > 0.0) {
      // The sun's image on a horizontal cylinder: a streak that peaks where the half vector is square to the batten.
      vec3 V = normalize(uCam - w), H = normalize(V + uKeyDir);
      float along = dot(H, T), a2 = 0.0036, spread = along * along + a2 * (1.0 - along * along);
      s.emissive += vec3(0.78, 0.77, 0.75) * uKeyColor * uCloudShadow * sunny * lip * 0.16 * a2 / (spread * sqrt(spread));
    }
    // uv beyond 1024 marks sheets below the deck and the signs; there the ao channel carries how much dust the rain left.
    if (vUv.x > 1024.0) {
      float dust = 1.0 - vShine.y, fine = saturate(1.4 - px.x * 5.0), x = vUv.x;
      float run = vnoise(vec2(x * 1.6, vUv.y * 0.04)) * 0.7 + 0.5 * mix(0.5, vnoise(vec2(x * 7.0, vUv.y * 0.1)), fine);
      dust *= smoothstep(0.5, 1.0, run) * 0.6;
      s.metal *= 1.0 - dust; s.rough = mix(s.rough, 0.6, dust);
      s.albedo = mix(s.albedo, vec3(0.62, 0.64, 0.66), dust);
      s.ao = 1.0 / max(vShine.y, 0.05);
    }
    if (behind) s.ao = 1.0 / max(vShine.y, 0.05);
    if (uLampOn > 0.0) {
      // Lamps at the foot throw narrow coloured beams up the south and west faces; the oval and the decks light the sheets
      // behind and below them. Places, widths, strengths and fall-off are read from a photograph of August 2024 squared up
      // on the south face; 1 is what reads as a clear light at night. The west face is taken as its mirror image, and the
      // pace at which green and blue change places is a guess.
      const vec3 LAMPS[10] = vec3[10](vec3(-59.0, 15.9, 8.0), vec3(-45.0, 15.9, 1.6), vec3(-34.8, 12.0, 7.0), vec3(-23.6, 12.0, 8.0),
        vec3(-13.7, 12.0, 6.5), vec3(10.7, 12.0, 4.0), vec3(17.8, 12.0, 4.0), vec3(28.6, 12.0, 3.0), vec3(41.8, 12.0, 5.0), vec3(51.6, 15.5, 8.0));
      vec2 lit = vec2(0.0); // green, blue
      float x = mod(lay.x, 1024.0) * 0.789375 - 80.0, z = (lay.y - 9.9) * 1.10606 + 14.14;
      bool south = flatN.z > 0.6;
      if (z > 11.0 && (south || flatN.x < -0.6)) {
        vec3 V = normalize(uCam - w);
        float slant = saturate(dot(V, flatN));
        x = south ? x : -x;
        float ridge = max(x + (98.236 - z) * 0.78119, 0.0), beam = 0.0;
        float blue = 1.0 - smoothstep(-0.25, 0.25, sin(x * 0.034 + uTime * 0.04));
        for (int i = 0; i < 10; i++) {
          float h = max(z - LAMPS[i].y, 0.0), d = (x - LAMPS[i].x) / (0.3 + 0.13 * h / (1.0 + 0.08 * h));
          beam += LAMPS[i].z * exp(-0.5 * d * d - 0.46 * h / (1.0 + 0.03 * h)) * smoothstep(0.0, 0.7, h);
        }
        // Brushed steel seen almost edge on throws the light of the whole row forward, up to the top.
        beam = beam * (1.0 + 1.5 * lip) + 0.9 * pow(1.0 - slant, 12.0) * exp((14.0 - z) / 150.0);
        lit += beam * vec2(0.3 * (1.0 - blue), blue); // green looks as bright at a third of the power, and stays green
        lit += vec2(0.9, 0.3) * (0.06 * exp(-ridge / 3.0 + (24.0 - z) / 12.0) + 0.035 * exp(-ridge / 25.0));
        lit += vec2(0.3, 0.5) * exp(-16.0 * ridge * ridge) * smoothstep(18.0, 26.0, z);
        float deck = 0.13 * exp((min(z, 75.5) - 75.5) / 2.6) * (1.0 - smoothstep(6.0, 13.0, abs(x + 1.5)));
        lit += south ? vec2(deck, 0.0) : vec2(0.0, 3.0 * deck);
        if (south && z > 42.0 && z < 68.0) {
          // The rope of light at the back of the ring, mirrored in the steel and drawn out towards whoever looks.
          vec2 drawn = vec2(dot(V, T), dot(V, B)) / max(slant, 0.12), o = vec2(x - 0.28, z * 1.26896 - 69.99), r = vec2(15.8, 11.35);
          float weight = 0.13;
          for (int i = 0; i < 3; i++) {
            vec2 p = (o - drawn * (0.1 + 0.45 * float(i))) / r;
            float m = length(p), d = abs(m - 1.0) * m / max(length(p / r), 1e-3);
            lit.x += weight * exp(-max(d - 0.35, 0.0) / 0.6);
            weight *= 0.55;
          }
          if (behind) lit.x += 0.5 * (1.0 - vShine.y);
        }
      }
      vec3 glow = lit.x * vec3(0.003, 1.0, 0.2) + lit.y * vec3(0.0, 0.12, 1.0);
      s.emissive += (glow * (1.0 + 0.8 * lip) + lip * vec3(0.03, 0.05, 0.05)) * 0.0027 * on(vKind.z);
    }
  }
  else if (mat == 15) {
    // Satin metal or composite cladding in tall sheets of slightly different tone.
    vec2 size = vec2(1.25, 2.6), c = vUv / size, f = abs(fract(c) - 0.5);
    float keep = saturate(1.5 - 2.5 * max(px.x / size.x, px.y / size.y));
    s.metal = 0.35; s.rough = 0.42;
    s.albedo *= 1.0 + keep * (0.16 * (hash12(floor(c)) - 0.5) - 0.4 * max(smoothstep(0.485, 0.495, f.x), smoothstep(0.492, 0.498, f.y)));
  }
  else if (mat == 16) {
    // Boards along u, 14 cm wide.
    vec2 c = vec2(vUv.x / 2.6 + 0.37 * floor(vUv.y / 0.14), vUv.y / 0.14);
    float keep = saturate(1.5 - 3.0 * px.y / 0.14);
    s.rough = 0.78;
    s.albedo *= 1.0 + keep * (0.3 * (hash12(floor(c)) - 0.5) - 0.5 * smoothstep(0.44, 0.49, abs(fract(c.y) - 0.5)) + 0.16 * (fbm(vec2(vUv.x * 1.3, vUv.y * 22.0)) - 0.5));
  }
  else if (mat == 17) {
    // Shallow still water over a painted or stone floor.
    vec2 q = w.xz * 2.2;
    float t = uTime * 0.7;
    vec2 slope = vec2(vnoise(q + vec2(t, 0.0)) - vnoise(q + vec2(t + 0.35, 0.0)), vnoise(q.yx - vec2(0.0, t)) - vnoise(q.yx - vec2(0.35, t)));
    s.normal = normalize(vec3(slope.x * 0.10 * near, 1.0, slope.y * 0.10 * near));
    s.albedo *= 0.55; s.rough = 0.05;
  }
  else if (mat == 18) { s.albedo = vec3(0.015); s.rough = 0.35; }
  else if (mat == 19) {
    // Mown grass. Bermuda turns to straw after the first frost; the mower's stripes stay, they are in the vertex colours.
    s.albedo = mix(s.albedo, vec3(1.42, 1.12, 0.66) * mix(luma(s.albedo), 0.105, 0.5), uSeason.x * 0.82);
    s.albedo *= 1.0 + 0.3 * near * (vnoise(w.xz * 9.0) - 0.5) + 0.24 * (fbm(w.xz * 0.13) - 0.5);
    s.rough = 0.96;
  }
  // Letters with diodes behind a pale perforated face: grey by day, by night they shine in the vertex colour.
  else if (mat == 20) { s.albedo = vec3(0.52, 0.55, 0.53); s.rough = 0.5; }
  else if (mat == 21) {
    // Deck of a car park with worn white lines: one every 2.6 of uv.x and one along uv.y = 5.2, where two rows meet head to
    // head. Exact averages over the pixel, so that the lines melt into the deck without flicker.
    const float wide = 0.06;
    float foot = max(px.x / 2.6, 1e-3);
    vec2 e = vUv.x / 2.6 + foot * vec2(0.5, -0.5), k = floor(e + 0.5), q = 2.0 * wide / 2.6 * k + clamp(e - k, -wide / 2.6, wide / 2.6);
    vec2 r = clamp(vUv.y - 5.2 + px.y * vec2(0.5, -0.5), -wide, wide);
    paint = saturate(max((q.x - q.y) / foot, (r.x - r.y) / px.y)) * (0.55 + 0.45 * smoothstep(0.25, 0.6, vnoise(w.xz * 2.3)));
    s.albedo *= 0.88 + 0.24 * fbm(w.xz * 0.3);
    s.albedo = mix(s.albedo, vec3(0.6), paint);
  }
  else s.albedo *= 1.0 - 0.16 * near * smoothstep(0.4, 0.8, grime);

  s.ao *= vShine.y;
#ifdef GLAZED
  if (vKind.y > 0) {
    int k = vKind.y - 1;
#define TEXEL(i) texelFetch(tGlazing, ivec2(i, k), 0)
    vec4 a = TEXEL(0), b = TEXEL(1), c = TEXEL(2), d = TEXEL(3), e = TEXEL(4), f = TEXEL(5);
    Glazing g;
    g.size = a.xy; g.hw = a.zw; g.lift = b.x; g.recess = b.y; g.mull = b.zw;
    g.frame = c.rgb; g.bar = c.a; g.glass = d.rgb; g.mirror = d.a;
    g.blinds = e.x; g.arch = e.y; g.level = e.z; g.cool = e.w;
    g.use = int(f.x + 0.5); g.shop = f.y > 0.5; g.deck = f.z > 0.5; g.seed = f.w;
    vec2 q = vUv / g.size;
    glaze(s, g, floor(q), (fract(q) - 0.5) * g.size, px, normalize(w - uCam), 1.0, dist, g.use == 6 ? 1.0 : powerAt(w.xz));
  }
#endif

  if (uWet > 0.0 && s.normal.y > 0.3 && mat != 3 && mat != 7) { s.albedo *= mix(1.0, 0.65, uWet); s.rough = mix(s.rough, 0.15, uWet); }
  if (uSnow > 0.0) s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.4, 0.8, s.normal.y));

  if (vShine.x > 0.0) {
    float L = vShine.x;
    vec3 c = srgbToLinear(vColor);
    c /= max(luma(c), 0.02);
    if (vKind.z == 3) { c = uShow.rgb; L *= uShow.a; }
    if (mat == 18) {
      // A video wall seen from the street: blocks of colour that cut every few seconds, on a grid of diodes.
      float cut = floor(uTime / 4.0), k = hash12(vec2(cut, floor(vWorld.x * 0.01)));
      vec2 q = vUv * 0.35;
      vec3 a = hsv(vec3(k, 0.75, 1.0)), b = hsv(vec3(fract(k + 0.38), 0.6, 0.9));
      float wipe = smoothstep(-0.2, 0.2, vnoise(q * 1.4 + cut * 3.1 + vec2(uTime * 0.25, 0.0)) - 0.5);
      c = mix(a, b, wipe) * (0.35 + 0.9 * vnoise(q * 3.0 - vec2(uTime * 0.5, cut)));
      vec2 dots = 1.0 - smoothstep(0.2, 0.5, abs(fract(vUv / 0.05) - 0.5));
      c *= mix(1.0, dots.x * dots.y * 2.2, saturate(1.0 - max(px.x, px.y) / 0.02));
    }
    s.emissive += c * L * (1.0 + 1.5 * paint) * on(vKind.z);
    if (mat == 4) s.albedo = srgbToLinear(vColor) * 0.6;
  }
  outColor = vec4(shadeSurface(s, w), 1.0);
}
