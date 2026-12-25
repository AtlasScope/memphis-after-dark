precision highp float;
#include <mad_sky>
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
    a = 1.0 - (1.0 - c.r) * (1.0 - c.g);
    a = clamp(a * 1.35, 0.0, 1.0);
    tone = mix(1.0, mix(0.7, 1.35, texture(tCardAux, vUv.xy).z), c.g);
  }
  a += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5) * 0.2 * step(0.02, a) * step(a, 0.98);
  if (a < 0.12) discard;
  outColor = vec4(lens(vColour * tone * (vSun * vL.w + vE)), a);
}
