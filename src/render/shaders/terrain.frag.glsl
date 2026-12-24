// Ground: aerial colour, seasonal grass, close-range detail, damp river banks.
#include <mad_surface>
#include <mad_ortho>
uniform vec4 uSeason; // x dormant grass, y bare trees, z autumn colour, w fresh green
in vec3 vWorld;
in vec3 vNormal;
out vec4 outColor;

void main() {
  vec3 w = vWorld;
  vec2 en = vec2(w.x, -w.z);
  float dist = length(uCam - w);
  vec4 o = orthoAt(en);
  vec3 albedo = o.rgb;
  float veg = o.a;
  vec3 N = normalize(vNormal);

  // Bermuda grass goes tan after the first frost; fescue lawns and weeds stay green.
  float lawn = fbm(en * 0.011) * 0.65 + fbm(en * 0.045 + 9.0) * 0.35;
  float dormant = uSeason.x * veg * smoothstep(0.30, 0.52, lawn);
  float l = luma(albedo);
  vec3 straw = vec3(1.42, 1.12, 0.66) * mix(l, 0.105, 0.55);
  albedo = mix(albedo, straw, dormant * 0.85);
  albedo = mix(albedo, albedo * vec3(0.86, 1.10, 0.80), uSeason.w * veg);

  // Aerial pixels are 30 cm to a metre across: add structure below that when close.
  float near = 1.0 - smoothstep(60.0, 420.0, dist);
  if (near > 0.0) {
    float g = fbm(en * 1.9) * 0.6 + vnoise(en * 9.0) * 0.4;
    float blade = vnoise(en * vec2(31.0, 23.0));
    float grain = mix(vnoise(en * 26.0) * 0.5 + 0.25, mix(g, blade, 0.45), veg);
    albedo *= 1.0 + near * (grain - 0.5) * mix(0.28, 0.75, veg);
    vec2 e = vec2(0.22, 0.0);
    float h0 = fbm(en * 1.9), hx = fbm((en + e.xy) * 1.9), hy = fbm((en + e.yx) * 1.9);
    N = normalize(N + near * veg * 0.9 * vec3(h0 - hx, 0.0, hy - h0));
  }

  // The bank stays dark and wet just above the waterline.
  float above = w.y - uWaterLevel;
  float damp = 1.0 - smoothstep(0.05, 0.9 + 0.5 * vnoise(en * 0.12), above);
  albedo *= mix(1.0, 0.5, damp);

  float wet = max(uWet * (1.0 - veg * 0.7), damp * 0.8);
  albedo *= mix(1.0, 0.62, wet * 0.8);
  albedo = mix(albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.35, 0.75, N.y - 0.25 * fbm(en * 0.2)));

  Surface s;
  s.albedo = albedo;
  s.normal = N;
  s.rough = mix(mix(0.92, 0.98, veg), 0.22, wet);
  s.metal = 0.0;
  s.emissive = vec3(0.0);
  s.ao = 1.0;
  s.translucency = veg * 0.25;
  s.height = 0.0;
  outColor = vec4(shadeSurface(s, w), 1.0);
}
