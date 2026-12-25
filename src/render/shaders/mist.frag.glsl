// How thick one sheet of the mist is at a place: banks that drift with the wind, torn towards the top, thin out over the
// shallows and end where the ground comes up through them.
#include <mad_common>
uniform float uPixel;
#include <mad_shore>
uniform mat4 projectionMatrix;
uniform sampler2D tBanks;  // R broad banks, G billows, B wisps; repeats. A: an even scatter of numbers, no two alike side by side
uniform vec4 uMist;        // extinction in its thickest parts, 1/m; how much there is, 0 to 1; metres from the eye to its edge; its height
uniform vec4 uShells;
uniform vec2 uBlown[3];    // how far each of the three patterns has drifted, in turns of the texture
uniform vec2 uAlong;       // the way the wind blows: billows and wisps are drawn out along it
uniform vec3 uKeyDir;
uniform vec3 uSpans[6];    // light of the M Bridge from Arkansas to Memphis, kcd/m2 of thick mist right below
uniform vec4 uBridge;      // its ends: x of both, z, and how far the light reaches
in vec3 vAt;
in vec3 vLight;
in vec3 vSun;
in float vAbove;
in float vThrough;
flat in vec2 vPart;
out vec4 color;

/** The first layer of the shore map as it is. */
float landAt(vec2 en) { return textureLod(tShore, vec3(clamp((en - uShore.xy) * uShore.z + 0.5, 0.0, 1.0), 0.0), 0.0).r * 25.0 - 8.0; }

vec2 drawnOut(vec2 p) { return vec2(dot(p, uAlong) * 0.55, dot(p, vec2(-uAlong.y, uAlong.x))); }
vec3 spanLight(vec2 xz) {
  float t = clamp((xz.x - uBridge.x) / (uBridge.y - uBridge.x), 0.0, 1.0) * 5.0, across = (xz.y - uBridge.z) / uBridge.w, beyond = max(max(uBridge.x - xz.x, xz.x - uBridge.y), 0.0) / uBridge.w;
  int s = min(int(t), 4);
  return mix(uSpans[s], uSpans[s + 1], t - float(s)) / (1.0 + across * across + beyond * beyond);
}

void main() {
  // Every pixel looks at a slightly different depth of what the sheet stands for, so that a pier fades into the mist
  // evenly instead of in steps
  float j = texelFetch(tBanks, ivec2(gl_FragCoord.xy) & 127, 0).a - 0.5;
  vec3 to = vAt - uCam;
  bool upright = vPart.y > 0.5;
  float t = upright ? pow(uShells.z, j) : 1.0 + j * vPart.x / (abs(to.y) > 1e-3 ? to.y : 1e-3);
  if (t < 0.01) discard;
  float endless = projectionMatrix[2][2] > -0.5 ? -projectionMatrix[2][2] : 0.5 - 0.5 * projectionMatrix[2][2]; // depth at infinity
  gl_FragDepth = endless + (gl_FragCoord.z - endless) / t;

  // A third of that is enough to blend the patterns of neighboring shells, and leaves less grain
  float s = upright ? 1.0 + 0.33 * (t - 1.0) : 1.0;
  vec3 at = uCam + to * s;
  float above = vAbove + to.y * (s - 1.0), away = length(at.xz - uCam.xz) / uMist.z;
  vec2 en = vec2(at.x, -at.z);
  float clear = uWaterLevel + above - arrivalAt(en);
  if (clear <= 0.0 || above <= 0.0 || away >= 1.0) discard;

  // The harbor lies out of the wind and keeps more of it
  float sheltered = smoothstep(uWaterLevel + 1.0, uWaterLevel + 7.0, min(landAt(en + vec2(170.0, 0.0)), landAt(en - vec2(170.0, 0.0))));
  float broad = texture(tBanks, at.xz / 1130.0 - uBlown[0]).r;
  vec2 q = drawnOut(at.xz) / 190.0 - uBlown[1] + 0.02 * above * vec2(0.3, 0.2);
  float billow = texture(tBanks, q).g;
  float wisp = texture(tBanks, drawnOut(at.xz) / 53.0 - uBlown[2] + 0.03 * above * vec2(0.6, -0.4)).b;
  float roof = 0.34 + 1.0 * broad + 0.22 * sheltered, r = above / (uMist.w * roof);
  float field = 0.36 * broad + 0.38 * billow + 0.26 * wisp + 0.05 * sheltered + 0.42 * (uMist.y - 0.75);
  float dens = saturate((field - mix(0.31, 0.6, min(r, 1.2))) * 2.3) * (1.0 - smoothstep(0.7, 1.15, r));

  vec3 dir = normalize(to);
  float level = uShells.w * (1.0 - smoothstep(0.015, 0.085, abs(dir.y)));
  float path = upright ? level * vPart.x / length(dir.xz) : (1.0 - level) * vPart.x / max(abs(dir.y), 0.003);
  float a = (1.0 - exp(-uMist.x * dens * path * smoothstep(0.0, 1.8, clear))) * (1.0 - smoothstep(0.72, 1.0, away));
  if (a < 0.002) discard;
  // The low sun comes in through the top, and from the side where a bank faces it
  float flank = length(uKeyDir.xz), facing = (billow - texture(tBanks, q + drawnOut(uKeyDir.xz) * 0.12).g) * flank;
  float reach = exp(-0.012 * uMist.w * max(roof - above / uMist.w, 0.0) / max(uKeyDir.y, 0.06)) * clamp(1.0 + 2.6 * facing, 0.25, 1.9);
  vec3 c = vLight * (0.86 + 0.2 * dens + 0.12 * facing) + vSun * reach + spanLight(at.xz) * uExposure * vThrough;
  color = vec4(c * a, a);
}
