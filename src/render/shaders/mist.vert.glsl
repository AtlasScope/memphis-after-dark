// Mist on the river: a stack of level sheets round the viewer, and for an eye that stands in it upright shells as well, which
// see to the lines of sight that never cross a sheet. The light is worked out at the corners, which will do for something
// without edges; the grid of a sheet is fine near the eye, where directions change quickly.
#include <mad_lightmap>
#include <mad_vertex>
uniform vec4 uSheets;   // how many there are, how many of them lie below the eye, height of the mist, metres from the eye to its edge
uniform vec4 uShells;   // how many, radius of the first, how much wider each next one is, how far the eye is in the mist, 0 to 1
uniform vec3 uRiver;    // height of the water at the viewer, and what it rises towards east and south
uniform vec3 uKeyDir, uKeyColor;
uniform vec3 uSpans[6]; // light of the M Bridge from Arkansas to Memphis, klx
uniform vec4 uBridge;   // its ends: x of both, z, and the width of what it lights
out vec3 vAt;
out vec3 vLight;        // of sky and lamps, exposed
out vec3 vSun;          // and of the sun or the moon
out float vAbove;       // metres above the water
flat out vec2 vPart;    // metres of mist it stands for, upwards for a sheet and outwards for a shell; 1 for a shell

/** Small drops throw light forwards: against a low sun or the moon the mist shines. What bounces about in it goes everywhere. */
float phase(float c) { return 0.6 * 0.4816 / (4.0 * PI * pow(max(1.5184 - 1.44 * c, 1e-3), 1.5)) + 0.028; }

void main() {
  int many = int(uSheets.x + 0.5), below = int(uSheets.y + 0.5), i = gl_InstanceID;
  vec2 off;
  if (i < many) {
    // Those below the eye from the water up, those above it from the top down: what is nearer comes later
    float k = float(i < below ? i : many - 1 - (i - below)), n = uSheets.x;
    vAbove = pow((k + 0.5) / n, 1.3) * uSheets.z;
    vPart = vec2((pow((k + 1.0) / n, 1.3) - pow(k / n, 1.3)) * uSheets.z, 0.0);
    off = sign(position.xy) * pow(abs(position.xy), vec2(2.4)) * uSheets.w;
  } else {
    float r = uShells.y * pow(uShells.z, uShells.x - 1.0 - float(i - many)), a = position.x * PI;
    vAbove = (0.5 + 0.5 * position.y) * uSheets.z;
    vPart = vec2(r * (sqrt(uShells.z) - 1.0 / sqrt(uShells.z)), 1.0);
    off = vec2(sin(a), cos(a)) * r;
  }
  vec3 w = vec3(uCam.x + off.x, uRiver.x + dot(uRiver.yz, off) + vAbove, uCam.z + off.y);

  vec3 dir = normalize(w - uCam), hd = normalize(vec3(dir.x, max(dir.y, 0.015), dir.z));
  vec3 glow = (cityGlowAt(w.xz) + 0.05 * lampLight(lightAround(w.xz)) * powerAt(w.xz)) * uExposure;
  vec3 c = fogColour(skyRadiance(hd) * uExposure * uFog.z, glow);
  float t = clamp((w.x - uBridge.x) / (uBridge.y - uBridge.x), 0.0, 1.0) * 5.0, across = (w.z - uBridge.z) / uBridge.w, beyond = max(max(uBridge.x - w.x, w.x - uBridge.y), 0.0) / uBridge.w;
  int s = min(int(t), 4);
  c += mix(uSpans[s], uSpans[s + 1], t - float(s)) * uExposure / (1.0 + across * across + beyond * beyond);
  vLight = applyAtmosphere(c, w);
  vSun = applyAtmosphere(c + uKeyColor * cloudShadeAt(w.xz) * uExposure * phase(dot(dir, uKeyDir)), w) - vLight;
  vAt = w;
  gl_Position = toClip(w);
}
