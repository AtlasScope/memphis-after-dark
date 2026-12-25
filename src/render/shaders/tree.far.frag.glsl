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
 * As the inside of a crown close by the picture is read so coarsely that nothing but the thick middle is left of it, and gets
 * leaves of its own that the sheet is too coarse to hold: the rim belongs to the sprays. Pines are airier, and closed only in
 * the thick of each tier.
 */
bool pine() { return (int(vLod.w + 0.5) & 32) != 0; }
float closed(float leaves) { return mix(min(leaves * (pine() ? 1.0 : 1.2), 1.0), pine() ? smoothstep(0.70, 0.94, leaves) : smoothstep(0.62, 0.88, leaves), vMix.w); }
float coarser() { return (pine() ? 2.0 : 3.0) * vMix.w; }
float clear(vec2 p) { vec2 a = 0.5 - abs(p - 0.5); return mix(1.0, smoothstep(0.05, 0.14, min(a.x, a.y)), vMix.w); }
vec2 toss(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
/** Leaves that lie about at random, one in each unit: how bright the one on top is, 0 in the gaps. */
float leafy(vec2 at) {
  vec2 i = floor(at - 0.5);
  float best = 0.0;
  for (int k = 0; k < 4; k++) {
    vec2 c = i + vec2(k & 1, k >> 1), r = toss(c), d = at - c - 0.5 - (r - 0.5) * 0.7;
    float a = (r.x * 7.0 + r.y * 13.0) * 6.2831853, ca = cos(a), sa = sin(a), u = (d.x * ca + d.y * sa) * 1.45, v = (d.y * ca - d.x * sa) * 2.7;
    best = max(best, (1.0 - smoothstep(0.62, 1.0, sqrt(u * u + v * v) + 0.25 * u)) * (0.35 + 0.65 * fract(r.x * 31.0 + r.y * 17.0)));
  }
  return best;
}
/** Two layers of them, `at` in texels: one is about a hand wide. */
float foliage(vec2 at) { return max(leafy(at / 1.35), 0.62 * leafy(mat2(0.8, -0.6, 0.6, 0.8) * at + vec2(17.0, 5.0))); }
/** How much a picture is magnified: 0 up to about the size it was painted for, 1 from two and a half times that. */
float magnified() { return (1.0 - vMix.w) * smoothstep(0.3, 1.3, -vLod.x) * (pine() ? 0.6 : 1.0); }
float spots(vec2 u0, vec2 u1, float w0, float w1, float big) {
  if (vMix.w == 0.0 && big == 0.0) return 0.5;
  vec2 size = vec2(textureSize(tFar, 0));
  float finer = smoothstep(1.6, 2.4, -vLod.x) * (1.0 - vMix.w), s = 0.0; // seen still larger they give way to leaves half as big
  if (finer < 1.0) s += (1.0 - finer) * (w0 * foliage(u0 * size) + (w1 > 0.0 ? w1 * foliage(u1 * size) : 0.0));
  if (finer > 0.0) s += finer * (w0 * foliage(u0 * size * 2.0) + (w1 > 0.0 ? w1 * foliage(u1 * size * 2.0) : 0.0));
  return s;
}
/** Smooth noise, two numbers from 0 to 1. */
vec2 soft(vec2 p) {
  vec2 i = floor(p), f = p - i;
  f *= f * (3.0 - 2.0 * f);
  return mix(mix(toss(i), toss(i + vec2(1.0, 0.0)), f.x), mix(toss(i + vec2(0.0, 1.0)), toss(i + 1.0), f.x), f.y);
}
/**
 * Clumps of leaves as small as can still be told apart: a picture that shrinks loses them, and a crown without them looks like
 * a cushion. They stay where they are in the picture, `at` in texels, and one size melts into the next. About -0.4 to 0.4.
 */
vec2 tufts(vec2 at) {
  float l = clamp(vLod.x + 1.5, 0.0, 7.0), k = floor(l), f = l - k; // two to four pixels wide: smaller ones would flicker
  vec2 p = mat2(0.83, 0.56, -0.56, 0.83) * at * exp2(-k); // askew, or rows would show
  return ((soft(p + k * 5.3) - 0.5) * (1.0 - f) + (soft(p * 0.5 + (k + 1.0) * 5.3) - 0.5) * f) / sqrt(1.0 - 2.0 * f + 2.0 * f * f);
}
/** Close by the soft rim of a crown breaks up into single leaves, the more of them the thicker it is; none float in the air beyond it. */
float broken(float leaves, float spot) { return smoothstep(-0.12, 0.12, spot - 1.0 + 1.34 * leaves - 0.3 * (1.0 - smoothstep(0.0, 0.4, leaves))); }
#ifdef SHADOW
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
void main() {
  vec2 p = vP.xy;
  vec2 c = textureLod(tFar, vR0.xy + p * vR0.zw, vLod.x).rg * inside(p);
  // Thin shade is a scatter of dots fixed to the tree, which the filter turns into half light.
  float a = (1.0 - (1.0 - c.r) * (1.0 - c.g * vMix.z)) * vMix.y;
  if (a < 0.08 + 0.84 * hash12(floor(p * vR0.zw * vec2(textureSize(tFar, 0)) * exp2(-floor(max(vLod.x, 0.0)))) + vMix.w * 91.0)) discard;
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
  if (vMix.w > 0.0) c.g += 0.3 * vMix.w * (spots(u0, u1, w0, w1, 0.0) - 0.5);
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

/** Flowers: plumes a hand or two long at the ends of the outer twigs, from afar only their share; on bare twigs all along. */
float flowers(vec2 at, float open, float order) {
  float plume = mix(smoothstep(0.10, 0.40, leafy(at / 4.5)), 0.5, smoothstep(0.6, 1.8, vLod.x));
  return mix(plume, 1.0, smoothstep(1.0, 1.8, vBloom.a)) * smoothstep(-0.25, 0.25, vBloom.a * smoothstep(0.15, 0.6, open) * 1.2 - order);
}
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
  float big = magnified(), spot = spots(u0, u1, w0, w1, big);
  bool brush = (how & 64) != 0;
  vec2 tuft = vec2(0.0);
#ifndef MIRROR
  if (vMix.w < 1.0 && vMix.z > 0.0) {
    vec2 size = vec2(textureSize(tFar, 0));
    tuft = tufts(u0 * size);
    if (vMix.x > 0.0) tuft = mix(tuft, tufts(u1 * size), w1 / max(w0 + w1, 1e-3));
    // Far away a clump would be as large as a crown.
    tuft *= (1.0 - vMix.w) * (1.0 - big) * mix(1.0, 0.5, smoothstep(2.2, 4.2, vLod.x)) * (brush ? 1.25 : 1.0);
  }
#endif
  c.g *= vMix.z >= 0.995 ? 1.0 : smoothstep(leaf.a - 0.3, leaf.a + 0.3, vMix.z * 1.6 - 0.3);
  float L = closed(c.g + 0.3 * vMix.w * (spot - 0.5)), mist = bare.a * vLod.z * (1.0 - vMix.w);
  if (big > 0.0) L = mix(L, broken(c.g, spot), big);
  if (brush) L = mix(L, broken(c.g, 0.5 + 1.2 * tuft.x), 0.8 * (1.0 - big)); // no smooth cushions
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
    n = whole(leaf.rg + tuft * 1.1);
    up = n.y * vSky.w + n.z * vSide.w;
    float nl = dot(n, vL.xyz), open = brush ? mix(leaf.b, 1.0, 0.5) : leaf.b; // the dark foot of a bush is hidden by the next one
    vec3 base = mix(vLeaf * (mix(0.72, 1.28, leaf.a) + 0.9 * (tuft.x + tuft.y)) * mix(1.0, 0.60 + 0.76 * spot, big), MISTLETOE, mist * (1.0 - L));
    float flower = vBloom.a > 0.0 ? flowers(u0 * vec2(textureSize(tFar, 0)), open, leaf.a) : 0.0;
    base = mix(base, vBloom.rgb, flower);
    base = mix(base, SNOW, uSnow * 0.6 * smoothstep(0.0, 0.8, up));
    float direct = mix(max(nl, 0.0), saturate(nl * 0.5 + 0.5) * 0.75, 0.45) * mix(0.30, 1.0, smoothstep(0.12, 0.62, open));
    float through = pow(saturate(-vL.z), 3.0) * 0.55 * open;
    sky = mix(vSide.rgb, vSky.rgb, saturate(up * 0.5 + 0.5)) * mix(0.32, 1.0, open);
    vec3 e = vSun.rgb * (direct + HANDED * (0.4 + 0.6 * open)) + sky + lampsOn(vCity, h, up) * mix(0.5, 1.0, open);
    vec3 green = base * e + base * mix(GLOW * sheer(vLeaf), vec3(1.0), flower) * vSun.rgb * through;
    // Twigs in leaf stand in their shade. Those of an evergreen are all but hidden, or a pine would look rusty from afar.
    lit = mix(lit * ((how & 16) != 0 ? mix(1.0, 0.1, smoothstep(0.0, 0.5, L)) : mix(1.0, 0.45, L)), green, saturate((L + mist) / max(a / max(vMix.y, 1e-3), 1e-3)));
  }
  outColor = vec4(lens(lit * mix(1.0, 0.16 + 0.62 * spot, vMix.w) * vThrough.rgb + vAdd.rgb), a);
}
#endif
