precision highp float;
#include <mad_sky>
#define LAYERED
#include <tree_lit>
uniform sampler2D tCard, tCardAux;
uniform float uClipY;
in vec4 vUv;
in vec4 vThrough, vAdd;
in vec3 vE, vSun;
flat in vec4 vL;
flat in vec3 vColour;
out vec4 outColor;
void main() {
  if (vAdd.w < uClipY) discard;
  float a, tone = 1.0;
  if (vUv.w > 0.5) {
    // An oak leaf: an oval with lobes, a pale rib down the middle.
    vec2 p = (vUv.xy - 0.5) * 2.0;
    float k = vUv.w * 10.0, side = abs(p.y) * (1.0 + 0.5 * abs(p.x));
    float outline = sqrt(max(0.0, 1.0 - p.x * p.x)) * (0.62 + 0.26 * abs(sin(p.x * (3.2 + fract(k * 0.37) * 2.0) + k)));
    a = smoothstep(outline + 0.06, outline - 0.06, side);
    tone = mix(0.8, 1.2, fract(k * 0.618)) * mix(1.25, 1.0, smoothstep(0.02, 0.10, abs(p.y)));
  } else {
    vec2 c = texture(tCard, vUv.xy).rg;
    vec4 x = texture(tCardAux, vUv.xy);
    float leaves = c.g * smoothstep(x.w - 0.12, x.w + 0.12, vUv.z * 1.24 - 0.12);
    a = 1.0 - (1.0 - c.r) * (1.0 - leaves);
    tone = mix(1.0, mix(0.55, 1.3, x.z) * mix(0.75, 1.25, x.w), leaves / max(a, 1e-3));
    a = clamp(a * 1.35, 0.0, 1.0);
  }
  a = layered(a, grains(vUv.w > 0.5 ? vUv.xy * 24.0 : vUv.xy * vec2(textureSize(tCard, 0)), fract(dot(vColour, vec3(311.0, 173.0, 97.0)))));
  if (a < 0.1) discard;
  outColor = vec4(lens(vColour * tone * (vSun * vL.w + vE)), a);
}
