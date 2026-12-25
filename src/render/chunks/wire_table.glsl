#ifndef WIRE_TABLE
#define WIRE_TABLE
// Everything that holds up a wire, as pipeline/grid.py lays it out: the supports, the bars each kind of support is made
// of, and the places where its wires are held. One table each, read by number in the vertex shader.
uniform highp sampler2D tSupport; // two texels each: east, foot, south, heading; height, kind * 2 + pull, girth, tone
uniform highp sampler2D tKind;    // height as drawn, height of the waist, half width at the foot and at the waist; second row: first bar
uniform highp sampler2D tBar;     // three texels each: end, radius; other end, radius; material, solidity, level, turn of the sides
uniform highp sampler2D tHold;    // a row per kind: across the line, up, along it; length of the insulator string
const int STEEL = 0, RUST = 1, WOOD = 2, STRING = 3, POLE = 4, CONCRETE = 5, TIN = 6, BUS = 7, HANGER = 8, MESH = 9, LACE = 10, SQUARE = 16;
const int WIDE = 1024;

struct Support {
  vec3 at;
  float heading, height, girth, tone; // girth: how much thicker its shaft is than usual
  int kind;
  bool pull; // the line ends or bends here, so the insulators lie in the line instead of hanging
};

ivec2 spot(int i) { return ivec2(i % WIDE, i / WIDE); }

Support supportOf(int id) {
  vec4 a = texelFetch(tSupport, spot(id * 2), 0), b = texelFetch(tSupport, spot(id * 2 + 1), 0);
  int k = int(b.y + 0.5);
  return Support(a.xyz, a.w, b.x, b.z, b.w, k >> 1, (k & 1) == 1);
}

/** First texel of a bar, whose number counts from the first bar of its kind. */
int barOf(uint id, Support s) { return (int(texelFetch(tKind, ivec2(s.kind, 1), 0).x) + int(id & 32767u)) * 3; }

/** From the frame of a support to the world: x across the line to the right, y up, z along it. */
vec3 turned(vec3 p, float heading) {
  float c = cos(heading), s = sin(heading);
  return vec3(p.x * c + p.z * s, p.y, p.x * s - p.z * c);
}

/** Tall towers are short ones on longer legs: only what lies below the waist stretches, with the same slope. */
vec3 placed(vec3 p, Support s) {
  vec4 k = texelFetch(tKind, ivec2(s.kind, 0), 0);
  float more = s.height - k.x;
  if (k.y > 0.0 && p.y < k.y) {
    float f = 1.0 - p.y / k.y, grow = 1.0 + more / k.y;
    p.xz *= mix(k.w, k.w + (k.z - k.w) * grow, f) / mix(k.w, k.z, f);
    p.y = p.y <= 0.0 ? -0.7 : p.y * grow; // legs go into the ground, which is never quite level
  } else p.y += more;
  return s.at + turned(p, s.heading);
}

/** Where wire number i leaves a support. */
vec3 heldAt(Support s, int i, out float len) {
  vec4 h = texelFetch(tHold, ivec2(i, s.kind), 0);
  len = h.w;
  vec3 p = h.xyz;
  if (!s.pull) { p.y -= h.w; len = 0.0; }
  return placed(p, s);
}
#endif
