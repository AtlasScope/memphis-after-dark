precision highp float;
uniform sampler2D tFar; // coverage of the bare tree and of the leaves
flat in vec4 vR0, vR1;
flat in vec4 vMix;
flat in vec4 vLod;
in vec4 vP;
out vec4 outColor;

float inside(vec2 p) { vec2 a = abs(p - 0.5); return step(max(a.x, a.y), 0.5); }
/**
 * Leaves that nearly close a crown close it: it hides what stands behind it, so the least gap would let the bright sky shine.
 * Only pines stay as airy as they are. As the inside of a crown close by the picture is read so coarsely that nothing but
 * the thick middle is left of it: the rim belongs to the sprays.
 */
float closed(float leaves) { return mix(min(leaves * (vLod.w > 15.5 ? 1.0 : 1.2), 1.0), smoothstep(0.62, 0.88, leaves), vMix.w); }
float coarser() { return 3.0 * vMix.w; }
float clear(vec2 p) { vec2 a = 0.5 - abs(p - 0.5); return mix(1.0, smoothstep(0.05, 0.14, min(a.x, a.y)), vMix.w); }
#ifdef SHADOW
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
void main() {
  vec2 p = vP.xy;
  vec2 c = textureLod(tFar, vR0.xy + p * vR0.zw, vLod.x).rg * inside(p);
  // Thin shade is a scatter of dots fixed to the tree, which the filter turns into half light.
  float a = (1.0 - (1.0 - c.r) * (1.0 - c.g * vMix.z)) * vMix.y;
  if (a < 0.08 + 0.84 * hash12(floor(p * vR0.zw * vec2(textureSize(tFar, 0)) * exp2(-floor(vLod.x))) + vMix.w * 91.0)) discard;
  outColor = vec4(1.0);
}
#elif defined(CORE)
// Only the depth, and only where nothing shows through: a rim that hid the twigs behind it would shine.
uniform sampler2D tFarLeaf;
void main() {
  vec2 u0 = vR0.xy + vP.xy * vR0.zw, u1 = vR1.xy + vP.zw * vR1.zw;
  float w1 = vMix.x * inside(vP.zw), w0 = (1.0 - vMix.x) * inside(vP.xy);
  vec2 c = textureLod(tFar, u0, vLod.x + coarser()).rg * w0 * clear(vP.xy) + textureLod(tFar, u1, vLod.y + coarser()).rg * w1 * clear(vP.zw);
  if (vMix.z < 0.995) {
    float when = mix(textureLod(tFarLeaf, u0, vLod.x - 1.0).a, textureLod(tFarLeaf, u1, vLod.y - 1.0).a, w1 / max(w0 + w1, 1e-3));
    c.g *= smoothstep(when - 0.3, when + 0.3, vMix.z * 1.6 - 0.3);
  }
  if ((1.0 - (1.0 - c.r * (1.0 - vMix.w)) * (1.0 - closed(c.g))) * vMix.y < 0.995) discard;
  outColor = vec4(0.0);
}
#else
#include <mad_sky>
#include <tree_lit>
uniform sampler2D tFarBare, tFarLeaf;
uniform float uClipY, uSnow;
in vec4 vThrough, vAdd, vSky, vSide;
in vec3 vCity;
in vec4 vSun;
flat in vec4 vL, vWood;
flat in vec3 vLeaf;
flat in vec4 vBloom;

/** Two of the channels hold a direction, which turns with its picture. */
vec4 aim(vec4 v, bool mirrored, bool spun) {
  v.xy = v.xy * 2.0 - 1.0;
  if (spun) v.xy = mat2(cos(vL.w), -sin(vL.w), sin(vL.w), cos(vL.w)) * v.xy;
  if (mirrored) v.x = -v.x;
  return v;
}
vec3 whole(vec2 n) { return vec3(n, sqrt(max(0.05, 1.0 - dot(n, n)))); }

void main() {
  if (vAdd.w < uClipY) discard;
  int how = int(vLod.w + 0.5);
  vec2 u0 = vR0.xy + vP.xy * vR0.zw, u1 = vR1.xy + vP.zw * vR1.zw;
  float w1 = vMix.x * inside(vP.zw), w0 = (1.0 - vMix.x) * inside(vP.xy);
  vec2 c = textureLod(tFar, u0, vLod.x + coarser()).rg * w0 * clear(vP.xy);
  vec4 bare = aim(textureLod(tFarBare, u0, vLod.x - 1.0), (how & 1) != 0, (how & 4) != 0);
  vec4 leaf = aim(textureLod(tFarLeaf, u0, vLod.x - 1.0), (how & 1) != 0, (how & 4) != 0);
  if (vMix.x > 0.0) {
    c += textureLod(tFar, u1, vLod.y + coarser()).rg * w1 * clear(vP.zw);
    float k = w1 / max(w0 + w1, 1e-3);
    bare = mix(bare, aim(textureLod(tFarBare, u1, vLod.y - 1.0), (how & 2) != 0, (how & 8) != 0), k);
    leaf = mix(leaf, aim(textureLod(tFarLeaf, u1, vLod.y - 1.0), (how & 2) != 0, (how & 8) != 0), k);
  }
  float L = closed(c.g * (vMix.z >= 0.995 ? 1.0 : smoothstep(leaf.a - 0.3, leaf.a + 0.3, vMix.z * 1.6 - 0.3))), mist = bare.a * vLod.z * (1.0 - vMix.w);
  c.r *= 1.0 - vMix.w;
  float a = (1.0 - (1.0 - max(c.r, mist)) * (1.0 - L)) * vMix.y;
#if defined(MIRROR)
  if (a < 0.15 + 0.7 * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))))) discard;
#else
  if (a < 0.004) discard;
#endif
  float h = max(vThrough.w, 0.0);

  // Wood: limbs show a lit and a dark side, twigs only the average of theirs.
  vec3 n = whole(bare.rg);
  float up = n.y * vSky.w + n.z * vSide.w;
  float round = mix(max(dot(n, vL.xyz), 0.0), twigPhase(vL.z), bare.b);
  vec3 wood = vWood.rgb * mix(vec3(1.0), vWood.a * TWIG, bare.b);
  wood = mix(wood, SNOW, uSnow * 0.55 * smoothstep(-0.2, 0.7, up + 0.4 * bare.b));
  vec3 sky = mix(vSide.rgb, vSky.rgb, saturate(up * 0.5 + 0.5));
  vec3 lit = wood * (vSun.rgb * vSun.a * round * mix(1.0, 0.8, bare.b) + sky * 0.7 + lampsOn(vCity, h, up));

  // Leaves: soft clumps with dark insides, glowing when the light comes from behind.
  if (L + mist > 0.002) {
    n = whole(leaf.rg);
    up = n.y * vSky.w + n.z * vSide.w;
    float nl = dot(n, vL.xyz), open = leaf.b;
    vec3 base = mix(vLeaf * mix(0.72, 1.28, leaf.a), MISTLETOE, mist * (1.0 - L));
    float flower = vBloom.a > 0.0 ? smoothstep(-0.08, 0.08, vBloom.a * smoothstep(0.1, 0.5, open) - leaf.a) : 0.0;
    base = mix(base, vBloom.rgb, flower);
    base = mix(base, SNOW, uSnow * 0.6 * smoothstep(0.0, 0.8, up));
    float direct = mix(max(nl, 0.0), saturate(nl * 0.5 + 0.5) * 0.75, 0.45) * mix(0.30, 1.0, smoothstep(0.12, 0.62, open));
    float through = pow(saturate(-vL.z), 3.0) * 0.55 * open;
    sky = mix(vSide.rgb, vSky.rgb, saturate(up * 0.5 + 0.5)) * mix(0.32, 1.0, open);
    vec3 e = vSun.rgb * (direct + HANDED * (0.4 + 0.6 * open)) + sky + lampsOn(vCity, h, up) * mix(0.5, 1.0, open);
    vec3 green = base * e + base * mix(GLOW * sheer(vLeaf), vec3(1.0), flower) * vSun.rgb * through;
    lit = mix(lit * mix(1.0, 0.45, L), green, saturate((L + mist) / max(a / max(vMix.y, 1e-3), 1e-3)));
  }
  outColor = vec4(lens(lit * mix(1.0, 0.45, vMix.w) * vThrough.rgb + vAdd.rgb), a);
}
#endif
