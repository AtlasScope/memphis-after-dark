// Straight members of towers, poles and yards, one instance a bar.
//
// SOLID draws those a couple of pixels wide and more with their real sides and depth. The other version draws everything
// thinner as a ribbon with a soft edge, which pales instead of getting narrower than a pixel.
#include <mad_common>
#include <mad_vertex>
#include <wire_table>
uniform float uPixel;
uniform vec4 uSteps; // metres: small parts end, single members end, whole street poles end, whole towers end
uniform float uStreet; // number of the first street pole
in uint aBar;        // support, and in the lowest 15 bits the bar, counted within its kind
out vec3 vWorld;
out vec4 vPlace;     // THIN: pixels from the middle line, half the width in pixels, metres along, metres of one pixel. SOLID: turn round the bar or number of the side, metres along it, radius, place across a side or, on angle steel, how open the spot is to the sky
out float vUp;       // metres above the foot
flat out vec3 vAxis;
flat out vec4 vLook; // material, solidity, tone of the support, seed
#ifdef SOLID
out vec3 vNormal;
#endif

const float ENOUGH = 2.2; // pixels across from which a bar shows its sides

#ifdef SOLID
// Section of angle steel in half widths: two flanges that meet in the heel at (1, 1)
const vec2 ANGLE[7] = vec2[7](vec2(1.0, 1.0), vec2(-1.0, 1.0), vec2(-1.0, 0.83), vec2(0.83, 0.83), vec2(0.83, -1.0), vec2(1.0, -1.0), vec2(1.0, 1.0));
/** Corner i of the section of a bar: 0 round with eight, 1 square with four, 2 angle steel with six. */
vec2 section(int shape, int i) {
  if (shape == 2) return ANGLE[min(i, 6)];
  float a = shape == 1 ? (float(min(i, 4)) + 0.5) * PI * 0.5 : (float(i) + 0.5) * PI * 0.25;
  return vec2(cos(a), sin(a)) * (shape == 1 ? 1.41421 : 1.0);
}
#endif

void main() {
  int id = int(aBar >> 15);
  Support s = supportOf(id);
  int n = barOf(aBar, s);
  vec4 A = texelFetch(tBar, spot(n), 0), B = texelFetch(tBar, spot(n + 1), 0), C = texelFetch(tBar, spot(n + 2), 0);
  int look = int(C.x + 0.5), stuff = look & 15, level = int(C.z + 0.5);
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  if (stuff == HANGER && s.pull) return;
  vec3 a = placed(A.xyz, s), b = placed(B.xyz, s), mid = 0.5 * (a + b);
  float away = distance(uCam, mid), far = distance(uCam, s.at);
  bool street = float(id) >= uStreet;
  float end = street ? uSteps.z : uSteps.w, single = street ? 0.55 * uSteps.z : uSteps.y;
  // Small parts go first, then single members give way to whole faces of the tower, then the tower goes
  float fade = level == 4 ? 1.0 - smoothstep(0.42 * end, 0.5 * end, far)
    : level == 2 ? 1.0 - smoothstep(0.8 * uSteps.x, uSteps.x, far)
    : level == 3 ? smoothstep(0.86 * single, single, far) * (1.0 - smoothstep(0.85 * end, end, far))
    : 1.0 - smoothstep(0.86 * single, single, far);
  if (fade <= 0.004) return;
  float girth = max(A.w, B.w);
  // A lattice beam shows its four faces while its own bars are more than a pixel wide; a fence never has sides
  float member = stuff == LACE ? 0.075 : stuff == MESH ? 0.0 : girth;
  // Insulators stay ribbons, which can follow the outline of every disc
  bool solid = level != 3 && stuff != STRING && stuff != HANGER && 2.0 * member > ENOUGH * max(away - 0.5 * distance(a, b), 0.4) * uPixel;
#ifdef SOLID
  if (!solid) return;
#else
  if (solid) return;
#endif
  vec3 axis = normalize(b - a);
  float t = position.x, r = mix(A.w, B.w, t) * (stuff == WOOD && street ? s.girth : 1.0);
  vec3 p = mix(a, b, t);
  vAxis = axis;
  // The share of steel in what stands for many bars gains as much as single thin bars do, see plainer() in wire_light
  float dense = C.y < 0.95 ? 1.0 - pow(max(1.0 - C.y, 0.0), clamp(uPixel / 0.00033, 1.0, 3.2)) : C.y;
  vLook = vec4(float(look), dense * fade, s.tone, fract(float(id) * 0.61803 + float(n) * 0.137));
#ifdef SOLID
  vec3 ref = abs(axis.y) > 0.94 ? turned(vec3(cos(C.w), 0.0, sin(C.w)), s.heading) : vec3(0.0, 1.0, 0.0);
  vec3 u = normalize(cross(axis, ref)), w = cross(u, axis);
  int shape = (look & SQUARE) == 0 ? 0 : stuff <= RUST ? 2 : 1;
  if (shape == 2) {
    // The heel points away from the middle of the tower, so that legs close its corners and braces lie flat in its faces
    vec3 o = vec3(mid.x - s.at.x, 0.0, mid.z - s.at.z);
    if (dot(u, o) < 0.0) u = -u;
    if (dot(w, o) < 0.0) w = -w;
  }
  // Every side has its own corners, so that flat ones are lit flat. part: first and second edge of a side, rim and middle of an end
  int side = int(position.y + 0.5), part = int(position.z + 0.5), i = side + (part == 1 ? 1 : 0);
  vec2 q = part == 3 ? (shape == 2 ? ANGLE[3] : vec2(0.0)) : section(shape, i), n2 = q;
  if (shape > 0) {
    vec2 d = section(shape, side + 1) - section(shape, side);
    n2 = vec2(d.y, -d.x) / max(length(d), 1e-3);
  }
  p += (u * q.x + w * q.y) * r;
  vNormal = part > 1 ? axis * (t * 2.0 - 1.0) : u * n2.x + w * n2.y;
  vPlace = vec4(stuff == LACE ? float(side) : (float(i) + 0.5) * PI * (shape == 0 ? 0.25 : 0.5), t * distance(a, b), r, part == 1 ? 1.0 : -1.0);
  if (shape == 2) vPlace.w = part < 2 && i == 3 ? 0.45 : 1.0;
#else
  vec3 toCam = uCam - p;
  float dist = max(length(toCam), 0.05), px = dist * uPixel;
  vec3 side = cross(axis, toCam / dist);
  side /= max(length(side), 1e-3);
  // Half the width a square bar and an angle show on average, seen from all around
  if ((look & SQUARE) != 0 && stuff != LACE) r *= stuff <= RUST ? 1.09 : 1.25;
  if (stuff == MESH) side = vec3(0.0, 1.0, 0.0);
  float hp = r / px;
  p += side * position.y * (hp + 1.0) * px;
  vPlace = vec4(position.y * (hp + 1.0), hp, t * distance(a, b), px);
#endif
  vWorld = p;
  vUp = p.y - s.at.y;
  gl_Position = toClip(p);
}
