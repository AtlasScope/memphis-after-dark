// Where a vertex of the Colossus sites is. Shared by the picture and the shadow maps.
//   INSTANCED  one machine drawn many times
//   PHASES n   a site in one mesh: the upper byte of aPos.w names the phase each part belongs to, uStand how much of it stands
//   FLEET      all machines of a site in one mesh of plain models: aUnit names the machine, tShown says what is drawn of it here.
//              Red: the plain model shows. Green: it throws the shadow. aPos.w is the height above the foot of the machine
in vec4 aPos;   // quantised position, phase * 256
in vec4 aNrm;
in vec4 aGlow;  // luminance code, program, occlusion, height of the ground under this part
uniform vec4 uQuant; // origin xyz, metres per step
uniform float uGround;
#ifdef INSTANCED
in vec4 iPlace; // position, heading (radians clockwise from north)
in vec4 iPose;  // step, swing, scale, unused
#endif
#ifdef PHASES
uniform float uStand[PHASES];
#endif
#ifdef FLEET
in float aUnit;
uniform highp sampler2D tShown;
#endif

vec3 turned(vec3 p, float a) { float c = cos(a), s = sin(a); return vec3(p.x * c - p.z * s, p.y, p.x * s + p.z * c); }

/** World position; n is the normal, up the height above the ground, gone is above zero for what is not there. */
vec3 placed(out vec3 n, out float up, out float gone) {
  vec3 p = aPos.xyz * uQuant.w + uQuant.xyz;
  n = vec3(aNrm.x, 1.0 - abs(aNrm.x) - abs(aNrm.y), aNrm.y);
  float t = max(-n.y, 0.0);
  n.x += n.x >= 0.0 ? -t : t;
  n.z += n.z >= 0.0 ? -t : t;
  n = normalize(n);
  gone = 0.0;
#ifdef INSTANCED
  // People: programs 101 to 104 are the left and the right leg, then the arms. iPose.x is how far the step has come, iPose.y how
  // far it swings.
  int limb = int(aGlow.y + 0.5) - 100;
  if (limb > 0 && iPose.y > 0.0) {
    float root = limb < 3 ? 0.92 : 1.42, a = iPose.y * sin(iPose.x) * (limb == 1 || limb == 4 ? 1.0 : -0.8);
    float c = cos(a), s = sin(a), y = p.y - root;
    p.yz = vec2(root + y * c - p.z * s, y * s + p.z * c);
    n.yz = vec2(n.y * c - n.z * s, n.y * s + n.z * c);
  }
  p = turned(p * iPose.z, iPlace.w);
  n = turned(n, iPlace.w);
  up = p.y;
  return p + iPlace.xyz;
#else
  vec3 w = (modelMatrix * vec4(p, 1.0)).xyz;
  up = w.y - (aGlow.w > 0.5 ? aGlow.w * 0.5 - 32.5 : uGround);
#ifdef FLEET
  int k = int(aUnit + 0.5);
  vec4 shown = texelFetch(tShown, ivec2(k & 63, k >> 6), 0);
#ifdef CASTING
  gone = shown.g > 0.5 ? 0.0 : 1.0;
  w -= n * 0.12; // the finer models near the camera must not lie inside the shadow of this one
#else
  gone = shown.r > 0.5 ? 0.0 : 1.0;
#endif
  up = aPos.w;
#endif
#ifdef PHASES
  // What is being built rises out of the ground, what is taken away sinks into it.
  float stands = uStand[int(aPos.w + 0.5) >> 8];
  float missing = 1.0 - stands;
  w.y -= missing * missing * 34.0;
  if (stands <= 0.0) gone = 1.0;
#endif
  return w;
#endif
}
