// Runways, taxiways and ramps: concrete slabs with sealed joints, rubber where the wheels come down, oil where
// aircraft stand, and the paint that pilots read. Far away the aerial picture gives the broad patches of colour.
#define WET_GROUND
#include <mad_surface>
#include <mad_ortho>
in vec3 vWorld;
in vec4 vWay;
flat in int vKind;
uniform vec4 uStrips[4]; // centre lines of the runways: east and south of one end, then of the other
uniform float uLampOn;
uniform vec4 uSeason;    // as in terrain.frag.glsl
uniform vec2 uLay;       // direction of the slabs on the hub's ramps, radians, and north of which line they begin
out vec4 outColor;

/** Share of a pixel of width f around x that lies on stripes w wide, one every p. */
float stripes(float x, float p, float w, float f) {
  f = max(f, 1e-4);
  vec2 u = vec2(x + 0.5 * f, x - 0.5 * f);
  vec2 i = floor(u / p) * w + min(mod(u, p), vec2(w));
  return clamp((i.x - i.y) / f, 0.0, 1.0);
}
float bar(float x, float h, float f) {
  f = max(f, 1e-4);
  return clamp((min(x + 0.5 * f, h) - max(x - 0.5 * f, -h)) / f, 0.0, 1.0);
}
float sq(float x) { return x * x; }

/** Metres along a runway from its first end, metres to the right of its middle, and its length; x < 0 off all runways. */
vec3 onStrip(vec2 xz) {
  for (int i = 0; i < 4; i++) {
    vec2 a = uStrips[i].xy, b = uStrips[i].zw - a;
    float l = length(b);
    b /= l;
    vec2 p = xz - a;
    float s = dot(p, b), c = dot(p, vec2(-b.y, b.x));
    if (abs(c) < 23.2 && s > -1.0 && s < l + 1.0) return vec3(s, c, l);
  }
  return vec3(-1.0, 0.0, 1.0);
}

void main() {
  vec3 w = vWorld;
  vec2 en = vec2(w.x, -w.z);
  vec2 ex = dFdx(en), ey = dFdy(en);
  float foot = max(length(ex), length(ey));
  float mid = 1.0 - smoothstep(0.25, 1.6, foot);
  float close = 1.0 - smoothstep(0.03, 0.16, foot);
  bool paint = vKind >= 32;
  vec3 strip = onStrip(w.xz);
  float big = vnoise(en * 0.031) - 0.5, mottle = vnoise(en * 0.42 + 7.0) - 0.5;

  // Rubber: two broad tracks beside the middle, thickest where the wheels spin up.
  float rubber = 0.0;
  if (strip.x >= 0.0) {
    float from = min(strip.x, strip.z - strip.x);
    float zone = smoothstep(140.0, 380.0, from) * (1.0 - smoothstep(620.0, 1150.0, from));
    float c = abs(strip.y);
    float track = exp(-sq((c - 4.6) / 3.0)) + 0.55 * exp(-sq(c / 7.5));
    float streak = 0.55 + 0.9 * vnoise(vec2(strip.x * 0.012, strip.y * 1.9));
    rubber = saturate(zone * track * streak) * 0.74 + 0.10 * exp(-sq(c / 6.0)) * streak;
  }

  vec3 albedo;
  float rough = 0.9, alpha = 1.0, cavity = 1.0;
  if (vKind == 40) {
    // One place where aircraft stand night after night: tyre marks along the lead-in line, drips under the engines
    // and the gear, scrubbing where the loader turns.
    float r = vWay.x, f = vWay.y, l = vWay.z, s = vWay.w, a = abs(r);
    float in_ = smoothstep(-0.5 * l - 36.0, -0.5 * l - 6.0, f);
    float nose = exp(-sq(a / 0.42)) * in_ * step(f, 0.5 * l - 3.6);
    float gear = (exp(-sq((a - 0.092 * s) / 0.62)) + 0.4 * exp(-sq((a - 0.072 * s) / 0.5))) * in_ * (1.0 - smoothstep(-0.07 * l, -0.02 * l, f));
    // Oil: a grey film, in it patches drawn out by the wheels, and single drops that only show from close by.
    float film = fbm(vec2(r * 0.9, f * 0.35) + s), patches = smoothstep(0.54, 0.80, fbm(vec2(r * 2.7, f * 1.1) + l));
    float drops = smoothstep(0.80, 0.93, vnoise(vec2(r, f) * 6.5 + s)) * (1.0 - smoothstep(0.06, 0.2, foot));
    float oil = 0.20 * film + 0.42 * patches * film + 0.5 * drops * film;
    float drip = exp(-(sq(a - 0.092 * s) + sq(f + 0.05 * l)) / 9.0) + 0.8 * exp(-(sq(a - 0.17 * s) + sq(f - 0.07 * l)) / 6.0) + 0.4 * exp(-(sq(r) + sq(f + 0.42 * l)) / 5.0);
    float load = exp(-(sq(r + 8.5) + sq(f - 0.27 * l)) / 60.0);
    alpha = saturate(0.26 * nose + 0.30 * gear * (0.5 + vnoise(vec2(r * 3.0, f * 0.08))) + 1.7 * drip * oil + 0.35 * load * vnoise(vec2(r, f) * 0.9));
    alpha *= 0.62 * (1.0 - smoothstep(2.0, 7.0, foot));
    if (alpha < 0.01) discard;
    albedo = vec3(0.035, 0.032, 0.030);
    rough = 0.6;
  } else if (paint) {
    int tone = vKind >= 48 ? (vKind - 48) >> 1 : vKind - 32;
    albedo = tone == 0 ? vec3(0.62, 0.62, 0.59) : tone == 1 ? vec3(0.60, 0.36, 0.045) : tone == 2 ? vec3(0.035) : vec3(0.42, 0.055, 0.035);
    float worn = vnoise(en * 3.1) * 0.55 + vnoise(en * 0.6) * 0.45;
    if (vKind >= 48) {
      float across = vWay.x, along = vWay.w, f = fwidth(across), g = fwidth(along);
      alpha = bar(across, vWay.y, f);
      if ((vKind & 1) == 1) alpha *= mix(stripes(along, 1.83, 0.915, g), 0.5, smoothstep(0.9, 1.8, g));
    }
    if (tone != 2) {
      albedo *= 0.86 + 0.24 * worn;
      alpha *= 1.0 - 0.45 * smoothstep(0.62, 0.9, worn) * mid;
      albedo = mix(albedo, vec3(0.05), rubber * 0.8);
    }
    rough = 0.72;
  } else if (vKind == 4) {
    // Soil and shoulders on the roof of the road tunnel and on the bridges, coloured like the ground around them.
    vec4 seen = orthoGrad(en, ex, ey);
    float lawn = fbm(en * 0.011) * 0.65 + fbm(en * 0.045 + 9.0) * 0.35;
    albedo = winterGrass(seen.rgb, seen.a, lawn, uSeason.x);
    albedo = mix(albedo, albedo * vec3(0.86, 1.10, 0.80), uSeason.w * seen.a);
    float near = 1.0 - smoothstep(0.05, 0.3, foot);
    albedo *= 1.0 + near * mix(0.22, 0.5, seen.a) * (vnoise(en * 5.0) + 0.7 * vnoise(en * 19.0) - 0.85);
    rough = mix(0.92, 0.98, seen.a);
  } else {
    // Tones measured in the aerial picture of June 2025.
    vec3 base = vKind == 1 ? vec3(0.255, 0.226, 0.186) : vKind == 2 ? vec3(0.086, 0.080, 0.076) : vKind == 3 ? vec3(0.262, 0.234, 0.202) : vec3(0.246, 0.219, 0.188);
    // The picture shows aircraft that stood there on one morning, so the ramps take only our own colour.
    if (vKind != 0) {
      vec3 seen = orthoGrad(en, max(foot * 1.0, 7.0) * vec2(1.0, 0.0), max(foot * 1.0, 7.0) * vec2(0.0, 1.0)).rgb;
      // Only its brightness counts: this far from downtown its pixels are wide and mix in the grass beside the pavement.
      const vec3 lum = vec3(0.2126, 0.7152, 0.0722);
      base *= mix(1.0, clamp(dot(seen, lum) / dot(base, lum), 0.62, 1.25), vKind == 2 ? 0.3 : 0.7);
    }
    float turn = strip.x >= 0.0 ? 0.0 : en.y > uLay.y ? uLay.x : 0.0182;
    vec2 q = strip.x >= 0.0 ? strip.xy + vec2(0.0, 3.81) : mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * en;
    float slab = vKind == 2 ? 1e4 : 7.62;
    vec2 qf = vec2(length(vec2(dFdx(q.x), dFdy(q.x))), length(vec2(dFdx(q.y), dFdy(q.y))));
    vec2 id = floor(q / slab);
    float each = hash12(id + 3.0) - 0.5, few = hash12(floor(id / vec2(5.0, 3.0)) + 9.0) - 0.5;
    albedo = base * (1.0 + 0.17 * big + 0.10 * mottle * mid + (0.10 * each + 0.10 * few) * (1.0 - smoothstep(3.0, 9.0, foot)));
    if (vKind != 2) {
      // Joints are sawn, filled with dark sealant and collect dirt.
      float j = max(stripes(q.x + 0.02, slab, 0.04, qf.x), stripes(q.y + 0.02, slab, 0.04, qf.y));
      float dirt = max(stripes(q.x + 0.3, slab, 0.6, qf.x), stripes(q.y + 0.3, slab, 0.6, qf.y));
      albedo *= (1.0 - 0.07 * dirt * mid) * (1.0 - 0.72 * j);
      cavity = 1.0 - 0.4 * j;
      // A slab here and there has cracked and been patched.
      vec3 r = hash32(id + 21.0);
      if (r.x < 0.035) {
        vec2 h = 0.5 + r.yz * 2.0, m = (id + 0.5) * slab + (r.zy - 0.5) * 2.2;
        vec2 e = abs(q - m) - h;
        albedo *= 1.0 - 0.28 * mid * (1.0 - smoothstep(-foot, foot, max(e.x, e.y)));
      }
    }
    // Grit and pores.
    albedo *= 1.0 + close * 0.20 * (vnoise(en * 23.0) + 0.6 * vnoise(en * 71.0) - 0.8);
    if (vKind == 1) albedo *= 1.0 - 0.10 * close * stripes(strip.x, 0.0381, 0.0064, qf.x);
    albedo = mix(albedo, vec3(0.036, 0.035, 0.035), rubber);
    rough = mix(0.9, 0.7, rubber);
  }

  vec3 N = vec3(0.0, 1.0, 0.0);
  float wet = uWet;
  if (wet > 0.0) {
    float pool = smoothstep(0.58, 0.70, vnoise(en * 0.09) * 0.7 + vnoise(en * 0.63) * 0.3 + 0.12 * (wet - 0.6)) * smoothstep(0.35, 0.8, wet) * (strip.x >= 0.0 ? 0.3 : 1.0);
    albedo *= mix(1.0, 0.56, wet);
    rough = mix(rough, mix(0.32, 0.05, pool), wet);
  }
  if (uSnow > 0.0) {
    // Runways and ramps are ploughed; a thin veil stays between the tracks.
    float lie = uSnow * smoothstep(0.35, 0.85, vnoise(en * 0.11) * 0.6 + vnoise(en * 0.9) * 0.4) * (strip.x >= 0.0 ? 0.25 : 0.6);
    albedo = mix(albedo, vec3(0.74, 0.76, 0.80), lie);
    if (paint) alpha *= 1.0 - lie;
  }

  Surface s;
  s.albedo = albedo;
  s.normal = N;
  s.rough = clamp(rough, 0.04, 1.0);
  s.metal = 0.0;
  // The gates lie under floodlights of their own.
  s.emissive = albedo * cavity / PI * gateLight(w, w.y).w * uLampOn * powerAt(w.xz) * vec3(1.0, 0.97, 0.90);
  s.ao = cavity;
  s.translucency = 0.0;
  s.height = 0.0;
  outColor = vec4(shadeSurface(s, w), alpha);
}
