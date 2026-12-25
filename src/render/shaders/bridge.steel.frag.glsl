// Painted steel: riveted plates, lacing bars, perforated covers, railings. Every pattern is worked out from metres on
// the face and averaged over the pixel, so that it melts into the right share of steel and sky instead of flickering.
#define MIRROR_FLOOR 0.0 // nothing shines in the dark inside of a truss
flat in float vBelong;
#define BELONG vBelong
#include <mad_surface>
uniform highp sampler2D tPaints; // a column a paint: linear colour and roughness; metal, rust, chalk, red upper sides
uniform sampler2D tHang;         // the hangers of the M bridge as a screen: one column a hanger, tie to arch
uniform float uLampOn;
uniform vec4 uCrack;             // place of the fracture of 2021 and how far it is shown
in vec3 vWorld;
in vec2 vFace;
in vec2 vLine;
in vec2 vShow;
in float vLamp;
flat in vec4 fFace;
flat in vec4 fNormal;
flat in vec4 fAxis;
flat in ivec4 fKind;
flat in vec3 fGlow0, fGlow1;
out vec4 outColor;

struct Skin {
  float cover;  // share of steel in the pixel
  float tone;   // brightness against the plain paint
  float cavity; // how much of the sky reaches it
  float rust;   // extra rust, 0 to 1
  vec2 tilt;    // lean of the surface along and across the face
};

/** Light of the hangers in kcd a metre; the table holds square roots. */
vec3 hang(vec2 s) { vec3 c = texture(tHang, vec2((s.x * 48.0 + 0.5) / 49.0, s.y)).rgb; return c * c * 0.0035; }

/** Two patterns laid over each other. */
float both(float a, float b) { return a + b - a * b; }

/** A domed head with its shadow, centred on q = 0. */
void rivet(inout Skin k, vec2 q, float r, float f) {
  float seen = 1.0 - smoothstep(0.45 * r, 1.1 * r, f), d = length(q) / r;
  if (seen <= 0.0 || d > 1.5) return;
  if (d < 1.0) { k.tilt += seen * q / r * 0.8; k.tone *= 1.0 + 0.05 * seen; }
  else { k.tone *= 1.0 - seen * 0.55 * (1.5 - d) * 2.0; k.rust += seen * 0.25 * (1.5 - d); }
}
/** A row of heads along x at a distance from the middle line. */
void rivetRow(inout Skin k, vec2 p, float y, float pitch, float r, float f) {
  float e = abs(p.y) - y;
  if (abs(e) > 1.5 * r) return;
  rivet(k, vec2(p.x - pitch * round(p.x / pitch), e * sign(p.y)), r, f);
}
/** The step where one plate ends on top of another: s is the distance from the edge, positive on the lower side. */
void ledge(inout Skin k, float s, vec2 dir, float f) {
  float seen = 1.0 - smoothstep(0.006, 0.03, f);
  if (seen <= 0.0 || abs(s) > 0.03) return;
  k.tone *= 1.0 - seen * 0.5 * falling(0.0, 0.022, s) * step(0.0, s);
  k.tilt += dir * seen * 0.7 * falling(0.0, 0.008, abs(s + 0.004));
  k.rust += seen * 0.3 * falling(0.0, 0.02, abs(s));
}

/** Lacing: flat bars from flange to flange, one every c metres. lean: metres along for a metre across. */
float lacing(vec2 p, float c, float lean, float bar, float dir, vec2 f) {
  float wide = bar * sqrt(1.0 + lean * lean);
  return stripes(p.x - dir * p.y * lean + 0.5 * wide, c, wide, f.x + f.y * lean);
}

/** slant: how far from above (or, negative, from below) the face is seen, rise over run. */
Skin skinOf(int pat, vec2 p, float h, float len, float P, vec2 f, float slant) {
  Skin k = Skin(1.0, 1.0, 1.0, 0.0, vec2(0.0));
  float fine = max(f.x, f.y);
  float edge = flangeOf(h);
  if (pat == RIVETED) {
    rivetRow(k, p, h - 0.055, 0.125, 0.018, fine);
    if (h > 0.34) rivetRow(k, vec2(p.x + 0.0625, p.y), h - 0.125, 0.125, 0.018, fine);
    if (h > 0.2) ledge(k, h - (h > 0.34 ? 0.16 : 0.10) - abs(p.y), vec2(0.0, -sign(p.y)), fine);
  } else if (pat == LATTICE || pat == ZIGZAG || pat == DIAMONDS || pat == STRIPS) {
    if (pat == STRIPS) edge = h - 0.25; // crossed bars half a metre wide between two solid plates
    float H = 2.0 * (h - edge), y = abs(p.y);
    if (pat == DIAMONDS) { edge = 0.03; H = 2.0 * (h - edge); }
    float c = pat == LATTICE ? max(H * 0.86, 0.3) : pat == STRIPS ? H * 0.86 : pat == ZIGZAG ? max(P, H * 0.9) : P;
    float bar = pat == DIAMONDS ? 0.045 : pat == STRIPS ? 0.13 : lacingOf(h), lean = c / H;
    float a, b;
    if (pat == ZIGZAG) {
      // One bar leaning each way in turn
      a = lacing(p, 2.0 * c, lean, bar, 1.0, f);
      b = lacing(vec2(p.x + c, p.y), 2.0 * c, lean, bar, -1.0, f);
    } else {
      a = lacing(p, c, lean, bar, 1.0, f);
      b = lacing(p, c, lean, bar, -1.0, f);
    }
    float flange = 1.0 - band(p.y, h - edge, f.y);
    k.cover = max(flange, both(a, b));
    // The second set of bars lies on the first
    float near = 1.0 - smoothstep(0.008, 0.035, fine);
    k.tone *= 1.0 - near * 0.18 * b * (1.0 - a);
    if (near > 0.0 && y < h - edge) {
      float t = mod(p.x - p.y * lean + 0.5 * c, c) - 0.5 * c;
      if (pat != ZIGZAG) rivet(k, vec2(p.x - 0.5 * c * round(p.x / (0.5 * c)), p.y), 0.016, fine + (abs(t) > 0.05 ? 1.0 : 0.0));
    }
    if (pat != DIAMONDS) {
      rivetRow(k, p, h - 0.5 * edge, pat == ZIGZAG ? c : 0.5 * c, 0.017, fine);
      ledge(k, y - (h - edge), vec2(0.0), fine);
    }
  } else if (pat == OVALS) {
    vec2 o = oval(h, P);
    float half_ = o.y, reach = o.x;
    vec2 q = vec2(p.x - P * (floor(p.x / P) + 0.5), p.y);
    float s = length(vec2(max(abs(q.x) - (reach - half_), 0.0), q.y)) - half_;
    float far = max(smoothstep(0.26 * P, 0.5 * P, f.x), smoothstep(1.2 * half_, 3.0 * half_, f.y));
    float ends = step(0.45 * P, min(p.x, len - p.x));
    k.cover = mix(1.0, mix(clamp(s / max(fine, 1e-3) + 0.5, 0.0, 1.0), meanCover(OVALS, h, P), far), ends);
    if (s > 0.0 && ends > 0.5) { float rim = falling(0.0, 0.03, s) * (1.0 - smoothstep(0.004, 0.02, fine)); k.tone *= 1.0 - 0.25 * rim; k.rust += 0.25 * rim; }
    rivetRow(k, p, h - 0.05, 0.12, 0.018, fine);
  } else if (pat == BATTENS) {
    k.cover = max(1.0 - band(p.y, h - edge, f.y), stripes(p.x + 0.17 * P, P, 0.34 * P, f.x));
    rivetRow(k, p, h - 0.5 * edge, 0.15, 0.017, fine);
  } else if (pat == SLOT || pat == GROOVE) {
    // Two plates with a gap between them, a hand's breadth in a chord and a foot in the end posts of the Frisco, tied
    // together every couple of metres
    float s = pat == SLOT ? 0.075 : 0.175, tie = pat == SLOT ? 0.5 : 0.09;
    k.cover = max(1.0 - band(p.y, s, f.y), stripes(p.x + 0.25, max(P, 2.4), tie, f.x));
    rivetRow(k, p, h - 0.055, 0.125, 0.018, fine);
    rivetRow(k, p, s + 0.05, 0.125, 0.018, fine);
  } else if (pat == WEB || pat == WELDED) {
    float x = p.x - P * round(p.x / P), rim = min(0.13, 0.25 * h);
    float up = abs(p.y) - (h - rim);
    if (pat == WEB) {
      // Angles along both flanges and upright every panel, all of them riveted on
      if (up < 0.0) {
        ledge(k, abs(x) - 0.055, vec2(sign(x), 0.0), fine);
        if (abs(x) < 0.055) { k.tone *= 1.05; rivet(k, vec2(x, p.y - 0.13 * round(p.y / 0.13)), 0.017, fine); }
      }
      ledge(k, -up, vec2(0.0, -sign(p.y)), fine);
      rivetRow(k, p, h - 0.5 * rim, 0.1, 0.017, fine);
    } else {
      float seen = 1.0 - smoothstep(0.02, 0.09, f.x);
      k.tone *= 1.0 - seen * 0.35 * falling(0.0, 0.05, abs(x - 0.03)) + seen * 0.12 * band(x, 0.012, f.x);
    }
    k.tone *= 1.0 - 0.10 * smoothstep(0.55 * h, h, -p.y);
  } else if (pat == BOLTED) {
    // Welded boxes joined by fields of high-strength bolts where they enter the gussets, with a hand hole behind them
    float x = min(p.x, len - p.x), field = 0.62;
    if (x < field + 0.5 && h > 0.12) {
      vec2 g = vec2(0.085, 0.085);
      if (abs(p.y) < h - 0.05 && x < field) rivet(k, vec2(x - g.x * (floor(x / g.x) + 0.5), p.y - g.y * round(p.y / g.y)), 0.017, fine);
      ledge(k, x - field - 0.03, vec2(1.0, 0.0), fine);
      k.rust += 0.12 * falling(field, field + 0.4, x);
    }
    float hole = length(vec2(max(abs(x - 1.75) - 0.09, 0.0), p.y)) - 0.075;
    if (len > 7.0 && h > 0.22 && h < 0.6) k.tone *= 1.0 - 0.85 * clamp(0.5 - hole / max(fine, 1e-3), 0.0, 1.0) * (1.0 - smoothstep(0.05, 0.15, fine));
  } else if (pat == BOLTS) {
    float g = 0.09;
    if (abs(p.y) < h - 0.03) rivet(k, vec2(p.x - g * (floor(p.x / g) + 0.5), p.y - g * round(p.y / g)), 0.017, fine);
    ledge(k, 0.02 - min(h - abs(p.y), min(p.x, len - p.x)), vec2(0.0), fine);
  } else if (pat == PICKETS) {
    k.cover = max(stripes(p.x, P, 0.026, f.x), max(1.0 - band(p.y, h - 0.12 * h, f.y), 0.0));
  } else if (pat == MESH) {
    // Posts and rails with a coarse grille between them: what shows of it in photographs is two thirds steel
    float frame = max(stripes(p.x + 0.025, P, 0.05, f.x), 1.0 - band(p.y, h - 0.03, f.y));
    float wire = both(stripes(p.x, 0.05, 0.02, f.x), stripes(p.y, 0.05, 0.02, f.y));
    k.cover = max(frame, wire);
    k.tone *= mix(0.8, 1.0, frame);
  } else if (pat == GRATING) {
    // Bar grating set upright: flat bars 5 by 25 mm lie level every 48 mm. Seen level it is a veil, seen from above or
    // below it closes. Posts every period, a seam at half height where two panels meet.
    float pitch = 0.048, show = min((0.005 + 0.025 * abs(slant)) / pitch, 1.0);
    float bars = mix(stripes(p.y, pitch, show * pitch, f.y), show, smoothstep(0.35, 0.8, f.y / pitch));
    float rods = stripes(p.x, 0.102, 0.006, f.x);
    float post = stripes(p.x + 0.04, P, 0.08, f.x), rim = 1.0 - band(p.y, h - 0.03, f.y);
    float seam = h > 1.0 ? band(p.y, 0.02, f.y) : 0.0, frame = max(post, max(rim, seam));
    k.cover = max(frame, both(bars, rods));
    k.tone *= mix(0.80 + 0.1 * rods, 1.12, frame);
    k.cavity = mix(0.7, 1.0, frame);
    k.tilt.y = clamp(slant * 5.0, -4.0, 4.0) * (1.0 - frame);
    if (frame > 0.5) rivet(k, vec2(p.x - P * round(p.x / P), p.y - 0.4 * round(p.y / 0.4)), 0.012, fine);
  } else if (pat == TIES) {
    k.cover = stripes(p.x, P, 0.58 * P, f.x);
  } else if (pat == GRATE) {
    float near = 1.0 - smoothstep(0.02, 0.08, fine);
    k.cover = mix(0.6, both(stripes(p.y, 0.04, 0.012, f.y), stripes(p.x, P, 0.012, f.x)) * 0.8 + 0.2, near);
    k.cover = max(k.cover, stripes(p.x + 0.02, 1.2, 0.04, f.x));
  } else if (pat == EDGES) {
    // Flat bars on edge; a thick pack is made of several, with a finger's breadth between them
    vec2 c = chainOf(P);
    float pitch = (2.0 * h - c.x) / (c.y - 1.0), x = p.y + h;
    k.cover = stripes(x, pitch, c.x, f.y);
    if (c.x > 0.12) k.tone *= 1.0 - 0.7 * stripes(mod(x, pitch) + 0.035, 0.085, 0.035, f.y);
  } else if (pat == POSTS) {
    // Stanchions with two cables or pipes
    float r = min(0.03, 0.04 * h + 0.006);
    k.cover = max(stripes(p.x + 0.025, P, 0.05, f.x), max(band(p.y - h + r, r, f.y), band(p.y - 0.05 * h, r * 0.8, f.y)));
  } else if (pat == RIBS) {
    float a = sin(p.y * 2.0 * PI / P), seen = 1.0 - smoothstep(0.2 * P, 0.6 * P, f.y);
    k.tilt.y += seen * 0.5 * a;
  }
  return k;
}

void main() {
  float cover = fFace.w;
#ifdef THIN
  float r = 0.9;
  cover *= smoothstep(-r, r, vLine.x + vLine.y) - smoothstep(-r, r, vLine.x - vLine.y);
#endif
  if (cover < 0.004) discard;
  vec3 w = vWorld;
  int pat = fKind.x;
  vec2 dx = dFdx(vFace), dy = dFdy(vFace);
  vec2 f = vec2(length(vec2(dx.x, dy.x)), length(vec2(dx.y, dy.y)));
  float h = fFace.x, len = fFace.y;
  vec2 p = vFace;

  vec3 A = fAxis.xyz, N = fNormal.xyz, B = cross(N, A), V = uCam - w;
  if (B.y < 0.0) B = -B;
  float slant = dot(V, B) / max(abs(dot(V, N)), 1e-3);
  Skin k = Skin(1.0, 1.0, 1.0, 0.0, vec2(0.0));
#ifdef THIN
  if (fKind.y == SCREEN)
#endif
  k = skinOf(pat, vec2(p.x, clamp(p.y, -h, h)), h, len, max(fFace.z, 0.02), f, slant);
  cover *= k.cover;
  if (cover < 0.004) discard;
  float inner = fAxis.w;
#ifdef THIN
  // A strip stands for all sides of a hollow member at once, and what shows of the inner ones lies in the dark
  k.tone *= 1.0 - 0.77 * inner;
  inner = 0.0;
#else
  k.tone *= 1.0 - 0.55 * inner; // the sun does not get in there either
#endif
#ifndef THIN
  if (fKind.y == ROUND) {
    float t = p.y / (h * 2.0 / PI);
    N = normalize(N * cos(t) + cross(A, N) * sin(t));
    B = cross(A, N);
  }
#endif
  N = normalize(N + A * k.tilt.x + B * k.tilt.y);

  int coat = fKind.z & 255;
  vec4 paint = texelFetch(tPaints, ivec2(coat, 0), 0), wear = texelFetch(tPaints, ivec2(coat, 1), 0);
  float dist = length(uCam - w), seed = fNormal.w;
  float footprint = max(f.x, f.y);
  // Weathering in the axes of the bar, so that streaks run along it and no two bars look alike
  vec2 q = vec2(p.x * 0.55 + seed * 91.0, p.y * 1.4 + seed * 37.0);
  float blotch = vnoise(q) * 0.6 + vnoise(q * 2.7 + 5.0) * 0.4;
  float grain = footprint < 0.3 ? vnoise(q * 11.0) : 0.5;
  float ends = exp(-min(p.x, len - p.x) * 1.1);
  float lie = smoothstep(0.55, 0.95, N.y), under = smoothstep(0.3, 0.9, -N.y), upright = 1.0 - smoothstep(0.35, 0.8, abs(N.y));

  vec3 albedo = paint.rgb;
  // Sun and rain turn the paint to chalk from above; dirt stays where water runs off slowly
  float chalk = wear.z * smoothstep(0.35, 0.75, blotch + 0.22 * lie + 0.10 * (seed - 0.5));
  albedo = mix(albedo, chalked(albedo), chalk * 0.75);
  // Dust and droppings lie grey on top of dark steel
  albedo = mix(albedo, vec3(0.155, 0.135, 0.128), lie * wear.z * (1.0 - smoothstep(0.08, 0.25, paint.g)) * (0.9 + 0.9 * blotch));
  // On the chords of the two railway bridges rain and sun have left bare rust, brick red
  albedo = mix(albedo, vec3(0.150, 0.052, 0.040) * (0.8 + 0.4 * blotch), lie * wear.w * (0.7 + 0.3 * blotch));
  // No two members were painted, washed or bleached alike
  albedo *= 1.0 + wear.z * 0.24 * (fract(seed * 5.77) - 0.5);
  albedo = mix(albedo, albedo * vec3(0.66, 0.74, 0.70), wear.z * falling(0.25, 0.62, blotch) * 0.5);
  float run = vnoise(vec2((fKind.y == ROUND ? p.y : dot(w.xz, normalize(vec2(N.z, -N.x) + 1e-4))) * 5.5, w.y * 0.22 + seed * 9.0));
  albedo *= 1.0 - upright * 0.22 * smoothstep(0.55, 0.85, run) - 0.16 * lie * (0.5 + blotch) - 0.10 * under;
  // Rust
  float need = 1.12 - 0.62 * wear.y - 0.22 * ends - 0.35 * k.rust * wear.y - 0.10 * lie - 0.06 * under;
  float rust = smoothstep(need, need + 0.26, blotch * 0.8 + 0.35 * grain) * step(0.01, wear.y);
  rust = max(rust, upright * wear.y * smoothstep(0.72, 0.95, run + 0.25 * ends) * 0.55);
  albedo = mix(albedo, oxide(paint.rgb, 0.35 + 0.65 * grain * blotch), rust * 0.85);
  albedo *= k.tone * (0.94 + 0.12 * grain);
  if (pat == TIMBER) {
    // Ties: tarred black when new, silver after twenty summers, split along the grain and from the ends
    float close = 1.0 - smoothstep(0.004, 0.02, footprint), age = fract(seed * 7.31);
    float fibre = vnoise(vec2(p.x * 3.0 + seed * 40.0, p.y * 70.0)), split = vnoise(vec2(p.x * 1.6 + seed * 17.0, p.y * 23.0));
    albedo = mix(vec3(0.030, 0.025, 0.021), vec3(0.075, 0.064, 0.054), age * age) * (0.86 + 0.28 * blotch);
    albedo *= mix(1.0, (0.74 + 0.52 * fibre) * (1.0 - 0.7 * smoothstep(0.68, 0.78, split + 0.14 * ends)), close);
    if (wear.w > 0.0) albedo = mix(albedo, paint.rgb * (0.7 + 0.6 * blotch), wear.w * lie * (0.75 + 0.25 * smoothstep(0.5, 1.1, abs(p.x - 0.5 * len)))); // in ballast: dust
  }

  Surface s;
  s.metal = wear.x * (1.0 - rust);
  s.rough = mix(paint.a, 0.92, max(rust, chalk * 0.5));
  s.ao = float(fKind.z >> 8) / 31.0 * k.cavity * mix(1.0, 0.5, inner) * (1.0 - 0.45 * under);
  s.translucency = 0.0;
  s.height = 30.0;

  if (uCrack.w > 0.0 && dot(w - uCrack.xyz, w - uCrack.xyz) < 1.2) {
    // Side plate, top and bottom cover torn through beside the weld; bare metal along the edges
    vec3 c = w - uCrack.xyz;
    float wander = 0.05 * (vnoise(vec2(w.y * 9.0, 3.0)) - 0.5) + 0.018 * (vnoise(vec2(w.y * 47.0, 8.0)) - 0.5) + 0.03 * (vnoise(vec2(w.z * 14.0, 1.0)) - 0.5);
    float gap = abs(c.x - wander) - 0.011 * uCrack.w;
    if (w.z < uCrack.z - 0.08 || abs(N.y) > 0.6) {
      albedo = mix(albedo, vec3(0.33, 0.31, 0.29), falling(0.012, 0.03, gap) * 0.8);
      albedo = mix(albedo, vec3(0.002), clamp(0.5 - gap / max(footprint, 1e-3), 0.0, 1.0));
    }
  }

  if (uWet > 0.0) { albedo *= mix(1.0, 0.72, uWet * (0.4 + 0.6 * lie)); s.rough = mix(s.rough, 0.22, uWet * (0.5 + 0.5 * lie)); }
  if (uSnow > 0.0) albedo = mix(albedo, vec3(0.78, 0.80, 0.84), uSnow * lie * step(0.0, 0.5 - inner));
  s.albedo = albedo;
  s.normal = N;

  // Roadway lamps, then the light shows: floods stand at the joints and shine along the members
  vec3 E = uLampColor * vLamp * uLampOn;
  if (fKind.w == DARK && vShow.y > 0.0) {
    // On the Mud Island bridge it hangs inside: what faces out stays dark
    float a = vShow.y * 2.0 * PI;
    E *= 0.12 + 1.1 * clamp(0.25 + N.x * cos(a) + N.z * sin(a), 0.0, 1.0);
  }
  if (fKind.w == ARCH || fKind.w == INNER) {
    float far = len - p.x;
    E += (fGlow0 * 7.0 / (7.0 + p.x * p.x) + fGlow1 * 7.0 / (7.0 + far * far)) * (1.0 - 0.45 * inner) * (fKind.w == ARCH ? inward(N, w.z) : 1.0);
  } else if (fKind.w == NORTH) E += mix(fGlow0, fGlow1, p.x / len) * climb(vShow.y) * (1.0 - 0.3 * inner);
  else if (fKind.w == FENCE) E += mix(fGlow0, fGlow1, p.x / len) * 0.34 / (0.05 + p.y * p.y); // the strip runs just outside
  s.emissive = s.albedo / PI * E * (E == vec3(0.0) ? 0.0 : powerAt(w.xz));
  if (uKeyColor.g > 0.0) s.emissive += s.albedo / PI * uKeyColor * uCloudShadow * mirrored(w, N, uKeyDir, uWaterLevel, uTime, footprint) * mix(0.35, 1.0, s.ao) * (1.0 - 0.8 * inner);
  if (fKind.w == ROPE || fKind.w == STRIP) {
    // Lamps in a row: candela a metre over the width of the line, gathered into dots close by
    vec3 line = fKind.w == STRIP ? mix(fGlow0, fGlow1, p.x / len) : hang(vShow);
    float wide = 2.0 * h, dots = 1.0;
#ifndef THIN
    wide = 4.0 * h / PI;
#endif
    if (f.x < fFace.z) {
      vec2 o = vec2(p.x - fFace.z * (floor(p.x / fFace.z) + 0.5), p.y);
      dots = mix(1.0, fFace.z / 0.05 * falling(0.02, 0.03, length(o)), 1.0 - smoothstep(0.3, 1.0, f.x / fFace.z));
      s.albedo = mix(s.albedo, vec3(0.5), falling(0.03, 0.034, length(o)) * (1.0 - smoothstep(0.01, 0.03, f.x)));
    }
    s.emissive += line / max(wide, 0.02) * dots;
  }
  cover = min(cover, 1.0);
  outColor = vec4(shadeSurface(s, w) * cover, cover);
}
