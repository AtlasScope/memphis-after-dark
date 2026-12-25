#ifndef MAD_SKY
#define MAD_SKY
#include <mad_common>
uniform sampler2D tSkyView;    // azimuth x elevation, both lights included
uniform sampler2D tEnv;        // equirect environment with clouds and mips, exposed at uEnvExposure
uniform sampler2D tIrradiance; // octahedral irradiance
uniform float uEnvScale;       // current exposure / exposure the environment was baked with
uniform vec4 uHaze;            // x aerosol extinction at ground (1/m), y aerosol scale height (m), z fog extinction (1/m), w fog scale height (m)
uniform vec4 uFog;             // x fog base height, y city glow strength, z share of daylight that reaches the air under the clouds
uniform sampler2D tCityGlow;   // R very blurred city light, G share of direct light that gets past the clouds, world mapped
uniform vec4 uGlowRect;        // minE, minN, 1/width, 1/height

uniform sampler2D tFeeder;     // the order in which each feeder's district goes dark, 0..1
uniform vec4 uFeederRect;
uniform float uOutage;         // share of the city without power

/** 1 where the grid is up, 0 where it is down. */
float powerAt(vec2 xz) {
  if (uOutage <= 0.0) return 1.0;
  return step(uOutage, texture(tFeeder, (vec2(xz.x, -xz.y) - uFeederRect.xy) * uFeederRect.zw).r);
}

vec2 skyViewUv(vec3 d) {
  float az = atan(d.x, -d.z) / (2.0 * PI);
  float el = asin(clamp(d.y, -1.0, 1.0)) / (0.5 * PI);
  return vec2(fract(az), 0.5 + 0.5 * sign(el) * sqrt(abs(el)));
}
vec3 skyRadiance(vec3 d) { return texture(tSkyView, skyViewUv(d)).rgb; }

vec2 equirectUv(vec3 d) { return vec2(fract(atan(d.x, -d.z) / (2.0 * PI)), asin(clamp(d.y, -1.0, 1.0)) / PI + 0.5); }
/** Exposed environment radiance for a reflection of the given perceptual roughness. */
vec3 envRadiance(vec3 d, float rough) { return textureLod(tEnv, equirectUv(d), rough * 6.0).rgb * uEnvScale; }

vec2 octEncode(vec3 n) {
  n /= abs(n.x) + abs(n.y) + abs(n.z);
  vec2 p = n.y >= 0.0 ? n.xz : (1.0 - abs(n.zx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.z >= 0.0 ? 1.0 : -1.0);
  return p * 0.5 + 0.5;
}
/** Exposed sky + bounce irradiance arriving on a surface with normal n. */
vec3 skyIrradiance(vec3 n) { return texture(tIrradiance, octEncode(n)).rgb * uEnvScale; }

/** Light the city below throws up into the air, kcd/m2. */
vec3 cityGlowAt(vec2 worldXZ) {
  vec2 uv = (vec2(worldXZ.x, -worldXZ.y) - uGlowRect.xy) * uGlowRect.zw;
  vec2 e = abs(uv - 0.5);
  float g = texture(tCityGlow, uv).r;
  return vec3(0.96, 0.78, 0.66) * g * g * uFog.y * (1.0 - 0.94 * uOutage) * (1.0 - smoothstep(0.40, 0.5, max(e.x, e.y)));
}
/** Share of the sun or moon that the clouds let through to a place. */
float cloudShadeAt(vec2 worldXZ) {
  vec2 uv = (vec2(worldXZ.x, -worldXZ.y) - uGlowRect.xy) * uGlowRect.zw;
  vec2 e = abs(uv - 0.5);
  return mix(textureLod(tCityGlow, uv, 0.0).g, 1.0, smoothstep(0.42, 0.49, max(e.x, e.y)));
}
/** City light scattered back down from the sky in one direction. */
vec3 skyGlow(vec3 d) {
  vec3 g = vec3(0.0);
  float t0 = 0.0;
  for (int i = 0; i < 7; i++) {
    float t1 = 420.0 * pow(1.85, float(i));
    float t = 0.5 * (t0 + t1), dt = t1 - t0;
    t0 = t1;
    vec3 p = uCam + d * t;
    float hM = exp(-max(p.y, 0.0) / 1300.0), hR = exp(-max(p.y, 0.0) / 8000.0);
    // Short paths look blue, long ones lose their blue and turn amber.
    vec3 sc = vec3(1.0) * hM * 6.2e-5 + vec3(0.9e-5, 1.7e-5, 3.6e-5) * hR;
    g += cityGlowAt(p.xz) * sc * dt * exp(-vec3(2.6e-5, 4.0e-5, 6.8e-5) * t);
  }
  return g;
}

/** Optical depth of an exponential layer along a segment. */
float layerDepth(float h0, float h1, float H, float dist) {
  float a = exp(-max(h0, 0.0) / H), b = exp(-max(h1, 0.0) / H);
  float dh = h1 - h0;
  return dist * (abs(dh) < 0.5 ? a : (a - b) * H / dh);
}

uniform vec4 uLens;     // colour of the channel shown alone, and how far the lens has faded in
#ifndef BELONG           // a shader that draws parts of several channels in one call names its own varying here
uniform float uBelong;  // 1 on things that belong to that channel
#define BELONG uBelong
#endif

/** The x-ray: everything outside the soloed channel falls back to a quiet blue night. */
vec3 lens(vec3 c) {
  if (uLens.a <= 0.0) return c;
  float l = luma(c);
  l = l / (1.0 + l * 0.6);
  vec3 quiet = l * vec3(0.10, 0.15, 0.23) + vec3(0.0012, 0.0020, 0.0036);
  vec3 lit = uLens.rgb * (0.10 + 1.25 * l) + vec3(0.12) * l;
  return mix(c, mix(quiet, lit, BELONG), uLens.a);
}

/** Aerial perspective: exposed colour in, exposed colour out. */
vec3 applyAtmosphere(vec3 col, vec3 world) {
  vec3 v = world - uCam;
  float d = length(v);
  if (d < 1.0) return lens(col);
  vec3 dir = v / d;
  float airM = layerDepth(uCam.y, world.y, uHaze.y, d) * uHaze.x;
  float airR = layerDepth(uCam.y, world.y, 8000.0, d);
  float fog = layerDepth(uCam.y - uFog.x, world.y - uFog.x, uHaze.w, d) * uHaze.z;
  vec3 tau = vec3(7.87e-6, 14.59e-6, 30.25e-6) * airR + airM;
  vec3 T = exp(-tau);
  float Tf = exp(-fog);
  vec3 hd = normalize(vec3(dir.x, max(dir.y, 0.015), dir.z));
  vec3 air = skyRadiance(hd) * uExposure * uFog.z;
  vec3 glow = cityGlowAt(mix(uCam.xz, world.xz, 0.6)) * uExposure;
  col = col * T + (air + glow * 0.35) * (1.0 - T);
  vec3 fogCol = skyIrradiance(vec3(0.0, 1.0, 0.0)) * 0.30 + glow * 1.6;
  return lens(col * Tf + fogCol * (1.0 - Tf));
}
#endif
