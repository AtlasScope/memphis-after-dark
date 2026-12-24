precision highp float;
uniform sampler2D tCard; // coverage of twigs and of leaves
in vec4 vUv;
flat in vec4 vL;
out vec4 outColor;
#include <mad_sky>
#include <tree_lit>
uniform sampler2D tCardAux; // slope of the leaves, their shade
uniform float uClipY, uSnow;
in vec4 vThrough, vAdd;
in vec3 vE, vSun;
flat in vec4 vN;
flat in vec3 vLeaf, vTwigs;
void main() {
  if (vAdd.w < uClipY) discard;
  vec2 c = texture(tCard, vUv.xy).rg;
  float L = c.g * vL.w;
  float a = (1.0 - (1.0 - c.r) * (1.0 - L)) * vUv.z;
#ifdef SOFT
  if (a < 0.004) discard;
#else
  a += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5) * 0.2 * step(0.02, a) * step(a, 0.98);
  if (a < 0.12) discard;
#endif
  vec3 lit = mix(vTwigs, SNOW, uSnow * 0.3) * (vSun * twigPhase(vL.z) * 0.9 + vE);
  if (L > 0.002) {
    vec4 x = texture(tCardAux, vUv.xy);
    vec3 n = normalize(vN.xyz + vec3((x.xy * 2.0 - 1.0) * 0.9, 0.0));
    float nl = dot(n, vL.xyz);
    vec3 base = mix(vLeaf * mix(0.62, 1.30, x.z), SNOW, uSnow * 0.5 * saturate(n.y));
    float direct = mix(max(nl, 0.0), saturate(nl * 0.5 + 0.5) * 0.75, 0.4);
    vec3 e = vSun * direct + vE * mix(0.55, 1.1, x.z);
    vec3 green = base * e + base * GLOW * vSun * pow(saturate(-vL.z), 2.0) * 0.6;
    vec3 hv = normalize(vL.xyz + vec3(0.0, 0.0, 1.0));
    green += vSun * vN.w * pow(max(dot(n, hv), 0.0), 26.0) * 0.9;
    lit = mix(lit, green, saturate(L / max(a / max(vUv.z, 1e-3), 1e-3)));
  }
  outColor = vec4(lens(lit * vThrough.rgb + vAdd.rgb), a);
}
