#include <mad_sky>
in vec3 vWorld;
in vec2 vAt;
in vec2 vRow;
flat in vec4 vFire;
flat in vec4 vSize;
uniform vec3 uKeyDir, uKeyColor;
uniform float uClipY, uCloudShadow, uLampOn;
out vec4 outColor;

/** Brightest a flame may come out of the camera: more, and by night it would be a white hole without any colour. */
const float WHITE = 15.0;

/** Light of an electric arc furnace: the arc jumps many times a second, blue and white; steel and flames glow steadily. */
vec3 furnace(float arcs, float seed) {
  float t = uTime * 13.0, jump = vnoise(vec2(t, seed)) * 0.75 + 0.5 * step(0.8, vnoise(vec2(t * 2.3, seed + 5.0)));
  return mix(vec3(1.95, 0.66, 0.09) * (0.8 + 0.2 * vnoise(vec2(uTime * 2.1, seed + 9.0))), vec3(0.62, 0.86, 1.75) * (0.25 + 1.25 * jump), arcs);
}

void main() {
  if (vWorld.y < uClipY) discard;
  float kind = vFire.x, seed = vFire.z, tall = vSize.x, wide = vSize.y, far = vSize.z;
  vec3 light;
  float a;
  if (kind < 0.5) {
    // Burning gas goes up in puffs. Everything is counted in widths of the flame: the wide ones are slow, the small ones quick.
    float unit = 0.42 * wide, speed = 1.9 * sqrt(9.8 * unit) / unit;
    float y = vAt.y, t = mod(uTime * speed, 2048.0);
    float sway = (vnoise(vec2(y * tall / unit * 0.33 - t * 0.33, seed * 7.0)) - 0.5) * 1.1 * smoothstep(0.05, 0.9, y);
    float half_ = 0.62 * (0.30 + 0.95 * smoothstep(0.0, 0.26, y)) * pow(max(1.0 - y, 0.0), 0.62);
    float body = 1.0 - abs(vAt.x - sway) / max(half_, 0.02);
    vec2 q = vec2(vAt.x * wide * 0.5, y * tall) / unit;
    float fine = saturate(1.4 - 2.2 * far / unit);
    float n = mix(0.47, fbm(vec2(q.x * 1.5 + seed * 3.0, q.y * 0.9 - t)), fine);
    float tongues = (n - 0.47) * mix(0.7, 4.6, smoothstep(0.0, 0.8, y));
    float d = body + tongues - 0.25 * y;
    a = smoothstep(0.02, 0.42, d) * smoothstep(0.0, 0.05, y);
    float heat = saturate(d * 0.95 - y * 0.30 + 0.12);
    light = mix(vec3(0.42, 0.052, 0.004), vec3(1.0, 0.36, 0.06), smoothstep(0.05, 0.45, heat));
    light = mix(light, vec3(1.75, 1.02, 0.42), smoothstep(0.4, 0.95, heat));
    // The gas leaves the tip faster than it burns: blue and faint at first.
    light = mix(vec3(0.05, 0.11, 0.42) * 0.5, light, smoothstep(0.02, 0.13, y));
    light *= min(vFire.y * uExposure, WHITE);
    a *= 0.92;
  } else if (kind < 1.5) {
    // Behind louvres and open doors.
    float slat = tall > 3.0 ? 1.0 : mix(0.6, smoothstep(0.30, 0.42, abs(fract(vAt.y * tall / 0.55) - 0.5) * 2.0), saturate(1.2 - 3.0 * far));
    float posts = mix(0.9, step(0.12, fract((vAt.x * 0.5 + 0.5) * wide / 2.4)), saturate(1.2 - 3.0 * far));
    if (tall > 3.0) posts = 1.0;
    float here = tall > 3.0 ? mix(0.35, 1.0, vAt.y) : 0.35 + 0.65 * exp(-6.0 * vAt.x * vAt.x) * (0.7 + 0.6 * vnoise(vec2(vAt.x * wide * 0.12 + seed, uTime * 1.7)));
    light = furnace(vFire.w, 1.0) * here * min(vFire.y * uExposure, WHITE * 0.36) * slat * posts;
    a = 1.0;
  } else {
    // A cloud of dust or fume, thickest where it starts.
    vec2 q = vec2(vAt.x * wide, vAt.y * tall) / (0.45 * wide), g = q - vec2(0.0, mod(uTime * 0.23, 2048.0));
    bool fume = kind > 2.5;
    if (fume) {
      // Fume from a roof is a veil in shreds that thins out. Neighbours overlap and share their pattern: no picture has an edge.
      float across = 1.0 - vAt.x * vAt.x, t = mod(uTime * 0.35, 2048.0);
      float n = fbm(vRow / vec2(19.0, 13.0) - vec2(t * 0.12, t)) * 0.7 + fbm(vRow / 7.0 + vec2(5.0, -1.9 * t)) * 0.3;
      a = vFire.y * across * across * smoothstep(0.0, 0.16, vAt.y) * pow(max(1.0 - vAt.y, 0.0), 1.6) * smoothstep(0.30, 0.72, n + 0.12 * (1.0 - vAt.y));
    } else {
      float n = fbm(g * 1.7 + seed * 5.0), r = length(vec2(vAt.x * 1.05, vAt.y * 1.7 - 0.75));
      a = vFire.y * saturate(saturate(1.0 - r) * 1.5 + (n - 0.5) * 1.7) * smoothstep(0.0, 0.12, vAt.y);
    }
    float power = powerAt(vWorld.xz);
    vec3 lamp = vec3(1.1, 0.98, 0.72) * 0.030 * uLampOn * power * uExposure;
    vec3 day = skyIrradiance(vec3(0.0, 1.0, 0.0)) * 0.8 + uKeyColor * uExposure * uCloudShadow * 0.42;
    light = mix(vec3(0.42, 0.36, 0.26), vec3(0.30, 0.27, 0.25), fume ? 1.0 : vFire.w) / PI * day + lamp * 0.2;
    if (fume) light += furnace(vFire.w, 1.0) * min(0.008 * uExposure, WHITE * 0.22) * exp(-2.8 * vAt.y);
  }
  a *= vSize.w;
  // The air dims a flame like anything else; what it adds counts only for the covered part.
  vec3 c = applyAtmosphere(light, vWorld);
  a *= mix(1.0, 0.25, uLens.w * (1.0 - uBelong));
  if (a < 0.002) discard;
  outColor = vec4(c * a, a);
}
