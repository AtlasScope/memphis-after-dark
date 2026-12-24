// Concrete, stone, roadway, plates and roofs of the bridges, with the marks that sixty high waters leave on a pier.
flat in float vBelong;
#define BELONG vBelong
#include <mad_surface>
#include <mad_detail>
uniform highp sampler2D tPaints;
uniform highp sampler2D tLines;  // lane lines: a row a deck, two texels a line
uniform sampler2D tShow;
uniform vec4 uArches;            // west end of the lit arches (x), one over their length; origin of the older bridges (x, z)
uniform vec4 uOldAxis;           // their direction toward Arkansas (x, z), offset and scale of the place in the show
uniform float uLampOn;
uniform float uFlood;            // height of the highest water of the last months
in vec3 vWorld;
in vec3 vNormal;
in vec4 vUv;
in vec3 vLight;
flat in ivec2 fMat;
out vec4 outColor;
const int CONCRETE = 0, STONE = 1, ROADWAY = 2, ASPHALT = 3, PLATE = 4, PLANKS = 5, ROOF = 6, PAINTED = 7, JOINT = 8, CANVAS = 9, GLASS = 10;
const float RECORD = 14.84; // the highest water ever measured here, 48.7 feet on 10 February 1937

float stripes(float x, float p, float w, float f) {
  f = max(f, 1e-4);
  vec2 u = vec2(x + 0.5 * f, x - 0.5 * f), i = floor(u / p) * w + min(mod(u, p), vec2(w));
  return clamp((i.x - i.y) / f, 0.0, 1.0);
}
float band(float x, float h, float f) {
  f = max(f, 1e-4);
  return clamp((min(x + 0.5 * f, h) - max(x - 0.5 * f, -h)) / f, 0.0, 1.0);
}
vec3 flood(float row, float u) { return textureLod(tShow, vec2(u, (row + 0.5) / 4.0), 0.0).rgb; }

/** Lane lines of a deck at `t` metres right of its centre line: coverage and colour. */
vec4 paintAt(int deck, vec4 uv, vec2 f) {
  vec4 got = vec4(0.0);
  vec3 white = vec3(0.62, 0.62, 0.59), yellow = vec3(0.60, 0.37, 0.05);
  for (int i = 0; i < 12; i++) {
    vec4 a = texelFetch(tLines, ivec2(i * 2, deck), 0);
    if (a.z <= 0.0) break;
    vec4 b = texelFetch(tLines, ivec2(i * 2 + 1, deck), 0);
    // Measured from the centre, the right kerb or the left kerb
    float x = a.x < 0.5 ? uv.x - a.y : a.x < 1.5 ? uv.z - a.y : uv.w - a.y;
    if (a.w > 3.5) {
      // A closed strip, hatched
      float c = band(x - 0.5 * a.z, 0.5 * a.z, f.x) * stripes(uv.y + x, 9.1, 0.5, f.x + f.y);
      got = mix(got, vec4(white, 1.0), c);
      continue;
    }
    float c = band(x, 0.5 * a.z, f.x);
    if (c <= 0.0) continue;
    c *= step(b.x, uv.y) * step(uv.y, b.y);
    if (a.w > 2.5) c *= stripes(uv.y, 3.66, 0.91, f.y);
    else if (a.w > 0.5 && a.w < 1.5) c *= stripes(uv.y, 12.192, 3.048, f.y);
    bool gold = a.w > 1.5 && a.w < 2.5;
    got = mix(got, vec4(gold ? yellow : white, 1.0), c);
  }
  return got;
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
  float round_ = dot(w.xz, normalize(vec2(N.z, -N.x) + 1e-4)); // metres along a wall, level
  float big = vnoise(vec2(round_ * 0.23, w.y * 0.17) + 3.0), mid = vnoise(vec2(round_, w.y) * 0.9 + N.xz * 7.0), close = 1.0 - smoothstep(0.012, 0.06, foot);
  Surface s;
  s.albedo = paint.rgb; s.normal = N; s.rough = paint.a; s.metal = wear.x; s.emissive = vec3(0.0); s.ao = 1.0; s.translucency = 0.0; s.height = vLight.y;
  float wet = uWet, snowy = lie;

  if (lanes) {
    bool slab = mat == ROADWAY;
    float t = vUv.x, y = vUv.y;
    float wide = vnoise(en * 0.045) - 0.5, mottle = vnoise(en * 0.7 + 3.0) - 0.5;
    s.albedo = slab ? vec3(0.235, 0.212, 0.182) : vec3(0.088, 0.084, 0.079);
    s.rough = 0.92;
    s.albedo *= 1.0 + 0.22 * wide + 0.12 * mottle * (1.0 - smoothstep(0.3, 2.0, foot));
    // Tyres polish two tracks a lane and leave rubber on them; oil drips between them
    float off = abs(t) - 0.95, lane = off / 3.75, show = 1.0 - smoothstep(0.8, 3.0, f.x);
    float inLane = step(0.0, off) * step(0.35, min(vUv.z, vUv.w));
    float l = fract(lane) - 0.5, worn = 0.75 + 0.5 * vnoise(vec2(y * 0.03, floor(lane) * 7.0 + sign(t)));
    float wheel = exp(-pow(abs(l) - 0.24, 2.0) / 0.0065), oil = exp(-l * l / 0.006) * (0.6 + 0.8 * vnoise(vec2(y * 0.3, lane * 3.0)));
    s.albedo *= 1.0 - inLane * show * worn * (slab ? 0.20 * wheel + 0.17 * oil : 0.13 * oil - 0.06 * wheel);
    s.rough -= 0.12 * wheel * show * inLane;
    snowy *= 1.0 - inLane * (0.75 * wheel + 0.3 * oil);
    // Dirt gathers along the kerbs
    float gutter = min(vUv.z, vUv.w);
    s.albedo *= mix(vec3(1.0), vec3(0.74, 0.70, 0.64), smoothstep(1.3, 0.1, gutter + 0.6 * mottle));
    if (slab) {
      float j = stripes(y + 0.01, 11.43, 0.03, f.y) * 0.8;
      float id = hash12(vec2(floor(y / 11.43), floor(lane) + 9.0 * sign(t)));
      s.albedo *= 1.0 + 0.09 * (id - 0.5);
      // Patches of newer concrete, squared off
      vec2 c = vec2(3.75, 6.2), k = floor(vec2(t, y) / c);
      vec3 r = hash32(k + 21.0);
      if (r.x < 0.045) { vec2 d = abs(vec2(t, y) - (k + 0.5) * c) - vec2(0.7 + r.y, 0.8 + 1.8 * r.z); float e = max(d.x, d.y); s.albedo *= 1.0 + 0.30 * smoothstep(foot, -foot, e) * (r.y - 0.25) - 0.4 * band(e, 0.02, foot); }
      s.albedo *= 1.0 - j;
      // Grooves sawn across the lanes
      float groove = 1.0 - smoothstep(0.004, 0.012, f.y);
      if (groove > 0.0) { float a = sin(y * 2.0 * PI / 0.025); s.albedo *= 1.0 - 0.10 * groove * smoothstep(0.2, 1.0, a); s.normal = normalize(s.normal + vec3(0.0, 0.0, 0.0)); }
    }
    if (close > 0.0) {
      vec4 d = detailLayer(slab ? 9 : 8, en, ex, ey);
      s.albedo *= mix(1.0, 2.0 * d.b, close * 0.85);
      s.normal = normalize(N + vec3(-(d.r - 0.5), 0.0, d.g - 0.5) * 1.8 * close);
    }
    vec4 line = paintAt(fMat.y, vUv, f);
    float flake = mix(0.8, smoothstep(0.15, 0.45, 0.6 * vnoise(en * 26.0) + 0.4 * vnoise(en * 7.0)), close);
    s.albedo = mix(s.albedo, line.rgb * (0.88 + 0.2 * mottle), line.a * flake);
    s.rough = mix(s.rough, 0.6, line.a * flake);
    snowy *= 1.0;
  } else if (mat == CONCRETE) {
    float y = w.y;
    s.albedo *= 0.90 + 0.20 * big + 0.12 * (mid - 0.5);
    // Pours: a line every eight feet, the marks of the forms in between, rain that has run from every ledge
    float pour = 1.0 - smoothstep(0.03, 0.2, foot);
    if (upright > 0.5) {
      s.albedo *= 1.0 - upright * pour * (0.22 * stripes(y + 0.4, 2.44, 0.03, f.y) + 0.05 * stripes(round_, 1.22, 0.02, f.x));
      float run = vnoise(vec2(round_ * 2.6, y * 0.10 + 7.0)), thin = vnoise(vec2(round_ * 9.0, y * 0.23));
      s.albedo *= 1.0 - upright * (0.26 * smoothstep(0.52, 0.85, run) + 0.10 * smoothstep(0.55, 0.9, thin));
      s.albedo = mix(s.albedo, s.albedo * vec3(1.18, 1.15, 1.10), upright * smoothstep(0.62, 0.9, vnoise(vec2(round_ * 4.0 + 9.0, y * 0.16))) * 0.5);
    }
    s.albedo *= 1.0 - 0.28 * under - 0.10 * lie * mid;
  } else if (mat == STONE) {
    // Coursed blocks with rock faces; courses a little uneven, joints staggered
    float y = w.y, course = 0.61, row = floor(y / course), fy = y / course - row;
    float shift = hash12(vec2(row, 7.0)), block = 1.25 + 0.5 * hash12(vec2(row, 3.0));
    float x = vUv.x / block + shift, col = floor(x), fx = x - col;
    float id = hash12(vec2(col, row));
    float seen = 1.0 - smoothstep(0.06, 0.45, foot);
    float joint = max(1.0 - band((fy - 0.5) * course, 0.5 * course - 0.012, f.y), 1.0 - band((fx - 0.5) * block, 0.5 * block - 0.012, f.x));
    if (upright > 0.5) {
      s.albedo *= 1.0 + seen * (0.30 * (id - 0.5)) - 0.42 * joint * seen;
      s.albedo = mix(s.albedo, s.albedo * vec3(1.06, 0.98, 0.86), seen * step(0.7, id));
      float rough = 1.0 - smoothstep(0.02, 0.12, foot);
      if (rough > 0.0) {
        // The face of a block bulges between its drafted margins
        vec2 g = vec2(fx - 0.5, fy - 0.5), e = smoothstep(0.30, 0.48, abs(g)) * sign(g);
        vec2 o = vec2(vnoise(vec2(vUv.x, y) * 7.0 + id * 40.0) - 0.5, vnoise(vec2(vUv.x, y) * 7.0 + 19.0 + id * 40.0) - 0.5);
        vec3 T = normalize(vec3(N.z, 0.0, -N.x) + 1e-5);
        s.normal = normalize(N + rough * (T * (e.x * 0.5 + o.x * 0.9) + vec3(0.0, 1.0, 0.0) * (e.y * 0.5 + o.y * 0.9)));
        s.albedo *= 1.0 + rough * 0.25 * (o.x + o.y);
      }
      float run = vnoise(vec2(round_ * 1.7, y * 0.07 + 5.0));
      s.albedo *= 1.0 - 0.30 * smoothstep(0.5, 0.85, run);
      // Rust washed down from the bearings
      float drip = smoothstep(0.55, 0.85, vnoise(vec2(round_ * 0.8 + 31.0, y * 0.04))) * smoothstep(8.0, 30.0, y);
      s.albedo = mix(s.albedo, vec3(0.30, 0.135, 0.052) * (0.7 + 0.6 * mid), 0.55 * drip);
    } else s.albedo *= 0.86;
    s.rough = 0.95;
  } else if (mat == PLATE) {
    // Gusset: rows of bolts or rivets over the whole plate, more rust at its edges
    vec2 p = vUv.xy, half_ = vUv.zw;
    bool face = vUv.z < 8.0;
    float blotch = vnoise(p * 1.3 + w.xy * 0.31) * 0.6 + vnoise(p * 4.0 + w.yz * 0.7) * 0.4;
    s.albedo = mix(s.albedo, s.albedo * 1.2 + 0.04, wear.z * smoothstep(0.4, 0.75, blotch) * 0.8);
    s.albedo = mix(s.albedo, s.albedo * vec3(0.7, 0.77, 0.73), wear.z * smoothstep(0.6, 0.25, blotch) * 0.45);
    float need = 1.06 - 0.62 * wear.y - (face ? 0.1 * smoothstep(0.7, 1.0, max(abs(p.x) / half_.x, abs(p.y) / half_.y)) : 0.1);
    float rust = smoothstep(need, need + 0.3, blotch * 0.85 + 0.3 * mid) * step(0.01, wear.y);
    s.albedo = mix(s.albedo, mix(vec3(0.115, 0.045, 0.022), vec3(0.27, 0.115, 0.05), mid), rust * 0.85);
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
  } else if (mat == PLANKS) {
    float g = stripes(vUv.y, 0.152, 0.012, f.y), id = hash11(floor(vUv.y / 0.152) + 3.0), near = 1.0 - smoothstep(0.03, 0.12, f.y);
    s.albedo *= 1.0 - 0.75 * g * near - 0.06 * (1.0 - near) + near * 0.10 * (id - 0.5);
    s.albedo *= 0.88 + 0.2 * vnoise(vUv.xy * vec2(1.1, 0.5));
    float middle = min(vUv.z, vUv.w); // feet keep the middle clean
    s.albedo *= mix(0.78, 1.0, smoothstep(0.1, 0.9, middle));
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
    s.albedo = mix(s.albedo, s.albedo * 1.2 + 0.03, wear.z * smoothstep(0.45, 0.8, blotch) * 0.7);
    s.albedo *= 1.0 - 0.2 * under - 0.10 * upright * smoothstep(0.55, 0.9, vnoise(vec2(round_ * 3.0, w.y * 0.3))) * step(0.01, wear.y);
  } else if (mat == JOINT) {
    float a = stripes(vUv.y + 0.04 * step(0.35, vUv.x), 0.11, 0.05, f.y) * (1.0 - smoothstep(0.03, 0.1, f.y));
    s.albedo = mix(vec3(0.10, 0.095, 0.09), vec3(0.012), a * band(vUv.x - 0.35, 0.14, f.x));
    s.rough = 0.5; s.metal = 0.4;
  } else if (mat == CANVAS) { s.translucency = 0.6; s.rough = 1.0; }
  else if (mat == GLASS) { s.albedo = vec3(0.012); s.rough = 0.05; s.metal = 0.0; }

  // High water marks a pier: mud up to the last flood, a dark damp foot, and old lines above
  if ((mat == CONCRETE || mat == STONE) && upright > 0.3 && w.y < 20.0) {
    float wave = w.y + 0.25 * (vnoise(vec2(round_ * 0.6, 2.0)) - 0.5) + 0.12 * (vnoise(vec2(round_ * 3.1, 4.0)) - 0.5);
    float soft = max(0.12, f.y);
    float mud = smoothstep(uFlood + soft, uFlood - soft, wave);
    s.albedo = mix(s.albedo, vec3(0.235, 0.190, 0.140) * (0.75 + 0.5 * mid), mud * 0.55);
    s.albedo *= 1.0 - 0.20 * exp(-pow((wave - uFlood) / 0.22, 2.0)) - 0.14 * exp(-pow((wave - 10.8) / 0.2, 2.0)) - 0.09 * exp(-pow((wave - RECORD) / 0.18, 2.0));
    float damp = smoothstep(uWaterLevel + 0.9, uWaterLevel + 0.15, wave);
    s.albedo *= mix(1.0, 0.45, damp);
    s.rough = mix(s.rough, 0.35, damp);
    // Weed in the zone that is wet for most of the year
    s.albedo = mix(s.albedo, s.albedo * vec3(0.72, 0.86, 0.55), 0.5 * smoothstep(6.5, 2.0, w.y) * mid);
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
    E += (w.z < 0.0 ? mix(flood(1.0, u), flood(0.0, u), v) : flood(2.0, u) * (1.0 - 0.4 * v)) * (mat == PLATE ? 1.0 : 0.3);
  }
  if (mat == PLANKS && w.z > 900.0) {
    // The light strip runs along the outer edge of the boardwalk
    float u = (dot(w.xz - uArches.zw, uOldAxis.xy) + uOldAxis.z) * uOldAxis.w;
    E += flood(3.0, u) * 0.9 / (0.35 + vUv.z * vUv.z);
  }
  s.emissive += s.albedo / PI * E * power;
  outColor = vec4(shadeSurface(s, w), 1.0);
}
