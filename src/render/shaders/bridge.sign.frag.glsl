// Highway signs: retroreflective sheet, so they answer headlights from the side that reads them.
const float ON_ROAD = 1.0;
#define BELONG ON_ROAD
#include <mad_surface>
uniform sampler2D tAtlas;
uniform float uLampOn;
in vec3 vWorld;
in vec3 vNormal;
in vec2 vUv;
flat in float vLit;
out vec4 outColor;
void main() {
  vec4 sheet = texture(tAtlas, vUv);
  if (sheet.a < 0.5) discard;
  bool face = gl_FrontFacing;
  float rib = fract(vWorld.y / 0.305), seen = 1.0 - smoothstep(0.05, 0.2, fwidth(vWorld.y));
  Surface s;
  // The back is bare aluminium extrusions a foot high, dull after years outdoors
  s.albedo = face ? sheet.rgb / sheet.a * 0.86 : vec3(0.27, 0.28, 0.275) * (1.0 - 0.35 * seen * smoothstep(0.86, 0.95, rib));
  s.normal = normalize(face ? vNormal : -vNormal);
  s.rough = face ? 0.42 : 0.6;
  s.metal = 0.0;
  s.ao = 1.0;
  s.translucency = 0.0;
  s.height = 12.0;
  // Lit by the headlights that pass below and by the lamps over the road
  s.emissive = face ? s.albedo / PI * vec3(1.0, 0.94, 0.84) * 0.055 * uLampOn * vLit : vec3(0.0);
  outColor = vec4(shadeSurface(s, vWorld), 1.0);
}
