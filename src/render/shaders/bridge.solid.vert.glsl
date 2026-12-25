// Decks, piers, plates and roofs. The tram cars use it too, placed by `iCar`.
#include <mad_common>
#include <mad_vertex>
in vec4 aNormal; // octahedral normal, place between lower and upper chord (x 127, 0 outside the shows), open sky
in vec4 aLook;   // material and channel, paint or lane layout, lamp light, height above ground in quarter metres
in vec4 aUv;
#ifdef CAR
in vec4 iCar;    // place, radians clockwise from north
#endif
uniform float uSmall; // metres up to which gusset plates are drawn
out vec3 vWorld;
out vec3 vNormal;
out vec4 vUv;
out vec4 vLight;      // klx from the lamps, height above ground, height in the light show, open sky
flat out ivec2 fMat;  // material, paint
flat out float vBelong;
void main() {
  vec3 p = position;
  vec3 n = vec3(aNormal.x, 1.0 - abs(aNormal.x) - abs(aNormal.y), aNormal.y);
  float t = max(-n.y, 0.0);
  n.x += n.x >= 0.0 ? -t : t;
  n.z += n.z >= 0.0 ? -t : t;
  n = normalize(n);
#ifdef CAR
  float c = cos(iCar.w), s = sin(iCar.w);
  p = vec3(p.x * c - p.z * s, p.y, p.x * s + p.z * c) + iCar.xyz;
  n = vec3(n.x * c - n.z * s, n.y, n.x * s + n.z * c);
#endif
  int m = int(aLook.x + 0.5);
  fMat = ivec2(m & 15, int(aLook.y + 0.5));
  vBelong = belongsTo(m >> 4);
  float l = aLook.z / 255.0;
  vLight = vec4(l * l * 0.06, aLook.w * 0.25, aNormal.z * 127.0, aNormal.w);
  vUv = aUv / 32.0;
  vWorld = p;
  vNormal = n;
  gl_Position = toClip(p);
  // Where a road lies on the ground, the terrain below it is coarser than a hand's breadth from afar: draw it nearer.
  float low = 1.0 - clamp((aLook.w - 4.0) / 8.0, 0.0, 1.0);
  if (low > 0.0 && (fMat.x == 2 || fMat.x == 3)) {
    vec3 view = p - uCam;
    float d = length(view);
    vec4 q = toClip(p - view / max(d, 0.01) * min(0.05 + 0.004 * d, 0.3 * d) * low);
    gl_Position.z = q.z * clamp(gl_Position.w / q.w, 0.5, 2.0);
  }
}
