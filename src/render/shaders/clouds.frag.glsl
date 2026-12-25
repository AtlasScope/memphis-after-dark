#include <mad_common>
#include <mad_atmosphere>
#include <mad_sky>
#include <mad_cloudshape>
uniform sampler2D tTransmittance;
uniform vec3 uSunDir, uMoonDir, uSunE, uMoonE;
uniform float uSteps;
uniform float uDip;    // how far below level this dome reaches, radians: from the air the horizon sinks
uniform float uShafts; // how hard it rains or snows, 0..1
uniform vec2 uWind;    // metres a second towards east and south
in vec2 vUv;
out vec4 outColor;

float hg(float c, float g) { float g2 = g * g; return (1.0 - g2) / (4.0 * PI * pow(max(1.0 + g2 - 2.0 * g * c, 1e-4), 1.5)); }

/**
 * What reaches a height from the sun or moon through the air. The earth curves away under a long ray, so clouds far to
 * the west keep the evening sun for minutes after it has left the ones overhead. r at the eye, rr at the cloud.
 */
vec3 beam(float r, float rr, vec3 dir, float t, vec3 L) {
  float mus = (r * L.y + t * dot(dir, L)) / rr;
  float horizon = -sqrt(max(0.0, 1.0 - (RG / rr) * (RG / rr)));
  if (mus < horizon - 0.01) return vec3(0.0);
  return texture(tTransmittance, transmittanceUv(rr, max(mus, horizon + 1e-4))).rgb * smoothstep(horizon - 0.008, horizon + 0.008, mus);
}

/** T is what the air lets through to this place, c the cosine between the view and the light. */
vec3 lightAt(vec3 p, vec3 T, vec3 L, vec3 E, float c, float dens) {
  if (T.r <= 0.0) return vec3(0.0);
  // March towards the light through the layer.
  float od = 0.0, st = 0.03;
  vec3 q = p;
  for (int i = 0; i < 5; i++) {
    q += L * st;
    float h2 = (q.y - uCloud.y) / uCloud.z;
    if (h2 > 1.0 || h2 < 0.0) break;
    od += cloudDensity(q, h2, i < 3 ? 1 : 0) * st;
    st *= 2.1;
  }
  // Light scattered once keeps the sun's direction. Light scattered many times fills the cloud evenly and leaks
  // through slowly: a thick cloud sends back about three quarters of what falls on it.
  float tau = od * THICK;
  float once = mix(hg(c, -0.18), hg(c, 0.78), 0.62) * exp(-tau) + mix(hg(c, -0.1), hg(c, 0.45), 0.62) * 0.55 * exp(-tau * 0.32);
  float often = 0.19 / (1.0 + 0.17 * tau) * (1.0 - exp(-dens * 6.0 - 0.25));
  // Held back by a third: a lit cloud would burn out in a picture exposed for the streets.
  return E * T * (once + often) * mix(0.68, 1.0, 1.0 - smoothstep(0.02, 0.35, L.y));
}

/** Where a view ray runs through a shell of the sky, in km along the ray; y <= x when it misses. */
vec2 through(float r, float mu, float lower, float upper) {
  float b = r * mu;
  // Differences of squares of the earth's radius: factored, because single precision cannot hold them otherwise.
  float hi = b * b - (r - upper) * (r + upper), lo = b * b - (r - lower) * (r + lower), ground = b * b - (r - RG) * (r + RG);
  bool down = mu < 0.0;
  if (hi <= 0.0 || (r > upper && !down)) return vec2(1.0, 0.0);
  float sh = sqrt(hi), sl = sqrt(max(lo, 0.0));
  if (r < lower) return down && ground > 0.0 ? vec2(1.0, 0.0) : vec2(-b + sl, -b + sh);
  return vec2(r > upper ? -b - sh : 0.0, down && lo > 0.0 ? -b - sl : -b + sh);
}

/**
 * Rain seen from afar: curtains that hang from the deep cells, darker than the bright strip of sky behind them.
 * Returns the light they send towards the eye and, in w, what they let through.
 */
vec4 shafts(vec3 cam, vec3 dir, float r, vec3 side) {
  float room = uCloud.y - (r - RG);
  if (uShafts <= 0.01 || room <= 0.0) return vec4(0.0, 0.0, 0.0, 1.0);
  float end = min(dir.y > 0.003 ? room / dir.y : 200.0, 30.0);
  vec3 L = vec3(0.0);
  float T = 1.0, t = 0.0;
  float jitter = hash12(gl_FragCoord.xy + 7.0);
  for (int i = 0; i < 16; i++) {
    float dt = end * (0.010 + 0.007 * float(i));
    float at = t + dt * (0.25 + 0.5 * jitter);
    t += dt;
    vec2 p = cam.xz + dir.xz * at;
    // Wind draws the curtains out sideways on their way down.
    vec2 q = p + uDrift.xy - uWind * 0.05 * (room - dir.y * at);
    float cell = cellAt(cloudMap(q)) * stormReach(p);
    // Strands show only where the picture can still hold them.
    float streaks = mix(1.0, 0.3 + 2.8 * vnoise(q * 1.1) * vnoise(q * 3.1 + 9.0), 1.0 - smoothstep(5.0, 16.0, at));
    float e = uShafts * cell * cell * streaks * 0.17;
    vec3 S = side * 0.10 + cityGlowAt(p * 1000.0) * 0.5;
    float tr = exp(-e * dt);
    L += T * S * (1.0 - tr);
    T *= tr;
  }
  return vec4(L, T);
}

/** Light of a thin sheet high up, seen through the air below it: premultiplied, with its opacity in w. */
vec4 sheet(float r, float rr, vec3 dir, float t, float opacity, float cs, float cm, float g, float fill, float haze) {
  vec3 lit = uSunE * beam(r, rr, dir, t, uSunDir) * (fill + 0.9 * hg(cs, g)) + uMoonE * beam(r, rr, dir, t, uMoonDir) * (fill + 0.9 * hg(cm, g));
  lit += skyRadiance(vec3(0.0, 1.0, 0.0)) * 0.5;
  vec3 Ta = exp(-vec3(7.9e-3, 14.6e-3, 30.2e-3) * t * 0.4 - t * haze);
  return vec4(opacity * (lit * Ta + skyRadiance(normalize(vec3(dir.x, max(dir.y, 0.01), dir.z))) * (1.0 - Ta)), opacity);
}
void over(inout vec3 L, inout float T, vec4 s) { L += T * s.rgb; T *= 1.0 - s.w; }

/** Altocumulus: a thin sheet broken into rows of small puffs. The low sun lights it from below. */
vec4 puffs(vec3 cam, vec3 dir, float r, float cs, float cm) {
  float rr = RG + uAlto.y;
  float t = raySphere(r, dir.y, rr);
  if (t <= 0.0 || r > rr) return vec4(0.0);
  vec2 p = (cam + dir * t).xz + uDrift.zw * 0.55;
  float z = (texture(tCloudMap, p / 230.0 + uCloud2.w * 0.31 + 0.23).g - 0.5) * 6.0;
  float cover = clamp(uAlto.x, 0.01, 0.99);
  float rim = 0.588 * log((1.0 - cover) / cover);
  float field = smoothstep(rim - 0.5, rim + 1.1, z);
  if (field <= 0.0) return vec4(0.0);
  vec2 bend = texture(tCloudMap, p / 61.0).ra * 5.0;
  vec2 s = mat2(0.80, 0.60, -0.60, 0.80) * (p + bend);
  // Two sheets of lumps at odds with each other hide the seams of the noise.
  float n = texture(tNoise, vec3(s.x * 0.21, 0.31, s.y * 0.37)).g * 0.6 + texture(tNoise, vec3(s.y * 0.153 + 0.4, 0.77, s.x * 0.119)).g * 0.4;
  float fine = texture(tNoise, vec3(s.x * 0.83, 0.13, s.y * 1.21)).b;
  float tau = field * smoothstep(0.78 - 0.42 * field, 1.08 - 0.34 * field, n + (fine - 0.6) * 0.16) * 0.8;
  float slant = min(2.6, 1.0 / max(dir.y, 0.05));
  // Thin places glow around the sun, thick ones send the light back evenly.
  return sheet(r, rr, dir, t, (1.0 - exp(-tau * slant)) * (1.0 - smoothstep(90.0, 170.0, t)), cs, cm, 0.62, 0.045 + 0.05 * exp(-tau), 0.006);
}

/** Cirrus: ice drawn out along the wind at ten kilometres. */
vec4 cirrus(vec3 cam, vec3 dir, float r, float cs, float cm) {
  float rr = RG + 9.5;
  float t = raySphere(r, dir.y, rr);
  if (t <= 0.0) return vec4(0.0);
  vec2 p = (cam + dir * t).xz + uDrift.zw;
  vec2 bend = vec2(fbm(p * 0.05 + 3.1), fbm(p * 0.05 + 9.7)) * 6.0 + vec2(fbm(p * 0.013 + 21.0), fbm(p * 0.013 + 37.0)) * 22.0;
  vec2 s = mat2(0.94, 0.34, -0.34, 0.94) * (p + bend);
  float f = fbm(s * vec2(0.045, 0.30)) * 0.50 + fbm(s * vec2(0.16, 0.95) + 5.0) * 0.38 + vnoise(s * vec2(0.6, 4.2) + 13.0) * 0.12 * (1.0 - smoothstep(20.0, 45.0, t));
  float veil = fbm(p * 0.03 + 11.0);
  float dens = smoothstep(0.76 - uCloud2.x * 0.42, 1.02, f * 0.75 + veil * 0.5) * 0.8;
  float slant = min(3.0, 1.0 / max(dir.y, 0.08));
  return sheet(r, rr, dir, t, 1.0 - exp(-dens * slant * 0.65), cs, cm, 0.72, 0.05, 0.004);
}

void main() {
  float az = vUv.x * 2.0 * PI;
  float el = vUv.y * vUv.y * (0.5 * PI + uDip) - uDip;
  vec3 dir = vec3(cos(el) * sin(az), sin(el), -cos(el) * cos(az));
  float r = RG + max(uCam.y, 0.0) * 0.001;
  // Below a closed deck: it is followed out to 58 km and carried down to the horizon from there.
  float lowest = uCloud.y / 58.0 - 0.00455;
  if (r < RG + uCloud.y && uCloud.x > 0.8) dir.y = max(dir.y, lowest);
  vec3 cam = vec3(uCam.x, uCam.y, uCam.z) * 0.001;
  float cs = dot(dir, uSunDir), cm = dot(dir, uMoonDir);
  vec3 L = vec3(0.0);
  float T = 1.0;
  float meanDist = 0.0, wsum = 0.0;

  if (uCloud.x > 0.01) {
    vec2 span = through(r, dir.y, RG + uCloud.y, RG + uCloud.y + uCloud.z);
    // Climbing through the layer, the clouds close by step aside so that the city stays in view.
    float aloft = smoothstep(0.55, 0.95, (r - RG) / uCloud.y);
    float a = max(span.x, aloft * 8.0), b = span.y;
    // Far off the ray runs through the layer at a slant: longer strides there, and a few more of them.
    float reach = clamp(b - a, 0.0, 14.0 + 0.55 * a);
    b = min(b, a + reach);
    float far = 1.0 - smoothstep(60.0, 95.0, a);
    if (b > a && far > 0.0) {
      int N = int(uSteps * (1.0 + smoothstep(14.0, 50.0, reach)));
      float dt = (b - a) / float(N);
      vec3 up = skyRadiance(vec3(0.0, 1.0, 0.0));
      vec3 side = 0.5 * (skyRadiance(normalize(vec3(dir.x, 0.12, dir.z))) + skyRadiance(normalize(vec3(-dir.x, 0.12, -dir.z))));
      // Neighbouring pixels start at evenly spread places, so that a little blur is enough to smooth the steps away.
      float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
      // Long strides through clear air, short ones from just before the edge of a cloud: that is where all the light is.
      float t = a + jitter * dt, stride = dt;
      int empty = 0;
      for (int i = 0; i < 2 * N && t < b; i++) {
        vec3 p = cam + dir * t;
        float rr = sqrt(r * r + t * t + 2.0 * r * dir.y * t);
        float hKm = rr - RG;
        p.y = hKm;
        float hn = saturate((hKm - uCloud.y) / uCloud.z);
        float d = cloudDensity(p, hn, t < 14.0 ? 2 : t < 40.0 ? 1 : 0) * far * mix(1.0, smoothstep(9.0, 26.0, t), aloft);
        if (stride == dt && d > 0.002) {
          stride = dt * 0.2;
          t = max(a, t - dt) + jitter * stride;
          empty = 0;
          continue;
        }
        if (stride < dt && d <= 0.002 && ++empty > 5) stride = dt;
        if (d > 0.002) {
          empty = 0;
          // Skylight fills the tops and the rims; the heart of a cloud and its base stay darker.
          vec3 amb = mix(side * 0.55, up * 0.9 + side * 0.35, hn) * mix(0.32, 0.18, d);
          vec3 below = cityGlowAt(vec2(p.x, p.z) * 1000.0) * 0.85 * exp(-hn * 1.8);
          vec3 S = lightAt(p, beam(r, rr, dir, t, uSunDir), uSunDir, uSunE, cs, d) + lightAt(p, beam(r, rr, dir, t, uMoonDir), uMoonDir, uMoonE, cm, d) + amb + below;
          float ext = d * THICK;
          float tr = exp(-ext * stride);
          L += T * S * (1.0 - tr);
          meanDist += T * (1.0 - tr) * t; wsum += T * (1.0 - tr);
          T *= tr;
          if (T < 0.01) { T = 0.0; break; }
        }
        t += stride;
      }
      if (wsum > 0.0) {
        float dist = meanDist / wsum;
        float hz = dist * (0.012 + uHaze.x * 1000.0 * uHaze.y * 0.001 / max(uCloud.y, 0.4) * 0.35);
        vec3 Ta = exp(-(vec3(7.9e-3, 14.6e-3, 30.2e-3) * dist * 0.75 + hz));
        L = L * Ta + skyRadiance(normalize(vec3(dir.x, max(dir.y, 0.01), dir.z))) * uFog.z * (1.0 - Ta) * (1.0 - T);
      }
    }
  }
  if (T > 0.01 && uAlto.x > 0.01) over(L, T, puffs(cam, dir, r, cs, cm));
  if (T > 0.01 && uCloud2.x > 0.01) over(L, T, cirrus(cam, dir, r, cs, cm));
  if (uShafts > 0.01) {
    vec4 rain = shafts(cam, dir, r, 0.5 * (skyRadiance(normalize(vec3(dir.x, 0.12, dir.z))) + skyRadiance(normalize(vec3(-dir.x, 0.12, -dir.z)))));
    L = rain.rgb + rain.w * L;
    T *= rain.w;
  }
  outColor = vec4(min(L * uExposure, vec3(200.0)), T);
}
