#include <mad_lightmap>
// plume.shape.glsl goes before this. Steam above wet cooling towers, walked through step by step. The eddies of the noise mix the
// moist air with the air outside, and how much water is in droplets follows from the share of each: the edges fray where the
// mixture is too dry for fog, not where a painted ball ends. Droplets scatter nearly all light: what matters is how much of the
// sun reaches a place through the rest of the plume, the sky above, the ground below and, at night, the lamps.
uniform highp sampler3D tBillow;
uniform vec3 uKeyDir, uKeyColor;
uniform float uCloudShadow, uLampOn, uClipY, uCalm;
uniform vec4 uStroke;
uniform float uPixel;
in vec3 vWorld;
out vec4 outColor;

float gLod; // of the middle noise at the distance of the plume
float gCoarse; // the coarse noise at the last place asked for with full detail: how far this part of the plume wanders and reaches

struct Place {
  vec2 off;    // from the way of the air, in radii: along the wind and across it
  float up;    // height of the nearest point on that way
  float above; // height above the opening
  float r;     // radius there
  float slope;
  vec3 grain;  // metres along the way of the air and across it: every parcel keeps its own piece of the noise while it rises
  vec2 melt;   // how far the plumes of neighbouring openings have grown into one, along the bank and across it
};

Place locate(vec3 p) {
  Place a;
  float h = p.y - vAt.y, up = clamp(h, 0.0, vFlow.w), u = length(uDrift);
  vec2 wind = plumeWind(), across = vec2(-wind.y, wind.x);
  vec2 g = p.xz - vAt.xz - uDrift * plumeAge(up);
  vec2 ax = vec2(sin(vFlow.x), -cos(vFlow.x)), side = vec2(-ax.y, ax.x);
  vec2 q = vec2(dot(g, ax), dot(g, side)), n = vGrid.xy, half_ = (n - 1.0) * 0.5;
  vec2 cell = (clamp(floor(q / vGrid.zw + half_ + 0.5), vec2(0.0), n - 1.0) - half_) * vGrid.zw;
  // Inside the bank the distance from one's own opening counts for less and less: neighbours melt into one cloud
  a.melt = smoothstep(vec2(0.36), vec2(0.62), plumeRadius(up) / vGrid.zw) * step(1.5, n);
  vec2 o = (q - cell) * (1.0 - a.melt * step(abs(q), half_ * vGrid.zw));
  vec2 d = ax * o.x + side * o.y;
  // The nearest point on the way lies further down or up where that way leans
  float m = plumeSlope(up), gw = dot(d, wind);
  float foot = clamp(up + gw * m / (1.0 + m * m), 0.0, vFlow.w);
  float w = gw + u * (plumeAge(up) - plumeAge(foot));
  m = plumeSlope(foot);
  float lean = sqrt(1.0 + m * m);
  a.r = plumeRadius(foot);
  a.off = vec2((w - (h - foot) * m) / lean, dot(d, across)) / a.r;
  a.up = foot;
  a.above = h;
  a.slope = m;
  float mu = plumeSlope(up), lu = sqrt(1.0 + mu * mu), bank = dot(g, wind);
  a.grain = vec3(bank / lu, plumeWay(up) + bank * mu / lu, dot(g, across));
  return a;
}

/** Droplet water at a place, as a share of the most this mixture can hold. `stride`: metres between two looks; finer noise than that would only be grain. */
float density(Place a, bool full, float stride) {
  if (a.above < -0.6 || dot(a.off, a.off) > 2.25) return 0.0;
  vec3 q = a.grain / vMore.w + vLook.z;
  float r0 = vAt.w, wide = saturate((a.r / r0 - 1.0) * 0.4);
  if (full) gCoarse = textureLod(tBillow, q * 0.27 - vec3(0.0, fract(vLook.w), 0.0) + 0.61, gLod).r - 0.5;
  // The large eddies pull the small ones along: folds and wisps instead of round balls
  q += vec3(0.9, 0.45, -0.72) * gCoarse * wide;
  float lod = max(gLod, log2(stride * 48.0 / vMore.w) - 0.8), fine = 0.0;
  float n = textureLod(tBillow, q - vec3(0.0, vMore.x, 0.0), lod).r - 0.5;
  if (full) fine = textureLod(tBillow, q * 2.7 - vec3(0.0, vMore.y, 0.0) + 0.37, lod + 1.43).r - 0.5;
  float w = length(a.off + vec2(0.0, gCoarse * 0.9 * wide));
  // Near the opening a jet of pure tower air with a rough rim; further up air mixed through and through. Logarithm of the share.
  float grown = saturate((a.up / r0 - 0.4) / 4.5), free = saturate(a.above / (0.8 * r0)), out_ = max(w - 0.76, 0.0);
  float mean = 1.0 / (1.0 + vMix.z * pow(max(a.up / (0.8 * vFlow.w), 1e-3), vMix.w));
  float s = mix(-24.0 * out_ * out_, min(log(1.9 * mean), 0.0) - 2.0 * w * w, grown);
  // The wider the plume, the larger the eddies that shape it
  float big = saturate(1.2 * a.r / vMore.w - 0.25), rim = mix(0.35, 1.0, free) * (0.4 + 1.1 * w * w), less = 1.0 - 0.55 * big;
  s += (n * mix(2.6 * rim, 3.2 * less, grown) + fine * mix(5.0 * rim, 2.0 * less, grown) + gCoarse * mix(1.0, 3.4, big) * grown) * (1.0 - 0.8 * uCalm);
  float x = saturate((exp(s) - vMix.x) / (vMix.y - vMix.x));
  // Where the mixture is not yet cool enough, nothing has condensed
  return x * (2.0 - x) * (1.0 - smoothstep(0.7, 1.0, a.up / vFlow.w)) * smoothstep(vLook.y - 0.5, vLook.y + 2.0 + vLook.y * 0.3, a.above + 0.6);
}

float hg(float mu, float g) { float k = 1.0 + g * g - 2.0 * g * mu; return (1.0 - g * g) / (12.566 * k * sqrt(k)); }

void main() {
  gLod = max(log2(length(vWorld - uCam) * uPixel * 48.0 / vMore.w), 0.0);
  vec3 from = vLook.w >= 1.0 ? uCam : vWorld;
  vec3 dir = normalize(vWorld - uCam);
  float mu = dot(dir, uKeyDir);
  // Sun: a strong forward lobe, the glory-side lobe, and what has been scattered many times
  float once = 0.72 * hg(mu, 0.78) + 0.28 * hg(mu, -0.25), twice = 0.5 * hg(mu, 0.4) + 0.5 * hg(mu, -0.1);
  vec3 sun = uKeyColor * uExposure * uCloudShadow * cloudShadeAt(vAt.xz);
  vec3 high = skyIrradiance(vec3(0.0, 1.0, 0.0)) / PI, low = skyIrradiance(vec3(0.0, -1.0, 0.0)) / PI;
  float grid = powerAt(vAt.xz);
  // The lamps of streets and yards shine down: what reaches the steam is what the ground sends back up, and a little of
  // the lamps on the machines themselves, warm like most of them.
  vec3 lamps = (0.07 * vLook.x * uLampOn * vec3(1.0, 0.88, 0.70) + 0.10 * lampLight(lightAround(vAt.xz))) * uExposure * grid / PI;
  vec3 flash = uStroke.w * uExposure * vec3(0.78, 0.87, 1.0) * 0.12;
  vec2 wind = plumeWind(), across = vec2(-wind.y, wind.x);
  vec2 ax = vec2(sin(vFlow.x), -cos(vFlow.x)), side = vec2(-ax.y, ax.x), key = vec2(dot(uKeyDir.xz, ax), dot(uKeyDir.xz, side));
  // One look at the noise on the way of the light: towards the sun or the moon, after dark down to the lamps
  vec3 toLight = normalize(mix(uKeyDir, vec3(0.2, -1.0, 0.1), uLampOn));
  bool single = vGrid.x * vGrid.y < 1.5;

  vec3 sum = vec3(0.0);
  float through = 1.0, t = 0.0, seen = 0.0, before = 1e9, care = 1.0;
  for (int i = 0; i < STEPS; i++) {
    vec3 p = from + dir * t;
    Place v = locate(p);
    float q = length(v.off);
    if ((v.above > vFlow.w && dir.y >= 0.0) || (v.above < -1.0 && dir.y <= 0.0) || p.y < uClipY) break;
    float e = saturate(v.up / vFlow.w), stride = v.r * mix(0.13, 0.27, e) * care * (1.0 + 0.03 * float(i)) * 36.0 / float(STEPS);
    if (i == 0) { t += stride * 0.5; p = from + dir * t; v = locate(p); q = length(v.off); }
    if (q > 1.5) {
      if (single && q > before + 0.02) break; // past it
      before = q;
      t += max((q - 1.45) * v.r * 0.85, stride);
      continue;
    }
    before = q;
    float d = density(v, true, stride);
    if (d > 0.004 && care == 1.0) {
      // The first droplets: back a little and on in shorter steps, or the edge of every billow would show the stride
      care = 0.4;
      t -= stride * 0.6;
      continue;
    }
    if (d > 0.004) {
      care = min(care * 1.25, 1.35);
      float sigma = d * vMore.z, thick = vMore.z * v.r;
      // Way of the light through the rest of the plume: to the rim, which along a bank grown into one is no nearer than its end
      vec2 k = key * (1.0 - v.melt), h = ax * k.x + side * k.y;
      vec2 l = vec2((dot(h, wind) - v.slope * uKeyDir.y) / sqrt(1.0 + v.slope * v.slope), dot(h, across));
      float a = max(dot(l, l), 0.06), b = dot(l, v.off), c = min(q * q - 1.0, 0.0);
      float way = min((sqrt(b * b - a * c) - b) / a, 3.0);
      float toward = density(locate(p + toLight * v.r * 0.26), false, v.r * 0.3);
      float shade = thick * (way * (0.06 + 0.40 * toward) + 0.24 * toward);
      vec3 J = sun * 0.62 * (once * exp(-shade) + 1.1 * twice * exp(-0.42 * shade) + 0.10 * exp(-0.25 * shade));
      // In the folds between two billows less of the sky is in sight. Droplets pass most of the light on, so that even the
      // underside of a plume in the shadow of a cloud stays pale: grey steam would look like smoke.
      float open_ = mix(1.0, mix(0.62, 1.0, saturate(q * 0.75 + 0.5 - 0.55 * d)), saturate(thick * 0.5)), under = v.off.x * v.slope / (1.0 + v.slope);
      J += mix(low, high, 0.66 + 0.2 * e - 0.1 * under) * open_;
      // Lamplight comes from below: strongest over the openings and on the side that leans over the yard, gone 30 m up
      J += lamps * exp(-max(v.above, 0.0) / (7.0 + 1.8 * vAt.w)) * mix(1.0, exp(-0.6 * thick * toward), 0.6) * open_ * (0.9 + 0.5 * under) + flash;
      float keep = exp(-sigma * stride);
      sum += through * (1.0 - keep) * J;
      seen += through * (1.0 - keep) * t;
      through *= keep;
      if (through < 0.015) { through = 0.0; break; }
    }
    t += stride;
  }
  float a = 1.0 - through;
  if (a < 0.003) discard;
  vec3 c = applyAtmosphere(sum / a, from + dir * (seen / a));
  outColor = vec4(c * a, a);
}
