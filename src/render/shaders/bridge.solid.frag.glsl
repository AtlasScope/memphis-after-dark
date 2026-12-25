// Concrete, stone, roadway, plates and roofs of the bridges, with the marks that sixty high waters leave on a pier.
#define MIRROR_FLOOR 0.0 // nothing shines where no sky gets in
#define WET_GROUND
flat in float vBelong;
#define BELONG vBelong
#include <mad_surface>
#include <mad_detail>
uniform highp sampler2D tPaints;
uniform highp sampler2D tLines;  // a row a stretch of deck: colour, worn lanes, then two texels a painted line
uniform vec4 uArches;            // west end of the lit arches (x), one over their length; origin of the older bridges (x, z)
uniform vec4 uOldAxis;           // their direction toward Arkansas (x, z), offset and scale of the place in the show
uniform float uLampOn;
uniform float uFlood;            // height of the highest water of the last months
in vec3 vWorld;
in vec3 vNormal;
in vec4 vUv;
in vec4 vLight;
flat in ivec2 fMat;
out vec4 outColor;
const int CONCRETE = 0, STONE = 1, ROADWAY = 2, ASPHALT = 3, PLATE = 4, PLANKS = 5, ROOF = 6, PAINTED = 7, JOINT = 8, CANVAS = 9, GLASS = 10, BARRIER = 11, GLOBE = 12;
const int LINES = 12; // as in pipeline/models/bridges/roads.py
const float RECORD = 14.84; // the highest water ever measured here, 48.7 feet on 10 February 1937

/** What a century of trains has left on the granite piers of the two railway bridges, read off photographs pier by pier:
 *  share of rust (x) and of soot (y). u: metres along the bridge, y: height, wall: 1 on the long sides and 0 at the noses,
 *  over: 1 above the ragged line down to which the slab on the lower noses keeps the rain off them. */
vec2 stainOf(float u, float y, float wall, float over, bool frisco) {
  float high = smoothstep(17.0, 27.0, y);
  vec2 nose, side = vec2(1.0, 0.25 * smoothstep(24.0, 30.0, y));
  if (frisco) {
    nose = y > 14.6 ? vec2(0.10, 0.80) : mix(vec2(0.60, 0.60), vec2(0.05, 0.25), over);
    if (u > 700.0) { nose = vec2(0.10, 0.12); side = vec2(0.42 - 0.2 * high, 0.15); } // the last pier, of paler stone
  } else if (u < 150.0) nose = vec2(0.30, 0.35); // on the bank in Memphis
  else if (u > 700.0) {
    nose = mix(vec2(0.55, 0.20), vec2(0.10, 0.10), high) + vec2(0.0, high * (1.0 - high));
    side = mix(vec2(1.0, 0.0), vec2(0.60, 0.20), high);
  } else nose = mix(vec2(0.97, 0.15), vec2(0.50, 0.50), high);
  return mix(nose, side, wall);
}

/** Masons cut no two blocks alike. x: along a course, in blocks of mean length; row: number of the course. Gives the left
 *  and the right end of the block there and its number. */
vec3 blockAt(float x, float row) {
  float c = floor(x), a = c + 0.34 * (hash12(vec2(c + 40.0, row)) - 0.5);
  if (x < a) return vec3(c - 1.0 + 0.34 * (hash12(vec2(c + 39.0, row)) - 0.5), a, c - 1.0);
  float b = c + 1.0 + 0.34 * (hash12(vec2(c + 41.0, row)) - 0.5);
  if (x >= b) return vec3(b, c + 2.0 + 0.34 * (hash12(vec2(c + 42.0, row)) - 0.5), c + 1.0);
  return vec3(a, b, c);
}

/** Paint on a stretch of deck: colour and coverage. uv: metres right of the centre line, metres along, metres inside the
 *  right and the left curb. */
vec4 paintAt(int deck, vec4 uv, vec2 f) {
  vec4 got = vec4(0.0);
  vec3 ink;
  for (int i = 0; i < LINES; i++) {
    vec4 a = texelFetch(tLines, ivec2(2 + i * 2, deck), 0); // reference, offset, width, kind
    if (a.z <= 0.0) break;
    vec4 b = texelFetch(tLines, ivec2(3 + i * 2, deck), 0); // from, to, offset and width at the far end
    if (uv.y < b.x || uv.y > b.y) continue;
    float k = (uv.y - b.x) / (b.y - b.x), wide = mix(a.z, b.w, k);
    float x = (a.x < 0.5 ? uv.x : a.x < 1.5 ? uv.z : uv.w) - mix(a.y, b.z, k);
    int kind = int(a.w + 0.5);
    float c;
    ink = kind == 2 || kind == 7 ? vec3(0.60, 0.37, 0.05) : vec3(0.62, 0.62, 0.59);
    if (kind < 4 || kind > 7) {
      c = band(x, 0.5 * wide, f.x);
      if (kind == 1) c *= stripes(uv.y, 12.192, 3.048, f.y);
      else if (kind == 3) c *= stripes(uv.y, 3.6576, 0.914, f.y);
      else if (kind == 8) { // ties, for whoever is too far away to see the real ones
        float age = hash11(floor(uv.y / 0.495) + 0.5);
        c *= stripes(uv.y - 0.133, 0.495, 0.229, f.y);
        ink = mix(vec3(0.030, 0.025, 0.021), vec3(0.075, 0.064, 0.054), mix(age * age, 0.33, smoothstep(0.1, 0.4, f.y)));
      } else if (kind == 9) ink = vec3(0.20, 0.17, 0.145); // a rail and the rust beside it
    } else {
      // Strips closed to traffic: slanting bars, or chevrons whose points look back (5) or ahead (6)
      float mid = x - 0.5 * wide, lean, s;
      if (kind == 5) { lean = 0.8; s = uv.y - lean * abs(mid); }
      else if (kind == 6) { lean = 1.0; s = uv.y + lean * abs(mid); }
      else { lean = kind == 7 ? 0.65 : a.y > 0.0 ? 0.5 : 1.1; s = uv.y + lean * x; }
      bool wideApart = kind == 4;
      c = band(mid, 0.5 * wide, f.x) * stripes(s, wideApart ? 15.24 : 6.096, wideApart ? 0.65 : 0.55, f.y + lean * f.x);
    }
    got = mix(got, vec4(ink, 1.0), c);
  }
  return got;
}

/** Metres to lift a face off itself before asking for its shadow. The lookup spreads over more than three texels, further
 *  than its own margin allows for where light falls at a slant, and that would lay stripes over every road. */
float clearOf(vec3 w, vec3 N) {
  float nl = dot(N, uKeyDir);
  if (uShadowOn < 0.5 || nl <= 0.0) return 0.0;
  int c = inBox((uShadowMat[0] * vec4(w, 1.0)).xyz) < 0.485 ? 0 : inBox((uShadowMat[1] * vec4(w, 1.0)).xyz) < 0.485 ? 1 : 2;
  return uShadowTexel[c] * max(3.4 * sqrt(max(1.0 - nl * nl, 0.0)) - 0.7 - 1.6 * sqrt(max(1.0 - nl, 0.0)), 0.0);
}

void main() {
  vec3 w = vWorld;
  int mat = fMat.x;
  float dist = length(uCam - w);
  vec3 N = normalize(gl_FrontFacing ? vNormal : -vNormal);
  vec2 en = vec2(w.x, -w.z), ex = dFdx(en), ey = dFdy(en);
  vec4 ux = dFdx(vUv), uy = dFdy(vUv);
  vec2 f = vec2(length(vec2(ux.x, uy.x)), length(vec2(ux.y, uy.y)));
  float foot = max(f.x, f.y);
  bool lanes = mat == ROADWAY || mat == ASPHALT;
  vec4 paint = lanes ? vec4(0.0) : texelFetch(tPaints, ivec2(fMat.y, 0), 0), wear = lanes ? vec4(0.0) : texelFetch(tPaints, ivec2(fMat.y, 1), 0);
  float upright = 1.0 - smoothstep(0.35, 0.8, abs(N.y)), lie = smoothstep(0.6, 0.95, N.y), under = smoothstep(0.3, 0.9, -N.y);
  float round_ = vUv.x; // metres along a wall, level; round a column too
  float big = vnoise(vec2(round_ * 0.23, w.y * 0.17) + 3.0), mid = vnoise(vec2(round_, w.y) * 0.9 + N.xz * 7.0), close = 1.0 - smoothstep(0.012, 0.06, foot);
  Surface s;
  s.albedo = paint.rgb; s.normal = N; s.rough = paint.a; s.metal = wear.x; s.emissive = vec3(0.0); s.ao = vLight.w * (1.0 - 0.5 * under); s.translucency = 0.0; s.height = vLight.y;
  float wet = uWet, snowy = lie;

  if (lanes) {
    vec4 look = texelFetch(tLines, ivec2(0, fMat.y), 0), track = texelFetch(tLines, ivec2(1, fMat.y), 0);
    bool slab = mat == ROADWAY, stones = look.a < 0.0; // ballast is no road, but it lies on the ground like one
    look.a = max(look.a, 0.0);
    float t = vUv.x, y = vUv.y;
    float wide = vnoise(en * 0.045) - 0.5, mottle = vnoise(en * 0.7 + 3.0) - 0.5;
    s.albedo = look.rgb * (1.0 + 0.20 * wide + 0.12 * mottle * (1.0 - smoothstep(0.3, 2.0, foot)));
    s.rough = 0.92;
    // Traffic darkens a broad band in every lane, tyres polish two tracks in it, oil drips between them
    float lane = ((track.x < 0.5 ? abs(t) : track.x < 1.5 ? vUv.z : vUv.w) - track.y) / track.z;
    float inLane = step(0.0, lane) * step(lane, track.w) * step(0.35, min(vUv.z, vUv.w)), sharp = 1.0 - smoothstep(0.8, 3.0, f.x);
    float l = fract(lane) - 0.5, worn = look.a * (0.75 + 0.5 * vnoise(vec2(y * 0.03, floor(lane) * 7.0 + sign(t))));
    float broad = 1.0 - smoothstep(0.26, 0.46, abs(l)), wheel = exp(-squared(abs(l) - 0.24) / 0.0065), oil = exp(-l * l / 0.006) * (0.6 + 0.8 * vnoise(vec2(y * 0.3, lane * 3.0)));
    // Trucks keep to the middle and the right
    float heavy = track.w > 1.5 ? mix(0.75, 1.2, smoothstep(0.5, 1.5, lane)) : 1.0;
    s.albedo *= 1.0 - inLane * worn * mix(0.15, heavy * (0.17 * broad + 0.07 * wheel + 0.13 * oil), sharp);
    s.rough -= 0.12 * wheel * sharp * inLane;
    snowy *= 1.0 - inLane * (0.75 * wheel + 0.3 * oil);
    // Dirt gathers along the kerbs
    float gutter = min(vUv.z, vUv.w);
    s.albedo *= mix(vec3(1.0), vec3(0.74, 0.70, 0.64), falling(0.1, 1.3, gutter + 0.6 * mottle));
    if (slab) {
      float j = stripes(y + 0.01, 11.43, 0.03, f.y) * 0.8;
      float id = hash12(vec2(floor(y / 11.43), floor(t / 3.7)));
      s.albedo *= 1.0 + 0.09 * (id - 0.5);
      // Patches of newer concrete, squared off
      vec2 c = vec2(3.75, 6.2), k = floor(vec2(t, y) / c);
      vec3 r = hash32(k + 21.0);
      if (r.x < 0.045) { vec2 d = abs(vec2(t, y) - (k + 0.5) * c) - vec2(0.7 + r.y, 0.8 + 1.8 * r.z); float e = max(d.x, d.y); s.albedo *= 1.0 + 0.30 * falling(-foot, foot, e) * (r.y - 0.25) - 0.4 * band(e, 0.02, foot); }
      s.albedo *= 1.0 - j;
      // Grooves sawn across the lanes
      float groove = 1.0 - smoothstep(0.004, 0.012, f.y);
      if (groove > 0.0) { float a = sin(y * 2.0 * PI / 0.025); s.albedo *= 1.0 - 0.10 * groove * smoothstep(0.2, 1.0, a); }
    }
    if (stones) {
      s.albedo *= mix(0.42, 1.0, smoothstep(0.7, 1.7, abs(t) + 0.3 * mottle)); // oil and brake dust under the trains
      // A bed of stones is never even: from where single ones no longer show it still looks coarse
      float grain = (vnoise(en * 4.3) - 0.5) * (1.0 - smoothstep(0.10, 0.30, foot)) + (vnoise(en * 9.7 + 5.0) - 0.5) * (1.0 - smoothstep(0.04, 0.12, foot));
      s.albedo *= 1.0 + 0.55 * grain;
    }
    if (close > 0.0) {
      vec4 d = detailLayer(stones ? 10 : slab ? 9 : 8, en, ex, ey);
      s.albedo *= mix(1.0, 2.0 * d.b, close * (stones ? 1.0 : 0.85));
      s.normal = normalize(N + vec3(-(d.r - 0.5), 0.0, d.g - 0.5) * (stones ? 3.0 : 1.8) * close);
      if (stones) s.ao *= mix(1.0, clamp(0.4 + d.a, 0.0, 1.0), close * 0.7);
    }
    vec4 line = paintAt(fMat.y, vUv, f);
    float flake = mix(0.8, smoothstep(0.15, 0.45, 0.6 * vnoise(en * 26.0) + 0.4 * vnoise(en * 7.0)), stones ? 0.0 : close);
    s.albedo = mix(s.albedo, line.rgb * (0.88 + 0.2 * mottle), line.a * flake);
    s.rough = mix(s.rough, 0.6, line.a * flake);
  } else if (mat == CONCRETE || mat == BARRIER) {
    float y = w.y;
    s.albedo *= 0.90 + 0.20 * big + 0.12 * (mid - 0.5);
    // Pours: a line every sixteen feet, the marks of the forms in between. Rain has washed broad pale and dark tongues
    // down the walls, and here and there a thread of lime runs out of a crack.
    float pour = 1.0 - smoothstep(0.03, 0.2, foot);
    if (vUv.z > 2.0 && upright > 0.3) {
      // Mud Island: deep joints ten feet apart, soot running down from the bearings, lime from the shoulders
      float t = vUv.w - y, tongue = vnoise(vec2(round_ * 2.3, y * 0.13 + 3.0)) * 0.65 + vnoise(vec2(round_ * 6.1, y * 0.21)) * 0.35;
      s.albedo *= 1.0 - 0.62 * stripes(y - 17.19, vUv.z, 0.05, f.y) - 0.10 * stripes(y - 17.19 + 0.10, vUv.z, 0.2, f.y);
      if (vUv.w > 20.0) {
        float soot = (1.0 - smoothstep(0.5, 9.0, t + 5.0 * (tongue - 0.5))) * (0.35 + 0.65 * smoothstep(0.35, 0.65, tongue)) * (vUv.w > 30.0 ? 1.0 : 0.45);
        s.albedo = mix(s.albedo, s.albedo * vec3(0.33, 0.31, 0.30), soot);
      } else s.albedo = mix(s.albedo, vec3(0.50, 0.48, 0.45), (1.0 - smoothstep(0.2, 2.6, t + 3.2 * (0.62 - tongue))) * smoothstep(0.42, 0.62, tongue) * 0.7);
    } else if (upright > 0.5) {
      s.albedo *= 1.0 - upright * pour * (0.16 * stripes(y + 0.4, 4.88, 0.03, f.y) + 0.05 * stripes(y + 0.4, 1.22, 0.02, f.y) + 0.04 * stripes(round_, 1.22, 0.02, f.x));
      float run = vnoise(vec2(round_ * 0.9, y * 0.06 + 7.0)), thin = vnoise(vec2(round_ * 3.7, y * 0.11));
      s.albedo *= 1.0 - upright * (0.13 * smoothstep(0.5, 0.9, run) + 0.07 * smoothstep(0.5, 0.95, thin) - 0.05);
      vec2 lime = vec2(floor(round_ / 0.7), floor(y / 7.0 + hash11(floor(round_ / 0.7))));
      vec3 at = hash32(lime + 11.0);
      float wander = (at.x - 0.5) * 0.46 + 0.06 * (vnoise(vec2(y * 0.6, lime.x)) - 0.5) + 0.016 * (vnoise(vec2(y * 4.3, lime.x + 5.0)) - 0.5), drop_ = fract(y / 7.0 + hash11(lime.x));
      float thread = band(round_ - (lime.x + 0.5) * 0.7 - wander, 0.006 + 0.026 * vnoise(vec2(y * 2.1, lime.x + 9.0)), max(f.x, 0.012)) * step(at.y, 0.07) * smoothstep(0.05, 0.6, drop_) * step(drop_, 0.42 + 0.5 * at.z);
      s.albedo = mix(s.albedo, vec3(0.56, 0.54, 0.50), upright * thread * 0.5);
    }
    s.albedo *= 1.0 - 0.28 * under - 0.10 * lie * mid - 0.34 * lie * stripes(vUv.x + 0.01, 2.44, 0.022, f.x);
    if (mat == BARRIER) {
      // Precast pieces of twenty feet, slits for the rain low on their faces, notches under the foot. The way over the
      // section is 1.869 m long, so its height above the foot can be told on both faces.
      float d = min(vUv.y, 1.869 - vUv.y), x = vUv.x, piece = floor(x / 6.096), u = x - piece * 6.096;
      s.albedo *= 0.90 + 0.18 * hash11(piece + 3.0);
      float dark = stripes(x + 0.01, 6.096, 0.02, f.x) * 0.7;
      dark = max(dark, stripes(u - 1.25, 0.3, 0.035, f.x) * step(1.2, u) * step(u, 4.86) * band(d - 0.40, 0.075, f.y) * 0.85);
      dark = max(dark, stripes(x - 1.27, 3.048, 0.5, f.x) * band(d, 0.055, f.y) * 0.8);
      // Tyres have rubbed along the foot
      dark = max(dark, 0.35 * smoothstep(0.5, 0.8, vnoise(vec2(x * 0.30, d * 5.0))) * band(d - 0.33, 0.28, f.y));
      s.albedo *= 1.0 - dark;
    }
  } else if (mat == STONE) {
    // Coursed blocks with rock faces, joints staggered. The third texture number is the height of a course, the fourth
    // what has run down the wall: on granite 1 along the sides and 0 at the noses, on limestone soot below zero
    float y = w.y, course = vUv.z > 0.1 ? vUv.z : 0.61, row = floor(y / course), up = y - (row + 0.5) * course;
    float block = course * (1.75 + 0.8 * hash12(vec2(row, 3.0))), x = vUv.x / block + hash12(vec2(row, 7.0));
    vec3 at = blockAt(x, row);
    float half_ = 0.5 * (at.y - at.x) * block, off = (x - at.x) * block - half_, id = hash12(vec2(at.z, row));
    bool sooty = vUv.w < 0.0, granite = wear.y > 0.5 && !sooty;
    float seen = 1.0 - smoothstep(0.06, 0.45, foot), gap = sooty ? 0.020 : 0.012;
    float joint = max(1.0 - band(up, 0.5 * course - gap, f.y), 1.0 - band(off, half_ - gap, f.x));
    // Broken faces stand out from their joints and shade them: a hand's breadth of dusk round every block
    float shade = max(smoothstep(0.5 * course - 0.09 - f.y, 0.5 * course, abs(up)), smoothstep(half_ - 0.09 - f.x, half_, abs(off)));
    if (abs(N.y) < 0.8) { // shoulders are laid in courses like the walls
      s.albedo *= (1.0 + seen * ((sooty ? 0.44 : 0.34) * (id - 0.5)) - 0.36 * joint * seen) * (1.0 - 0.26 * shade * seen);
      s.albedo = mix(s.albedo, s.albedo * vec3(1.06, 0.98, 0.86), seen * step(0.7, id));
      float rough = 1.0 - smoothstep(0.02, 0.12, foot);
      if (rough > 0.0) {
        // The face of a block bulges between its drafted margins, broken in broad and in small flakes
        vec2 g = vec2(0.5 * off / half_, up / course), e = smoothstep(0.32, 0.5, abs(g)) * sign(g), q = vec2(vUv.x, y) * 3.3 + id * 40.0;
        float small = 0.55 * (1.0 - smoothstep(0.015, 0.045, foot));
        vec2 o = vec2(vnoise(q) - 0.5 + small * (vnoise(q * 4.1) - 0.5), vnoise(q + 19.0) - 0.5 + small * (vnoise(q * 4.1 + 19.0) - 0.5));
        vec3 T = normalize(vec3(N.z, 0.0, -N.x) + 1e-5);
        s.normal = normalize(N + rough * (T * (e.x * 0.35 + o.x * 0.55) + vec3(0.0, 1.0, 0.0) * (e.y * 0.35 + o.y * 0.55)));
        s.albedo *= 1.0 + rough * 0.2 * (o.x + o.y);
      }
      float run = vnoise(vec2(round_ * 1.7, y * 0.07 + 5.0)), broad = vnoise(vec2(round_ * 0.5 + 31.0, y * 0.05));
      s.albedo *= 1.0 - (sooty ? 0.10 : 0.24) * smoothstep(0.5, 0.85, run);
      float soot = 0.0;
      if (granite) {
        vec2 from = w.xz - vec2(-1160.0, 2090.0); // the frame of the old bridges, as in pipeline/models/bridges/lines.py
        float u = dot(from, vec2(-0.72279, -0.69107));
        bool frisco = dot(from, vec2(0.69107, -0.72279)) < 10.0;
        float ragged = y - 11.8 + 1.3 * (vnoise(vec2(round_ * 1.1, 3.0)) - 0.5) + 0.8 * (vnoise(vec2(round_ * 4.3, 8.0)) - 0.5);
        vec2 stain = stainOf(u, y, vUv.w, smoothstep(-0.3 - f.y, 0.3 + f.y, ragged), frisco);
        if (frisco && u > 700.0) s.albedo *= vec3(1.44, 1.65, 2.0);
        // Rust of the steel above has soaked into the stone, block by block
        float iron = clamp(stain.x * (0.8 + 0.4 * broad), 0.0, 1.0) * mix(1.0, 0.80 + 0.40 * hash12(vec2(at.z + 5.0, row)), seen);
        vec3 rust = mix(vec3(0.112, 0.060, 0.033), vec3(0.086, 0.031, 0.018), smoothstep(0.35, 0.85, iron));
        s.albedo = mix(s.albedo, rust * (0.74 + 0.52 * mid) * (1.0 - 0.35 * joint * seen), 0.96 * smoothstep(0.0, 0.8, iron));
        soot = stain.y * (0.7 + 0.6 * run);
      } else if (sooty) {
        // Under the trusses the exhaust of seventy years has settled in broad curtains, darker on some blocks than on
        // others. Floods wash it off below
        float curtain = 0.72 + 0.56 * vnoise(vec2(round_ * 0.8 + 9.0, y * 0.06)) + seen * 0.4 * (id - 0.5);
        soot = -vUv.w * curtain * mix(0.10, 1.0, smoothstep(10.0, 19.0, y + 4.0 * (broad - 0.5)));
      }
      s.albedo *= mix(vec3(1.0), vec3(0.17, 0.16, 0.155), clamp(soot, 0.0, 1.0));
      // Lime runs from the copings
      if (granite) s.albedo = mix(s.albedo, vec3(0.42, 0.39, 0.35), 0.35 * smoothstep(0.80, 0.95, vnoise(vec2(round_ * 2.6 + 0.5 * vnoise(vec2(y * 0.7, 4.0)), y * 0.16 + 9.0))) * smoothstep(23.0, 29.4, y));
    } else s.albedo *= 0.86;
    s.rough = 0.95;
  } else if (mat == PLATE) {
    // Gusset: rows of bolts or rivets over the whole plate, more rust at its edges
    vec2 p = vUv.xy, half_ = vUv.zw;
    bool face = vUv.z < 8.0 && vUv.z > 0.0;
    // Dust and droppings lie grey on top of dark steel
    s.albedo = mix(s.albedo, vec3(0.155, 0.135, 0.128), lie * wear.z * (1.0 - smoothstep(0.08, 0.25, paint.g)) * (0.9 + 0.9 * mid));
    float blotch = vnoise(p * 1.3 + w.xy * 0.31) * 0.6 + vnoise(p * 4.0 + w.yz * 0.7) * 0.4;
    s.albedo = mix(s.albedo, chalked(s.albedo), wear.z * smoothstep(0.4, 0.75, blotch) * 0.8);
    s.albedo *= 1.0 + wear.z * 0.2 * (hash12(floor(w.xz * 0.21) + floor(w.y * 0.13)) - 0.5);
    s.albedo = mix(s.albedo, s.albedo * vec3(0.7, 0.77, 0.73), wear.z * falling(0.25, 0.6, blotch) * 0.45);
    float need = 1.06 - 0.62 * wear.y - (face ? 0.1 * smoothstep(0.7, 1.0, max(abs(p.x) / half_.x, abs(p.y) / half_.y)) : 0.1);
    float rust = smoothstep(need, need + 0.3, blotch * 0.85 + 0.3 * mid) * step(0.01, wear.y);
    s.albedo = mix(s.albedo, oxide(paint.rgb, mid), rust * 0.85);
    s.rough = mix(s.rough, 0.92, rust);
    if (face && foot < 0.03) {
      float g = 0.095, seen = 1.0 - smoothstep(0.008, 0.02, foot);
      vec2 q = p - g * round(p / g);
      vec2 cell = abs(round(p / g) * g) / half_;
      // Bolts sit where members lie behind the plate, not in the bare corners
      if (max(cell.x, cell.y) < 0.92 && cell.x + cell.y < 1.45 && min(cell.x, cell.y) + 0.12 * hash12(round(p / g)) > 0.10) {
        float d = length(q) / 0.018;
        if (d < 1.0) { vec3 T = normalize(cross(vec3(0.0, 1.0, 0.0), N) + 1e-5); s.normal = normalize(N + seen * 0.8 * (T * q.x + cross(N, T) * q.y) / 0.018); }
        else if (d < 1.6) s.albedo *= 1.0 - seen * 0.5 * (1.6 - d);
      }
    }
    if (half_.x < 0.0) {
      // The side of a box cut from plates: a row of ovals, dark inside, as long as the straight part between two corners
      float len = -half_.x, pitch = len / max(floor(len / 0.95), 1.0), x = p.x + 0.5 * len;
      vec2 o = oval(half_.y, pitch), q = vec2(x - pitch * (floor(x / pitch) + 0.5), p.y);
      float e = length(vec2(max(abs(q.x) - (o.x - o.y), 0.0), q.y)) - o.y;
      s.albedo *= 1.0 - 0.94 * clamp(0.5 - e / max(foot, 1e-3), 0.0, 1.0);
      s.ao *= 1.0 - 0.7 * falling(-0.02, 0.02, e);
    }
  } else if (mat == PLANKS) {
    // Extruded aluminium with slanting slots punched through a twelfth of it, a seam across every eight feet
    float x = vUv.z - 0.5 * (vUv.z + vUv.w), y = vUv.y, near = 1.0 - smoothstep(0.008, 0.03, foot);
    vec2 q = vec2(x, y) / vec2(0.046, 0.05);
    q.x += 0.5 * mod(floor(q.y), 2.0);
    vec2 e = (fract(q) - 0.5) * vec2(0.046, 0.05);
    float hole = falling(0.0042, 0.0042 + max(foot, 1e-4), abs(e.x + e.y) * 0.7071) * falling(0.011, 0.011 + max(foot, 1e-4), abs(e.x - e.y) * 0.7071);
    s.albedo *= 1.0 - mix(0.09, 0.85 * hole, near);
    s.albedo *= 1.0 - 0.75 * stripes(y + 0.006, 2.4384, 0.012, f.y) - 0.25 * stripes(x + 0.1505, 0.305, 0.004, f.x) * near;
    float id = hash12(vec2(floor(y / 2.4384), 5.0));
    s.albedo *= 0.92 + 0.10 * id + 0.14 * (vnoise(vec2(x, y) * vec2(1.3, 0.5)) - 0.5);
    // Feet keep the middle clean; leaves and algae hold on along the edges
    float middle = min(vUv.z, vUv.w) + 0.25 * (vnoise(vec2(x * 2.0, y * 0.8)) - 0.5);
    s.albedo *= mix(vec3(0.70, 0.74, 0.60), vec3(1.0), smoothstep(0.05, 0.75, middle));
  } else if (mat == ROOF) {
    float a = sin(vUv.x * 2.0 * PI / 0.2), seen = 1.0 - smoothstep(0.04, 0.14, f.x);
    vec3 T = normalize(cross(N, cross(vec3(0.0, 1.0, 0.0), N) + 1e-5));
    vec3 along = normalize(cross(N, T) + 1e-5);
    s.normal = normalize(N + along * a * 0.45 * seen);
    s.albedo *= 0.9 + 0.2 * mid;
    float drip = smoothstep(0.6, 0.9, vnoise(vec2(vUv.x * 2.4, 3.0)));
    s.albedo = mix(s.albedo, vec3(0.2, 0.10, 0.05), drip * wear.y * 0.6);
  } else if (mat == PAINTED) {
    float blotch = vnoise(vUv.xy * vec2(0.5, 1.3) + w.xz * 0.05);
    s.albedo = mix(s.albedo, chalked(s.albedo), wear.z * smoothstep(0.45, 0.8, blotch) * 0.7);
    s.albedo *= 1.0 - 0.2 * under - 0.10 * upright * smoothstep(0.55, 0.9, vnoise(vec2(round_ * 3.0, w.y * 0.3))) * step(0.01, wear.y);
  } else if (mat == JOINT) {
    // Steel plates worn dark; their fingers mesh in the middle
    float x = vUv.x - vUv.z, a = stripes(vUv.y + 0.055 * step(0.0, x), 0.11, 0.05, f.y);
    a = mix(a, 0.45, smoothstep(0.03, 0.1, f.y));
    s.albedo = mix(vec3(0.068, 0.063, 0.060) * (0.8 + 0.4 * mid), vec3(0.012), a * band(x, 0.13, f.x));
    s.albedo *= 1.0 - 0.5 * stripes(vUv.y + 0.01, 3.66, 0.03, f.y);
    s.rough = 0.6; s.metal = 0.2;
  } else if (mat == CANVAS) { s.translucency = 0.6; s.rough = 1.0; }
  else if (mat == GLASS) { s.albedo = vec3(0.012); s.rough = 0.05; s.metal = 0.0; }
  else if (mat == GLOBE) {
    // White glass: light that falls in on one side comes out all round
    s.translucency = 0.8; s.rough = 0.25; s.ao = vLight.w;
    s.normal = normalize(N + 0.35 * normalize(uCam - w)); // no bright line where it is seen edge on
    s.emissive += s.albedo / PI * 0.5 * (skyIrradiance(vec3(0.0, 1.0, 0.0)) + skyIrradiance(vec3(0.0, -1.0, 0.0))) * vLight.w / max(uExposure, 1e-9);
  }

  // High water marks a pier: mud up to the last flood, a dark damp foot, and old lines above
  if ((mat == CONCRETE || mat == STONE) && upright > 0.3 && w.y < 20.0) {
    float wave = w.y + 0.25 * (vnoise(vec2(round_ * 0.6, 2.0)) - 0.5) + 0.12 * (vnoise(vec2(round_ * 3.1, 4.0)) - 0.5);
    float soft = max(0.12, f.y);
    float mud = falling(uFlood - soft, uFlood + soft, wave);
    s.albedo = mix(s.albedo, vec3(0.235, 0.190, 0.140) * (0.75 + 0.5 * mid), mud * (mat == STONE && vUv.w < 0.0 ? 0.15 : 0.55));
    s.albedo *= 1.0 - 0.20 * exp(-squared((wave - uFlood) / 0.22)) - 0.14 * exp(-squared((wave - 10.8) / 0.2)) - 0.09 * exp(-squared((wave - RECORD) / 0.18));
    float damp = falling(uWaterLevel + 0.15, uWaterLevel + 0.9, wave);
    s.albedo *= mix(1.0, 0.45, damp);
    s.rough = mix(s.rough, 0.35, damp);
    // Weed in the zone that is wet for most of the year
    s.albedo = mix(s.albedo, s.albedo * vec3(0.72, 0.86, 0.55), 0.5 * falling(2.0, 6.5, w.y) * mid);
  }
  if (close > 0.0 && (mat == CONCRETE)) {
    vec2 q = upright > 0.5 ? vec2(round_, w.y) : en;
    vec4 d = detailLayer(9, q, upright > 0.5 ? dFdx(q) : ex, upright > 0.5 ? dFdy(q) : ey);
    s.albedo *= mix(1.0, 2.0 * d.b, close * 0.8);
  }

  if (wet > 0.0 && N.y > -0.2) {
    float pool = lanes ? smoothstep(0.55, 0.7, vnoise(en * 0.23) * 0.7 + vnoise(en * 1.1) * 0.3) * smoothstep(0.35, 0.8, wet) : 0.0;
    s.albedo *= mix(1.0, lanes ? 0.55 : 0.72, wet);
    s.rough = mix(s.rough, mix(0.32, 0.05, pool), wet * (0.35 + 0.65 * lie));
    s.normal = normalize(mix(s.normal, N, max(pool, 0.4 * wet)));
  }
  if (uSnow > 0.0) { float c = uSnow * snowy * (lanes ? 0.85 : 1.0); s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), c); s.rough = mix(s.rough, 0.9, c); }

  float power = powerAt(w.xz);
  vec3 E = uLampColor * vLight.x * uLampOn;
  if (vLight.z > 0.5) {
    float v = (vLight.z - 1.0) / 126.0;
    float u = vBelong >= 0.0 && w.z < 0.0 ? (w.x - uArches.x) * uArches.y : (dot(w.xz - uArches.zw, uOldAxis.xy) + uOldAxis.z) * uOldAxis.w;
    E += (w.z < 0.0 ? mix(flood(1, u), flood(0, u), v) * inward(N, w.z) : flood(2, u) * climb(v)) * (mat == PLATE ? 1.0 : 0.3);
  }
  if (mat == PLANKS && w.z > 900.0) {
    // The strip of light on the railing shines through it: a line of light d away gives 2 I / d, here at a slant
    float u = (dot(w.xz - uArches.zw, uOldAxis.xy) + uOldAxis.z) * uOldAxis.w, d = 0.36 + vUv.z * vUv.z;
    E += flood(3, u) * 0.5 * 2.0 * 0.6 / d;
  }
  s.emissive += s.albedo / PI * E * power;
  if (uKeyColor.g > 0.0) s.emissive += s.albedo / PI * uKeyColor * uCloudShadow * mirrored(w, N, uKeyDir, uWaterLevel, uTime, foot) * mix(0.35, 1.0, s.ao);
  outColor = vec4(shadeSurface(s, w + N * clearOf(w, N)), 1.0);
}
