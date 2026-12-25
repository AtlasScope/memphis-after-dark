// What every tree shader shares: the record of a tree, its model, wind, and light worked out at the vertices.
#define MAD_NO_SHADE
#include <mad_surface>
#include <mad_vertex>
#define MODELS 20
#define PATCHES 17  // from this model on a record stands for a piece of forest
#define PINE 10
#define SHRUB 16
bool isEvergreen(int model) { return model == PINE || model == 11 || model == 14 || model == 19; } // magnolia, red cedar, a stand of pines
uniform highp usampler2D tTree;
uniform highp sampler2D tModel;   // first texel: height, radius; then two texels for each picture
uniform vec2 uWind;
uniform float uNear[MODELS];      // trees closer than this are drawn branch by branch
uniform vec4 uBark[MODELS];       // colour of the bark, how much paler the twigs are
uniform vec4 uLeafA[MODELS], uLeafB[MODELS]; // colour and share of the leaves today, on the earliest and the latest tree
uniform vec4 uBloom[MODELS];      // colour of the flowers and their share: 0..1 one half of the trees, below 0 the other half, 1..2 all
uniform highp sampler2D tLand;     // height of the ground round the viewer: one texel for 2 m, wrapping round
uniform highp sampler2D tLandWide; // the same with 8 m

struct Tree {
  vec3 foot;
  float H, R;       // height and crown radius
  vec2 size;        // the same of its model
  vec2 scale;       // across and up, against the model
  int model;
  float yaw, flip;  // turn about the trunk; -1 mirrors
  float rank;       // 0 the most important tree of its tile, 1 the least
  float late;       // 0..1, how late this one turns and drops
  float tint;       // brightness of the crown in the aerial picture, 1 is usual
  float mist;       // 1 where mistletoe grows
  float thin;       // share of the usual distance where its wood begins to thin out
};
Tree treeAt(uint id) {
  uvec4 t = texelFetch(tTree, ivec2(id & 1023u, id >> 10u), 0);
  Tree a;
  a.foot = vec3(uintBitsToFloat(t.x), float(t.z & 65535u) * 0.005 - 60.0, uintBitsToFloat(t.y));
  a.H = float((t.z >> 16u) & 255u) * 0.2;
  a.R = float(t.z >> 24u) * 0.2;
  a.model = int(t.w & 31u);
  a.mist = float((t.w >> 5u) & 1u);
  a.thin = pow(0.6, float((t.w >> 6u) & 3u));
  a.rank = float((t.w >> 8u) & 255u) / 255.0;
  a.yaw = float((t.w >> 16u) & 255u) * 0.0245437;
  a.flip = ((t.w >> 23u) & 1u) == 0u ? 1.0 : -1.0;
  a.tint = 0.62 + 0.05 * float((t.w >> 24u) & 15u);
  a.late = float(t.w >> 28u) / 15.0;
  a.size = texelFetch(tModel, ivec2(0, a.model), 0).xy;
  a.scale = vec2(a.R, a.H) / a.size.yx;
  return a;
}
/** Leaves on this tree today: colour, and how many are left. */
vec4 foliage(Tree t) {
  vec4 l = mix(uLeafA[t.model], uLeafB[t.model], t.late);
  return vec4(l.rgb * t.tint, max(l.a, 0.0));
}
/** Leaves come and go by whole twigs: how much of a patch that lets go at `when` is still there. */
float kept(float share, float when) { return share >= 0.995 ? 1.0 : smoothstep(when - 0.10, when + 0.10, share * 1.2 - 0.1); }
/** Flowers on this tree today: colour and share of the crown. Where most are pink some are white, and of crepe myrtles some lavender. */
vec4 blossom(Tree t) {
  vec4 b = uBloom[t.model];
  float half_ = step(0.5, fract(t.late * 7.5 + 0.25)), sort = fract(t.yaw * 2.13);
  float share = b.a > 1.0 ? b.a - 1.0 : b.a > 0.0 ? b.a * half_ : -b.a * (1.0 - half_);
  if (b.r > 0.35 && sort > 0.66) b.rgb = vec3(0.60, 0.59, 0.55);
  else if (b.r > 0.35 && b.a < 0.0 && sort > 0.42) b.rgb = vec3(0.34, 0.20, 0.38);
  return vec4(b.rgb, share);
}
float landAt(highp sampler2D map, vec2 p) {
  ivec2 i = ivec2(floor(p));
  vec2 f = p - vec2(i);
  float a = texelFetch(map, i & 63, 0).r, b = texelFetch(map, (i + ivec2(1, 0)) & 63, 0).r;
  float c = texelFetch(map, (i + ivec2(0, 1)) & 63, 0).r, d = texelFetch(map, (i + 1) & 63, 0).r;
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
/** Height of the ground as it is drawn, up to some 250 m from the viewer. */
float groundAt(vec2 xz) {
  vec2 off = abs(xz - uBendCenter.xz);
  return max(off.x, off.y) < 58.0 ? landAt(tLand, xz * 0.5) : landAt(tLandWide, xz * 0.125);
}
/** Bushes of the banks and woods, which drop all their leaves: the decoder gives them the earliest dates of their kind. */
bool isBrush(Tree t) { return t.model == SHRUB && t.late < 0.25; }
vec3 barkOf(Tree t) { return uBark[t.model].rgb * mix(0.85, 1.15, fract(t.yaw * 3.7)) * (1.0 - 0.42 * uWet); }

/**
 * How much of the sun (x) and of the sky (y) gets to a point of a crown, given from its foot. The crown counts as a ball:
 * bare twigs let a little under half of the light through from side to side, leaves a fifth.
 */
vec2 inCrown(vec3 at, float H, float R, float leaves) {
  vec3 axes = vec3(R, H * 0.40, R), q = (at - vec3(0.0, H * 0.62, 0.0)) / axes, l = normalize(uKeyDir / axes);
  float b = dot(q, l), d = b * b - dot(q, q) + 1.0, way = 0.0;
  if (d > 0.0) { d = sqrt(d); way = max(d - b, 0.0) - max(-d - b, 0.0); }
  return vec2(exp(-mix(0.42, 0.8, leaves) * way), mix(mix(0.60, 0.95, saturate(dot(q, q))), 1.0, leaves));
}

/** How far the wind moves a point h metres up a tree. Gusts travel across the city with the wind. */
vec2 sway(vec2 at, float h, float H, float phase) {
  float v = length(uWind);
  if (v < 0.2) return vec2(0.0);
  vec2 dir = uWind / v;
  float gust = vnoise(at * 0.013 - dir * uTime * v * 0.013);
  float push = 0.0030 * v * v * (0.25 + 1.5 * gust * gust);
  float w = 1.9 / (1.0 + H * 0.035);
  float swing = sin(uTime * w + phase * 6.28) * 0.38 + sin(uTime * w * 2.3 + phase * 17.0) * 0.14;
  float bend = pow(clamp(h / H, 0.0, 1.3), 1.7) * min(H, 24.0) / 20.0;
  vec2 across = vec2(-dir.y, dir.x);
  return (dir * (push + push * swing) + across * push * 0.45 * sin(uTime * w * 0.8 + phase * 11.0)) * bend;
}

/** The air between here and the eye, as a factor and an addend: applyAtmosphere() taken apart. */
void airTo(vec3 world, out vec3 through, out vec3 add) {
  vec3 v = world - uCam;
  float d = max(length(v), 1.0);
  vec3 dir = v / d;
  float airM = layerDepth(uCam.y, world.y, uHaze.y, d) * uHaze.x;
  float airR = layerDepth(uCam.y, world.y, 8000.0, d);
  float fog = exp(-layerDepth(uCam.y - uFog.x, world.y - uFog.x, uHaze.w, d) * uHaze.z);
  vec3 T = exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * airR + airM));
  vec3 hd = normalize(vec3(dir.x, max(dir.y, 0.015), dir.z));
  vec3 glow = cityGlowAt(mix(uCam.xz, world.xz, 0.6)) * uExposure;
  through = T * fog;
  vec3 air = skyRadiance(hd) * uExposure * uFog.z;
  add = (air + glow * 0.35) * (1.0 - T) * fog + fogColour(air, glow) * (1.0 - fog);
}

/** Sun or moon on a crown, already exposed and over pi. The sample is taken clear of the tree's own shadow. */
vec3 keyLight(vec3 p, float clear) {
  if (uKeyColor.g <= 0.0) return vec3(0.0);
  return uKeyColor * uCloudShadow * keyShadow(p + uKeyDir * clear, uKeyDir) * uExposure / PI;
}
/** The same for a point of a crown, but for the shade of the crown itself, which inCrown() knows more evenly. */
vec3 keyOn(Tree t, vec3 p) {
  return keyLight(p, max(t.R * 0.5 + 1.5 - dot(p - t.foot - vec3(0.0, t.H * 0.5, 0.0), uKeyDir), 0.35));
}
/** What hides the sky from a point, leaves and walls, passes some of the daylight on. `open`: how much of the sky is left. */
vec3 handedOn(float open) {
  vec3 sun = uKeyColor * uCloudShadow * uExposure;
  return vec3(0.17, 0.165, 0.09) * (0.35 * skyIrradiance(vec3(0.0, 1.0, 0.0)) + sun * (0.19 * length(uKeyDir.xz) + 0.25 * max(uKeyDir.y, 0.0))) * (1.0 - open) / PI;
}
/**
 * Street lamps, light from the streets around, warm frontage; and in w how much of the sky reaches a point `h` above the
 * foot of a tree `H` high. The map knows the ground, which the tree itself keeps in the shade. For its crown it counts how
 * open the country around is, and the higher it stands the less.
 */
vec4 cityLight(vec2 xz, float h, float H) {
  vec3 lm = lightMapAt(xz);
  vec4 around = lightAround(xz);
  float on = powerAt(xz) * uExposure / PI, lamps = around.r * 3.3333 + around.g * 8.3333 + around.b * lightSodium * 3.3333;
  return vec4(lm.r * uLampLevel * on, lamps * uLampLevel * 0.34 * on, lm.g * uWarmLevel * on, skyViewAt(mix(lm.b, max(lm.b, around.a), smoothstep(0.1, 0.45, h / H)), h));
}
