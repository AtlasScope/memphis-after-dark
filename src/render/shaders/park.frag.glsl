// Paths, play areas, plazas and decks of the river parks, made to be looked at from eye height.
#define WET_GROUND
#include <mad_surface>
#include <mad_ortho>
#include <mad_detail>
uniform vec4 uSeason;
uniform float uLampOn; // share of lamps burning
uniform vec2 uReach; // metres: where the aerial picture starts to take over, and where it has
in vec3 vWorld;
in vec3 vNormal;
in vec3 vTone;
in vec2 vUv;
in float vEdge;
in float vLamp;
flat in ivec2 vKind;
out vec4 outColor;

/** Share of a pixel of width f around x that lies on stripes w wide, one every p. */
float stripes(float x, float p, float w, float f) {
  f = max(f, 1e-4);
  vec2 u = vec2(x + 0.5 * f, x - 0.5 * f);
  vec2 i = floor(u / p) * w + min(mod(u, p), vec2(w));
  return clamp((i.x - i.y) / f, 0.0, 1.0);
}
/** Irregular cells: distance to the nearest edge, a number of the cell, and the way to its middle. */
vec4 cells(vec2 p) {
  vec2 n = floor(p), f = p - n, mr = vec2(0.0), mg = vec2(0.0);
  float md = 8.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 g = vec2(i, j), r = g + 0.1 + 0.8 * hash22(n + g) - f;
    float d = dot(r, r);
    if (d < md) { md = d; mr = r; mg = g; }
  }
  float e = 8.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 g = vec2(i, j), r = g + 0.1 + 0.8 * hash22(n + g) - f, d = r - mr;
    if (dot(d, d) > 1e-4) e = min(e, dot(0.5 * (mr + r), normalize(d)));
  }
  return vec4(e, hash12(n + mg), mr);
}
mat2 turn(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
/** Concrete of the shared set without its joints: the inside of one of its slabs, folded back and forth. The joints of these
 *  paths are drawn here, along the paths and not along the compass. */
vec4 poured(vec2 en, vec2 ex, vec2 ey) {
  vec2 q = fract(en / 2.76) * 2.0, way = 1.0 - 2.0 * step(1.0, q); // 1.38 m there and 1.38 m back
  vec4 d = textureGrad(tDetail, vec3(0.02 + 0.46 * (1.0 - abs(q - 1.0)), 9.0), ex / 3.0, ey / 3.0);
  d.rg = 0.5 + (d.rg - 0.5) * way;
  return d;
}

void main() {
  vec3 w = vWorld;
  vec2 en = vec2(w.x, -w.z), ex = dFdx(en), ey = dFdy(en);
  float foot = max(length(ex), length(ey)), dist = length(uCam - w), grain = hash12(gl_FragCoord.xy);
  if (smoothstep(uReach.x, uReach.y, dist) > grain) discard;
  int kind = vKind.x;
  bool styled = vKind.y > 0, raised = vKind.y == 2; // raised: a deck in the air
  vec3 N = normalize(vNormal), tone = pow(max(vTone, 0.0), vec3(2.2)), albedo = tone;
  float close = 1.0 - smoothstep(0.008, 0.035, foot), mid = 1.0 - smoothstep(0.06, 0.4, foot);
  float big = vnoise(en * 0.06) - 0.5, mottle = vnoise(en * 0.8 + 3.0) - 0.5;
  float rough = 0.9, cavity = 1.0, wetness = 1.0, translucency = 0.0;
  vec2 fu = fwidth(vUv);
  int layer = -1;       // relief from the shared set, with its strength and its share of the tone
  float relief = 0.0, speck = 0.0, scale = 1.0;

  if (kind == 0) {
    // Cast concrete: saw cuts across the path every six feet and along it, a wider joint now and then
    float every = styled ? 3.05 : 1.83;
    float j = max(stripes(vUv.x + 0.004, every, 0.008, fu.x), styled ? 0.0 : stripes(vUv.y + 0.004, 2.44, 0.008, fu.y));
    j = max(j, stripes(vUv.x + 0.009, 12.81, 0.018, fu.x));
    vec2 id = floor(vec2(vUv.x / every, vUv.y / 2.44));
    albedo *= 1.0 + mid * (0.09 * (hash12(id + 9.0) - 0.5) + 0.10 * mottle) + 0.10 * big;
    // Broom marks run across the path; tyres of the carts and shoes leave a darker middle
    float broom = vnoise(vec2(vUv.x * 160.0, vUv.y * 5.0)) - 0.5;
    albedo *= 1.0 + close * 0.10 * broom;
    N = normalize(N + vec3(0.10 * broom * close, 0.0, 0.0));
    albedo *= 1.0 - 0.05 * mid * (1.0 - smoothstep(0.2, 1.6, abs(vUv.y)));
    albedo *= 1.0 - 0.62 * j;
    cavity = 1.0 - 0.5 * j;
    layer = 9; relief = 0.8; speck = 0.55;
  } else if (kind == 1) {
    // Smooth park asphalt, young and without patches; leaves and grit gather along the sides
    albedo *= 1.0 + 0.16 * big + 0.14 * mottle * mid;
    layer = 8; relief = 1.7; speck = 0.85; rough = 0.93;
  } else if (kind == 2) {
    // Stone dust rolled firm: finer in the trodden middle
    float fine = vnoise(en * 95.0) * 0.6 + vnoise(en * 41.0) * 0.4;
    albedo *= 1.0 + 0.18 * big + 0.16 * mottle * mid + close * 0.42 * (fine - 0.5);
    layer = 10; relief = 1.1; speck = 0.45; scale = 2.3;
  } else if (kind == 3) {
    // Shredded wood: short splinters in every direction
    vec2 q = en + 0.05 * vec2(vnoise(en * 6.0), vnoise(en * 6.0 + 7.0));
    float a = floor(vnoise(en * 2.1) * 6.0);
    vec4 c = cells(turn(a * 1.05) * q * vec2(13.0, 38.0));
    vec4 d = cells(turn(a * 1.05 + 1.3) * q * vec2(17.0, 44.0) + 5.0);
    float t = max(c.y, d.y * 0.92), gap = 1.0 - smoothstep(0.02, 0.10, min(c.x, d.x + 0.05));
    vec3 chip = mix(vec3(0.045, 0.026, 0.017), vec3(0.33, 0.215, 0.125), t * t);
    chip = mix(chip, luma(chip) * tone / luma(tone), 0.6); // old mulch goes grey, fresh chips are tan
    chip = mix(chip, vec3(luma(chip)) * vec3(1.05, 1.0, 0.94), 0.45 * hash12(vec2(c.y, d.y) * 91.0));
    albedo = mix(tone * (1.0 + 0.25 * mottle + 0.2 * big), chip * (luma(tone) / 0.125) * (1.0 - 0.6 * gap), close);
    N = normalize(N + vec3(c.z, 0.0, c.w) * 0.55 * close);
    cavity = 1.0 - 0.45 * gap * close;
    rough = 0.95;
  } else if (kind == 4) {
    // Poured rubber: granules of two colours, and on the play areas thin bands that ripple like water
    float g = hash12(floor(en * 330.0));
    albedo *= 1.0 + 0.10 * big + 0.08 * mottle * mid + 0.5 * close * (g > 0.82 ? 0.55 : g < 0.2 ? -0.45 : 0.0);
    if (styled) {
      float s = dot(en, vec2(0.62, 0.78)) + 0.55 * sin(dot(en, vec2(0.78, -0.62)) * 0.62) + 0.22 * sin(en.x * 1.3), f = max(fwidth(s), 1e-3);
      float band = stripes(s, 1.35, 0.13, f) + 0.6 * stripes(s + 0.42, 1.35, 0.06, f);
      albedo = mix(albedo, vec3(0.055, 0.155, 0.18) * (1.0 + 0.2 * mottle), 0.85 * band);
    }
    rough = 0.82;
    layer = 9; relief = 0.5; speck = 0.2; scale = 3.0;
  } else if (kind == 5) {
    albedo *= 1.0 + 0.1 * big;
    layer = 0; relief = 1.6; speck = 1.0; scale = 1.6; rough = 0.85; wetness = 0.5;
  } else if (kind == 6) {
    // Acrylic paint on asphalt, scuffed where feet turn
    float worn = smoothstep(0.55, 0.9, vnoise(en * 1.7) * 0.55 + vnoise(en * 9.0) * 0.45);
    albedo *= 1.0 + 0.10 * big + 0.08 * mottle;
    albedo = mix(albedo, vec3(0.12, 0.115, 0.11), 0.30 * worn * mid);
    layer = 8; relief = 0.9; speck = 0.35; rough = 0.62;
  } else if (kind == 7) {
    // Pavers in running bond, 30 by 15 centimetres
    vec2 size = styled ? vec2(0.305, 0.152) : vec2(0.40, 0.20), q = vUv;
    float row = floor(q.y / size.y);
    q.x += mod(row, 2.0) * size.x * (styled ? 0.0 : 0.5);
    vec2 id = vec2(floor(q.x / size.x), row);
    float gap = max(stripes(q.x, size.x, 0.006, fu.x), stripes(q.y, size.y, 0.006, fu.y)), fine = 1.0 - smoothstep(0.03, 0.14, foot);
    if (styled) {
      // "Rollin' by the River": violet blue, crossed by brown lines that run off at a slant; bands of blue, gold and green
      vec2 c = (id + 0.5) * size;
      float s = c.x, lane = fract((c.y + 0.16 * s) / 2.35), bay = mod(s, 34.0);
      if (lane < 0.13) albedo = vec3(0.235, 0.115, 0.075);
      if (bay < 1.5) albedo = vec3(0.115, 0.205, 0.365);
      else if (bay < 2.1) albedo = mod(id.y, 3.0) < 1.0 ? vec3(0.42, 0.29, 0.095) : vec3(0.30, 0.29, 0.40);
      else if (bay < 2.8) albedo = vec3(0.155, 0.195, 0.125);
      albedo = mix(tone, albedo, 1.0 - smoothstep(0.3, 1.6, foot));
    }
    albedo *= 1.0 + 0.10 * big + 0.10 * mottle * mid + fine * 0.26 * (hash12(id + 5.0) - 0.5);
    albedo *= 1.0 - 0.55 * gap * fine;
    cavity = 1.0 - 0.45 * gap * fine;
    layer = 9; relief = 0.7; speck = 0.6;
  } else if (kind == 8) {
    // Hardwood boards 14 centimetres wide, silvered by the weather
    float row = floor(vUv.y / 0.146), r = hash11(row * 1.7 + 3.0);
    float gap = stripes(vUv.y, 0.146, 0.008, fu.y), butt = stripes(vUv.x + r * 3.6, 3.66, 0.005, fu.x);
    float fine = 1.0 - smoothstep(0.02, 0.12, foot), fibre = vnoise(vec2(vUv.x * 3.0 + r * 40.0, vUv.y * 160.0)) - 0.5;
    albedo *= 1.0 + 0.12 * big + fine * (0.30 * (r - 0.5) + 0.22 * fibre * close);
    albedo *= 1.0 - 0.8 * max(gap, butt) * fine - 0.05 * (1.0 - fine);
    cavity = 1.0 - 0.6 * gap * fine;
    rough = 0.8;
  } else if (kind == 9) {
    // Flat sandstone, honey to rust, laid as it came from the quarry
    vec4 c = cells(en * 1.05);
    float gap = 1.0 - smoothstep(0.02, 0.05, c.x), fine = 1.0 - smoothstep(0.03, 0.2, foot);
    albedo *= mix(vec3(1.0), mix(vec3(0.78, 0.74, 0.72), vec3(1.2, 1.1, 0.95), c.y), 0.8 * fine) * (1.0 + 0.2 * mottle);
    albedo = mix(albedo, vec3(0.17, 0.145, 0.11), 0.75 * gap * fine);
    cavity = 1.0 - 0.4 * gap * fine;
    layer = 9; relief = 2.2; speck = 0.8;
  } else if (kind == 10) {
    // River stones the size of a fist, white, grey and tan; the styled kind is broken limestone, larger and sharp edged
    vec4 c = cells(en * (styled ? 4.4 : 8.5));
    float edge = smoothstep(0.02, styled ? 0.10 : 0.22, c.x), fine = 1.0 - smoothstep(0.02, styled ? 0.18 : 0.10, foot);
    vec3 stone = mix(vec3(0.30, 0.28, 0.25), vec3(0.58, 0.565, 0.54), c.y) * mix(vec3(1.0), vec3(1.08, 0.94, 0.78), step(0.7, fract(c.y * 7.0)));
    if (styled) stone *= 2.97 * luma(tone);
    albedo = mix(tone * 0.82 * (1.0 + 0.2 * mottle), stone * mix(0.32, 1.0, edge), fine);
    N = normalize(N - vec3(c.z, 0.0, c.w) * 1.1 * fine);
    cavity = mix(1.0, 0.45 + 0.55 * edge, fine);
    rough = 0.75;
  } else {
    // The strip beside the paving: colour of the picture a step further out, so that no pale rim is left
    vec2 out_ = vUv * 1.15 * (1.0 - vEdge), q = en + out_;
    float t = vEdge * 0.82 - 0.07 + 0.05 * (vnoise(en * 9.0) - 0.5) + 0.03 * (vnoise(en * 31.0) - 0.5);
    if (t < 0.0 || smoothstep(0.55, 0.76, t + 0.10 * (vnoise(en * 5.0) - 0.5)) > grain) discard;
    vec4 o = orthoGrad(q, ex, ey);
    albedo = min(o.rgb, vec3(0.16));
    float veg = o.a, lawn = fbm(en * 0.011) * 0.65 + fbm(en * 0.045 + 9.0) * 0.35;
    bool grass = veg > 0.24 + vnoise(en * 2.3) * 0.25;
    albedo = winterGrass(albedo, veg, lawn, uSeason.x);
    albedo = underTrees(albedo, o, uSeason.y, dist).rgb;
    albedo = mix(albedo, albedo * vec3(0.86, 1.10, 0.80), uSeason.w * veg);
    if (!grass) albedo = mix(albedo, vec3(0.085, 0.058, 0.038), 0.55); // mulch in the planting beds
    vec4 d = detailLayer(grass ? (lawn > 0.52 ? 1 : 0) : 2, en, ex, ey);
    albedo *= 2.0 * d.b * (grass ? mix(vec3(0.84, 0.70, 0.52), vec3(1.04, 1.07, 0.97), saturate(d.a * 1.3)) : vec3(1.0));
    N = normalize(N + vec3(-(d.r - 0.5), 0.0, d.g - 0.5) * 2.0);
    cavity = saturate(0.45 + d.a) * mix(0.72, 1.0, smoothstep(0.0, 0.12, t)); // a slight dip where turf meets stone
    rough = 0.96;
    wetness = 1.0 - 0.7 * veg;
  }
  if (layer >= 0 && mid > 0.0) {
    vec4 d = layer == 9 ? poured(en * scale, ex * scale, ey * scale) : detailLayer(layer, en * scale, ex * scale, ey * scale);
    albedo *= mix(1.0, 2.0 * d.b, speck * mix(mid * 0.5, 1.0, close));
    N = normalize(N + vec3(-(d.r - 0.5), 0.0, d.g - 0.5) * relief * close);
    cavity *= mix(1.0, saturate(0.5 + d.a), close * 0.5);
  }
  if (kind != 11) {
    // Dead leaves blow into the corners in autumn and stay until somebody sweeps
    float blown = uSeason.y * close * smoothstep(0.52, 0.8, vnoise(en * 0.55 + 21.0));
    if (blown > 0.0) {
      vec4 c = cells(en * 15.0);
      float leaf = step(0.72, c.y) * smoothstep(0.10, 0.16, c.x) * blown;
      albedo = mix(albedo, mix(vec3(0.16, 0.085, 0.035), vec3(0.30, 0.19, 0.08), fract(c.y * 13.0)), leaf);
      rough = mix(rough, 0.9, leaf);
    }
    float away = smoothstep(uReach.x * 0.5, uReach.y, dist);
    if (away > 0.0 && !raised) albedo = mix(albedo, orthoGrad(en, ex, ey).rgb, 0.7 * away);
  }

  float wet = uWet * wetness;
  if (wet > 0.0) {
    float hard = kind == 3 || kind == 11 || kind == 10 ? 0.0 : 1.0;
    float pool = hard * smoothstep(0.58, 0.70, vnoise(en * 0.23) * 0.7 + vnoise(en * 1.1) * 0.3 + 0.12 * (wet - 0.6)) * smoothstep(0.35, 0.8, wet) * step(0.97, vNormal.y);
    albedo *= mix(1.0, 0.62, wet);
    rough = mix(rough, mix(0.32, 0.05, pool), wet * (0.4 + 0.6 * hard));
    N = normalize(mix(N, vec3(0.0, 1.0, 0.0), max(pool, 0.3 * wet)));
  }
  if (uSnow > 0.0) {
    float lie = uSnow * smoothstep(0.4, 0.8, N.y - 0.2 * fbm(en * 0.5));
    albedo = mix(albedo, vec3(0.78, 0.80, 0.84), lie);
    rough = mix(rough, 0.9, lie);
  }
  Surface s;
  s.albedo = albedo;
  s.normal = N;
  s.rough = clamp(rough, 0.04, 1.0);
  s.metal = 0.0;
  s.emissive = albedo * vec3(1.32, 0.95, 0.56) * (vLamp * cavity * uLampOn * (vLamp > 0.0 ? powerAt(w.xz) : 0.0) / 3.14159); // warm lamps of our own
  s.ao = cavity;
  s.translucency = translucency;
  s.height = 0.0;
  outColor = vec4(shadeSurface(s, w), 1.0);
}
