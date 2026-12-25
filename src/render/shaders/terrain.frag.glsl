// Ground: aerial colour, seasonal grass, close-range detail, damp river banks.
#define WET_GROUND
#include <mad_surface>
#include <mad_ortho>
#include <mad_shore>
#include <mad_detail>
uniform float uFall;
uniform vec4 uSeason; // x dormant grass, y bare trees, z autumn colour, w fresh green
in vec3 vWorld;
in vec3 vNormal;
out vec4 outColor;

void main() {
  vec3 w = vWorld;
  vec2 en = vec2(w.x, -w.z);
  vec2 ex = dFdx(en), ey = dFdy(en);
  float dist = length(uCam - w);
  // A distant mesh is too coarse to hold a waterline. The map of what the river reaches draws it instead.
  float above = w.y - uWaterLevel - uFall;
  if (uShore.w > 0.5 && max(abs(en.x), abs(en.y)) < 40960.0) {
    float apart = mapRules(dist), arrives = apart > 0.0 ? arrivalAt(en) : 0.0;
    above = mix(above, arrives - uWaterLevel, apart);
    if (apart > 0.0 && arrives < uWaterLevel - 4.0 * (1.0 - apart)) {
      // It gives way only where the river then shows, or a hole would open between the two.
      vec3 V = (uCam - w) / dist;
      float on = (w.y - uWaterLevel) / max(V.y, 0.001);
      vec3 at = w - V * clamp(on, -0.5 * dist, 4000.0);
      if (riverShows(vec2(at.x, -at.z), V, dist + on, uCam.y - uWaterLevel, mapRules(dist + on))) discard;
    }
  }
  vec4 o = orthoGrad(en, ex, ey);
  vec3 albedo = o.rgb;
  float veg = o.a;
  vec3 N = normalize(vNormal);

  float lawn = fbm(en * 0.011) * 0.65 + fbm(en * 0.045 + 9.0) * 0.35;
  albedo = winterGrass(albedo, veg, lawn, uSeason.x);
  vec4 shaded = underTrees(albedo, o, uSeason.y, dist);
  albedo = shaded.rgb;
  albedo = mix(albedo, albedo * vec3(0.86, 1.10, 0.80), uSeason.w * veg);

  // Aerial pixels are 30 cm to a metre across. Closer than that, the material takes over.
  float cavity = 1.0, rough = mix(0.92, 0.98, veg);
  float near = 1.0 - smoothstep(110.0, 260.0, dist);
  if (near > 0.0) {
    int layer = groundCode(en) - 1;
    float fray = vnoise(en * 2.3) * 0.25;
    if (layer < 3 && veg < 0.24 + fray) layer = o.r > o.b * 1.55 ? 3 : 8; // paths, bare patches, car parks
    else if (layer < 0) {
      // Grass does not grow under a closed forest, whose picture is dark for a dozen metres around.
      bool forest = shaded.a > 0.2 + fray && luma(orthoGrad(en, vec2(12.0, 0.0), vec2(0.0, 12.0)).rgb) < 0.057;
      layer = forest ? 2 : lawn > 0.52 ? 1 : 0;
    }
    vec4 d = detailLayer(layer, en, ex, ey);
    // What the picture shows as light green in a mapped wood is no floor of leaves in summer but weeds and vines.
    vec3 own = layer == 2 ? mix(vec3(0.125, 0.085, 0.052), albedo, (1.0 - shaded.a) * smoothstep(0.35, 0.6, veg) * (1.0 - uSeason.y)) : layer == 4 ? vec3(0.34, 0.285, 0.205) : layer == 5 ? vec3(0.165, 0.128, 0.09)
      : layer == 6 ? vec3(0.27, 0.255, 0.225) : layer == 7 ? vec3(0.20, 0.182, 0.155) : layer == 10 ? vec3(0.22, 0.21, 0.195) : layer > 7 || layer == 3 ? pavingColour(albedo) : albedo;
    albedo = mix(albedo, own, near * (layer > 7 || layer == 3 ? 1.0 : 0.6));
    vec3 tint = layer < 2 ? mix(vec3(0.84, 0.70, 0.52), vec3(1.04, 1.07, 0.97), saturate(d.a * 1.3)) : vec3(1.0);
    albedo *= mix(vec3(1.0), 2.0 * d.b * tint, near);
    vec2 g = (d.rg - 0.5) * 4.0 * near * (layer < 3 ? 0.55 : 1.0);
    N = normalize(N + vec3(-g.x, 0.0, g.y));
    cavity = mix(1.0, saturate(0.45 + d.a), near * 0.7);
  }

  // The bank stays dark and wet just above the waterline.
  float damp = 1.0 - smoothstep(0.05, 0.9 + 0.5 * vnoise(en * 0.12), above);
  albedo *= mix(1.0, 0.5, damp);

  float wet = max(uWet * (1.0 - veg * 0.7), damp * 0.8);
  albedo *= mix(1.0, 0.62, wet * 0.8);
  // Rain stands in the low spots of yards and car parks.
  float hard = saturate(1.0 - veg * 4.0) * smoothstep(0.985, 0.998, vNormal.y);
  float pool = uWet > 0.3 ? hard * smoothstep(0.58, 0.70, vnoise(en * 0.23) * 0.7 + vnoise(en * 1.1) * 0.3 + 0.12 * (uWet - 0.6)) * smoothstep(0.35, 0.8, uWet) : 0.0;
  N = normalize(mix(N, vec3(0.0, 1.0, 0.0), max(pool, 0.4 * wet * hard)));
  albedo = mix(albedo, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.35, 0.75, N.y - 0.25 * fbm(en * 0.2)));

  Surface s;
  s.albedo = albedo;
  s.normal = N;
  s.rough = mix(mix(rough, 0.24, wet), 0.05, pool);
  s.metal = 0.0;
  s.emissive = vec3(0.0);
  s.ao = cavity;
  s.translucency = veg * 0.25;
  s.height = 0.0;
  outColor = vec4(shadeSurface(s, w), 1.0);
}
