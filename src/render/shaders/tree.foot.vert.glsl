// Shade and fallen leaves on the ground under each tree close by: a small patch of sixteen quads that follows the land.
#include <mad_ortho>
in uint aId;
uniform highp sampler2D tLand;     // height of the ground: one texel for 2 m, wrapping round
uniform highp sampler2D tLandWide; // the same with 8 m
uniform float uReach;              // how far from the viewer
uniform vec4 uSeason;              // dormant grass, bare trees, autumn, fresh green
out vec4 vFoot;                    // place against the foot in metres, trunk radius, crown radius
flat out vec4 vShade;              // of the crown, at the trunk, share of ground under leaves, seed
out float vHigh;

float landAt(sampler2D map, vec2 p) {
  ivec2 i = ivec2(floor(p));
  vec2 f = p - vec2(i);
  float a = texelFetch(map, i & 63, 0).r, b = texelFetch(map, (i + ivec2(1, 0)) & 63, 0).r;
  float c = texelFetch(map, (i + ivec2(0, 1)) & 63, 0).r, d = texelFetch(map, (i + 1) & 63, 0).r;
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  Tree t = treeAt(aId);
  float real = distance(uBendCenter, t.foot), fade = 1.0 - smoothstep(uReach * 0.6, uReach, real);
  if (fade <= 0.0) return;
  ivec2 q = ivec2(gl_VertexID >> 2 & 3, gl_VertexID >> 4) + ivec2(gl_VertexID & 1, gl_VertexID >> 1 & 1);
  float R = t.R * 1.2 + 0.6;
  vec2 g = (vec2(q) * 0.5 - 1.0) * R, xz = t.foot.xz + g, off = abs(xz - uBendCenter.xz);
  float y = max(off.x, off.y) < 58.0 ? landAt(tLand, xz * 0.5) : landAt(tLandWide, xz * 0.125);
  vec4 leaf = foliage(t);
  // By lamplight most of the light comes from below the crown.
  float day = mix(1.0, 0.3, saturate(uLampLevel));
  // Paving is swept; leaves stay on grass and bare soil.
  vec2 en = vec2(t.foot.x, -t.foot.z);
  float soil = mix(0.22, 1.0, smoothstep(0.18, 0.45, orthoGrad(en, vec2(1.2, 0.0), vec2(0.0, 1.2)).a));
  vFoot = vec4(g, 0.024 * t.H * sqrt(t.scale.x), R);
  vShade = vec4(mix(0.07, 0.42, leaf.a) * fade * day, 0.5 * fade, max(uSeason.y * 0.95, uSeason.z * 0.6) * fade * soil * (1.0 - uSnow), fract(t.yaw * 5.1 + t.late));
  vHigh = y;
  vec3 w = vec3(xz.x, y + 0.05, xz.y);
  gl_Position = toClip(w + (uCam - w) * min(0.012 + 0.12 / max(real, 1.0), 0.2));
}
