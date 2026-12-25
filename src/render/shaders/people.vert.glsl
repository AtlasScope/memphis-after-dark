// People, dogs, and what they carry, from textures alone: corners of triangles in chunks of 64, a list that says which chunk
// belongs to whom, and a table with the bones of every frame of every loop.
//
// Five texels for each person, written by src/world/people/Stage.ts:
//   0  east, up, south; heading (radians clockwise from north)
//   1  rows of the table: lower and upper half now, lower and upper half of the loop before
//   2  how far the new loop has taken over; size; how heavy (0 usual, 1 heavy); how visible
//   3  colours: skin + 256 hair + 65536 top; bottom + 256 shoes + 65536 extra; under + 256 bag + 65536 pattern; marks (below)
//   4  lean to the right, lean ahead, height above the ground, number of the person
// Marks: skeleton (0 to 3) + 4 mirrored + 8 beard + 16 hair is paint + 32 glowing screen + 64 how hair grows (0 to 7) + 512 mask of cloth (0 to 7)
#ifndef DEPTH_ONLY
#include <mad_lightmap>
#endif
#include <mad_vertex>
uniform highp usampler2D tMesh, tList;
uniform highp sampler2D tPeople, tBones, tColours;
uniform float uWide; // person at least this many pixels wide
uniform float uPixel;
#ifdef DEPTH_ONLY
uniform vec3 uCam;
#else
out vec3 vWorld;
out vec3 vNormal;
out vec3 vRest;             // where the point lies in the rest pose, for faces, sleeves and patterns
out vec3 vShade;            // paint, how open, height above the ground
flat out ivec4 vWhat;       // zone, marks, pattern, number
flat out vec4 vTone;        // colour of the zone and its roughness
flat out vec4 vSecond;      // hair for skin, a second colour for cloth; how visible
#endif

const float ROWS = 2048.0;

vec3 turn(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }

void frameAt(float row, int slot, out vec4 q, out vec3 t) {
  vec2 size = vec2(textureSize(tBones, 0));
  float column = floor(row / ROWS), x = column * 24.0 + float(slot) * 2.0 + 0.5, y = (row - column * ROWS + 0.5) / size.y;
  q = textureLod(tBones, vec2(x / size.x, y), 0.0);
  t = textureLod(tBones, vec2((x + 1.0) / size.x, y), 0.0).xyz;
}

/** Turn and move of a bone, between two loops while one takes over from the other. */
void boneAt(vec2 rows, float mixed, int slot, out vec4 q, out vec3 t) {
  frameAt(rows.x, slot, q, t);
  if (mixed < 1.0) {
    vec4 p; vec3 s;
    frameAt(rows.y, slot, p, s);
    if (dot(p, q) < 0.0) p = -p;
    q = mix(p, q, mixed);
    t = mix(s, t, mixed);
  }
  q = normalize(q);
}

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  uint entry = texelFetch(tList, ivec2(gl_InstanceID & 255, gl_InstanceID >> 8), 0).r;
  int slot = int(entry & 65535u), chunk = int(entry >> 16);
  ivec2 row = ivec2((slot & 255) * 5, slot >> 8);
  vec4 place = texelFetch(tPeople, row, 0), rows = texelFetch(tPeople, row + ivec2(1, 0), 0), body = texelFetch(tPeople, row + ivec2(2, 0), 0);
  vec4 dress = texelFetch(tPeople, row + ivec2(3, 0), 0), stance = texelFetch(tPeople, row + ivec2(4, 0), 0);
  int marks = int(dress.w + 0.5);
  float side = (marks & 4) != 0 ? -1.0 : 1.0;
  int corner = gl_VertexID, k = corner % 3;
  if (side < 0.0 && k > 0) corner += 3 - 2 * k; // a mirrored triangle turns the other way round
  corner += chunk * 192;
  uvec4 c = texelFetch(tMesh, ivec2(corner & 2047, corner >> 11), 0);
  if (c == uvec4(0u)) return;
  vec3 p = vec3(ivec3(int(c.x) << 16 >> 16, int(c.x) >> 16, int(c.y) << 16 >> 16)) * 1e-4;
  vec3 heavy = vec3(ivec3(int(c.z) << 24 >> 24, int(c.z) << 16 >> 24, int(c.z) << 8 >> 24)) / 800.0;
  float share = float(c.z >> 24) / 63.0;
  int one = int(c.w & 31u), two = int((c.w >> 5) & 31u), zone = int((c.w >> 10) & 15u);
  float metre = 1.0 / max(uPixel * distance(uCam, place.xyz), 1e-6);
  // Far away a figure is drawn wider rather than thinner than a pixel
  float wide = max(1.0, uWide / (metre * 0.42));

  p += heavy * body.z;
  // The outside of a thing far away counts more than its rest pose
#ifndef DEPTH_ONLY
  vec2 oct = vec2(ivec2(int(c.y) << 8 >> 24, int(c.y) >> 24)) / 127.0;
  vec3 n = vec3(oct, 1.0 - abs(oct.x) - abs(oct.y));
  if (n.z < 0.0) n.xy = (1.0 - abs(n.yx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0);
  n = normalize(n);
  vec3 bent = vec3(0.0);
#endif
  vec3 at = vec3(0.0);
  vec4 q, trunk; vec3 t, waist;
  bool upper = one > 11 || two > 11;
  if (upper) boneAt(rows.xz, body.x, 9, trunk, waist);
  for (int i = 0; i < 2; i++) {
    int bone = i == 0 ? one : two;
    float w = i == 0 ? share : 1.0 - share;
    if (w <= 0.0) break;
    bool high = bone > 11;
    boneAt(high ? rows.yw : rows.xz, body.x, high ? bone - 12 : bone, q, t);
    vec3 a = turn(q, p) + t;
    if (high) a = turn(trunk, a) + waist;
    at += a * w;
#ifndef DEPTH_ONLY
    vec3 m = turn(q, n);
    if (high) m = turn(trunk, m);
    bent += m * w;
#endif
  }
  at *= body.y;
  at.xz *= wide;
  at.x *= side;
  at.y += stance.z;
  // Lean of a rider in a bend, and of somebody who walks uphill
  float cr = cos(stance.x), sr = sin(stance.x), cp = cos(stance.y), sp = sin(stance.y), ch = cos(place.w), sh = sin(place.w);
  at = vec3(at.x * cr + at.y * sr, at.y * cr - at.x * sr, at.z);
  at = vec3(at.x, at.y * cp + at.z * sp, at.z * cp - at.y * sp);
  at = vec3(at.x * ch - at.z * sh, at.y, at.x * sh + at.z * ch);
  vec3 world = place.xyz + at;
  gl_Position = toClip(world);
#ifndef DEPTH_ONLY
  bent.x *= side;
  bent = vec3(bent.x * cr + bent.y * sr, bent.y * cr - bent.x * sr, bent.z);
  bent = vec3(bent.x, bent.y * cp + bent.z * sp, bent.z * cp - bent.y * sp);
  vNormal = vec3(bent.x * ch - bent.z * sh, bent.y, bent.x * sh + bent.z * ch);
  vWorld = world;
  vRest = p;
  vShade = vec3(float((c.w >> 14) & 63u) / 63.0, float((c.w >> 20) & 63u) / 63.0, at.y + stance.z);
  ivec3 a = ivec3(dress.x, dress.y, dress.z);
  int skin = a.x & 255, hair = (a.x >> 8) & 255, top = a.x >> 16, bottom = a.y & 255, shoes = (a.y >> 8) & 255, extra = a.y >> 16, under = a.z & 255, bag = (a.z >> 8) & 255;
  int tone = zone == 0 ? skin : zone == 1 ? hair : zone == 2 ? top : zone == 3 ? under : zone == 4 ? bottom : zone == 5 ? shoes : zone == 6 ? shoes : zone == 7 ? extra : zone == 8 ? bag : skin;
  vTone = texelFetch(tColours, ivec2(tone, 0), 0);
  vSecond = vec4(texelFetch(tColours, ivec2(zone == 0 || zone == 10 ? hair : under, 0), 0).rgb, body.w);
  vWhat = ivec4(zone, marks, a.z >> 16, int(stance.w));
#endif
}
