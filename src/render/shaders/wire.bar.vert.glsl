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
in uint aBar;        // support, and in the lowest 15 bits the bar
out vec3 vWorld;
out vec4 vPlace;     // THIN: pixels from the middle line, half the width in pixels, metres along. SOLID: turn round the bar, metres along it, radius, place across a face
out float vUp;       // metres above the foot
flat out vec3 vAxis;
flat out vec4 vLook; // material, solidity, tone of the support, seed
#ifdef SOLID
out vec3 vNormal;
#endif

const float ENOUGH = 2.2; // pixels across from which a bar shows its sides

void main() {
  int id = int(aBar >> 15), n = int(aBar & 32767u) * 3;
  vec4 A = texelFetch(tBar, spot(n), 0), B = texelFetch(tBar, spot(n + 1), 0), C = texelFetch(tBar, spot(n + 2), 0);
  Support s = supportOf(id);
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
  bool solid = level != 3 && 2.0 * member > ENOUGH * max(away - 0.5 * distance(a, b), 0.4) * uPixel;
#ifdef SOLID
  if (!solid) return;
#else
  if (solid) return;
#endif
  vec3 axis = normalize(b - a);
  float t = position.x, r = mix(A.w, B.w, t) * (stuff == WOOD && street ? s.girth : 1.0);
  vec3 p = mix(a, b, t);
  vAxis = axis;
  vLook = vec4(float(look), C.y * fade, s.tone, fract(float(id) * 0.61803 + float(n) * 0.137));
#ifdef SOLID
  vec3 ref = abs(axis.y) > 0.94 ? turned(vec3(0.0, 0.0, 1.0), s.heading) : vec3(0.0, 1.0, 0.0);
  vec3 u = normalize(cross(axis, ref)), w = cross(u, axis);
  bool square = (look & SQUARE) != 0;
  // Eight corners round the bar; a square one uses each of its four twice
  float k = position.y, turn = square ? (floor(k * 0.5) + 0.5) * PI * 0.5 : (k + 0.5) * PI * 0.25;
  vec3 o = u * cos(turn) + w * sin(turn);
  p += o * r * (square ? 1.41421 : 1.0) * (position.z > 0.5 ? 0.0 : 1.0);
  vNormal = position.z > 0.5 ? axis * (t * 2.0 - 1.0) : o;
  vPlace = vec4(turn, t * distance(a, b), r, mod(k, 2.0) < 0.5 ? 1.0 : -1.0);
#else
  vec3 toCam = uCam - p;
  float dist = max(length(toCam), 0.05), px = dist * uPixel;
  vec3 side = cross(axis, toCam / dist);
  side /= max(length(side), 1e-3);
  if ((look & SQUARE) != 0 && stuff != LACE) r *= 1.2;
  if (stuff == MESH) side = vec3(0.0, 1.0, 0.0);
  float hp = r / px;
  p += side * position.y * (hp + 1.0) * px;
  vPlace = vec4(position.y * (hp + 1.0), hp, t * distance(a, b), px);
#endif
  vWorld = p;
  vUp = p.y - s.at.y;
  gl_Position = toClip(p);
}
