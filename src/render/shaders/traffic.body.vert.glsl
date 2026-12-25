// One corner of one vehicle. A list says which vehicle and which chunk of its triangles, two textures hold the shapes and
// where everybody is, so that a single call draws all cars, trucks and buses of a picture (src/world/traffic/Bodies.ts).
#include <mad_vertex>
uniform highp usampler2D tMesh, tList;
uniform highp sampler2D tCars, tStill, tKinds; // on the move, parked, measures of the models
uniform float uStep; // metres for one step of a position
out vec3 vWorld;
#ifndef DEPTH_ONLY
uniform vec3 uCam;
out vec3 vNormal;
out vec4 vColor;       // sRGB, openness
out vec3 vLocal;       // place on the vehicle, nose towards -z
out float vShine;      // luminance of a lamp, kcd/m2
flat out ivec4 vWhat;  // material, program, part, state
flat out vec4 vCar;    // paint (linear), seed
flat out vec4 vEye;    // the camera in the frame of the vehicle, how much of it is shown
flat out vec4 vRoom;   // front, back, sill and ceiling of the cabin
flat out vec4 vMore;   // half width of the cabin, light on the rear, number on the sign, model
flat out float vSpeed; // metres a second
#endif

vec2 turned(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(p.x * c - p.y * s, p.x * s + p.y * c); }

void main() {
  uint pick = texelFetch(tList, ivec2(gl_InstanceID & 255, gl_InstanceID >> 8), 0).r;
  int slot = int(pick & 32767u), corner = int(pick >> 16) * 192 + gl_VertexID;
  uvec4 q = texelFetch(tMesh, ivec2(corner & 2047, corner >> 11), 0);
  ivec2 row = ivec2((slot & 255) * 5, slot >> 8);
  bool still = (pick & 32768u) != 0u;
  if (still) row.x = (slot & 255) * 3;
#define CAR(i) (still ? texelFetch(tStill, row + ivec2(i, 0), 0) : texelFetch(tCars, row + ivec2(i, 0), 0))
  vec4 place = CAR(0), pose = CAR(1), look = CAR(2);
  vec4 more = still ? vec4(0.0) : texelFetch(tCars, row + ivec2(3, 0), 0);
  int code = int(look.y + 0.5), kind = code & 31;
#define KIND(i) texelFetch(tKinds, ivec2(i, kind), 0)

  vec3 p = (vec3(q.x & 65535u, q.x >> 16, q.y & 65535u) - 32768.0) * uStep;
  int part = int((q.y >> 16) & 255u);
  vec3 rest = p;
#ifndef DEPTH_ONLY
  vec2 o = (vec2(q.z & 255u, (q.z >> 8) & 255u) - 128.0) / 127.0;
  vec3 n = vec3(o.x, 1.0 - abs(o.x) - abs(o.y), o.y);
  float t = max(-n.y, 0.0);
  n.x += n.x >= 0.0 ? -t : t;
  n.z += n.z >= 0.0 ? -t : t;
  n = normalize(n);
#else
  vec3 n = vec3(0.0);
#endif

  if (part >= 1 && part <= 8) {
    // A wheel rolls about its axle, and the front ones turn into the bend.
    int axle = (part - 1) >> 1;
    vec4 size = KIND(0), wheel = KIND(1), axles = KIND(2);
    float r = axle == 0 ? wheel.x : wheel.y;
    vec3 hub = vec3((part & 1) == 1 ? -0.5 * size.w : 0.5 * size.w, r, axles[axle]);
    p -= hub;
    float roll = -mod(pose.w, 6.2831853 * r) / r;
    p.yz = turned(p.yz, roll);
    n.yz = turned(n.yz, roll);
    if (axle == 0 && wheel.z > 0.5) { p.xz = turned(p.xz, pose.z); n.xz = turned(n.xz, pose.z); }
    p += hub;
  } else {
    if (part >= 9 && part <= 16) {
      // The legs of a horse at a walk: each swings from the hip, and the knee folds while it comes forward.
      int leg = (part - 9) & 3;
      vec4 hinge = KIND(leg < 2 ? 6 : 7);
      float phase = more.w * 6.2831853 + (leg == 0 ? 0.0 : leg == 1 ? 3.1416 : leg == 2 ? 4.7124 : 1.5708);
      float swing = 0.42 * sin(phase) * more.z, fold = 0.75 * max(cos(phase), 0.0) * more.z;
      if (part >= 13) {
        p.yz = turned(p.yz - hinge.zw, leg < 2 ? fold : -fold * 0.7) + hinge.zw;
        n.yz = turned(n.yz, leg < 2 ? fold : -fold * 0.7);
      }
      p.yz = turned(p.yz - hinge.xy, swing) + hinge.xy;
      n.yz = turned(n.yz, swing);
    }
    // The body dips when it brakes and leans out of a bend, the wheels stay on the road.
    p.yz = turned(p.yz, more.x); n.yz = turned(n.yz, more.x);
    p.xy = turned(p.xy, -more.y); n.xy = turned(n.xy, -more.y);
  }
#ifndef DEPTH_ONLY
  // The dots of a bus sign are counted on the sign, whichever way the body leans
  vLocal = part == 20 ? rest : p;
#endif
  p.xy = turned(p.xy, -pose.y); n.xy = turned(n.xy, -pose.y);
  p.yz = turned(p.yz, pose.x); n.yz = turned(n.yz, pose.x);
  p.xz = turned(p.xz, place.w); n.xz = turned(n.xz, place.w);
  vec3 w = p + place.xyz;
  vWorld = w;
#ifndef DEPTH_ONLY
  vNormal = n;
  uint lum = (q.z >> 16) & 255u;
  vShine = lum > 0u ? pow(10.0, (float(lum) - 1.0) / 254.0 * 6.0 - 5.0) : 0.0;
  vColor = vec4(vec3(q.w & 255u, (q.w >> 8) & 255u, (q.w >> 16) & 255u) / 255.0, 1.0 - float(q.z >> 24) / 255.0);
  vWhat = ivec4(int(q.w >> 24), int(q.y >> 24), part, code >> 5);
  int rgb = int(look.x + 0.5);
  vec3 paint = vec3(rgb & 255, (rgb >> 8) & 255, rgb >> 16) / 255.0;
  vCar = vec4(mix(paint / 12.92, pow((paint + 0.055) / 1.055, vec3(2.4)), step(0.04045, paint)), look.w);
  vec3 e = uCam - place.xyz;
  e.xz = turned(e.xz, -place.w);
  e.yz = turned(e.yz, -pose.x);
  e.xy = turned(e.xy, pose.y);
  // A vehicle that crosses more than its own length while the picture is open is only a shade on the road
  vec4 way = still ? vec4(0.0) : texelFetch(tCars, row + ivec2(4, 0), 0);
  float gone = length(way.xyz), len = KIND(0).x;
  vSpeed = way.w;
  vEye = vec4(e, look.z * len / (len + max(gone - 0.3 * len, 0.0)));
  vRoom = KIND(3);
  vMore = vec4(KIND(4).x, more.z, more.w, float(kind));
#endif
  gl_Position = toClip(w);
}
