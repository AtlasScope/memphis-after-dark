// How thick one sheet of the mist is at a place: banks that drift with the wind, with open water between them and tongues that
// rise out of them, thinner over the shallows, and ending where the ground comes up through them.
#include <mad_common>
uniform float uPixel;
#include <mad_shore>
uniform mat4 projectionMatrix;
uniform sampler2D tBanks;  // R broad banks, G billows, B wisps; repeats. A: an even scatter of numbers, no two alike side by side
uniform vec4 uMist;        // extinction in its thickest parts, 1/m; how much there is, 0 to 1; metres from the eye to its edge; height of its banks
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
  float j = texelFetch(tBanks, ivec2(gl_FragCoord.xy) & 127, 0).a;
  vec3 to = vAt - uCam;
  bool upright = vPart.y > 0.5;
  float half_ = 0.5 * vPart.x / max(abs(to.y), 1e-3), t0 = upright ? inversesqrt(uShells.z) : max(1.0 - half_, 0.02), t1 = upright ? sqrt(uShells.z) : 1.0 + half_;
  float over = 1.0, end = t1;
  if ((t1 - t0) * length(to.xz) > 10.0) {
    // At a grazing angle that reaches far ahead. None of it lies beyond the shore, and the trees there stand behind all of it
    over = 0.0;
    end = t0;
    for (int k = 0; k < 4; k++) {
      float q = mix(t0, t1, (float(k) + j) * 0.25);
      vec3 p = uCam + to * q;
      float c = smoothstep(0.0, 1.8, uWaterLevel + vAbove + to.y * (q - 1.0) - arrivalAt(vec2(p.x, -p.z)));
      over += 0.25 * c;
      if (c > 0.0) end = q;
    }
  } else over = smoothstep(0.0, 1.8, uWaterLevel + vAbove - arrivalAt(vec2(vAt.x, -vAt.z)));
  if (over <= 0.0) discard;
  float t = mix(t0, end, j);
  float endless = projectionMatrix[2][2] > -0.5 ? -projectionMatrix[2][2] : 0.5 - 0.5 * projectionMatrix[2][2]; // depth at infinity
  gl_FragDepth = endless + (gl_FragCoord.z - endless) / t;

  // A third of that is enough to blend the patterns of neighboring shells, and leaves less grain
  float s = upright ? 1.0 + 0.33 * (t - 1.0) : 1.0;
  vec3 at = uCam + to * s;
  float above = vAbove + to.y * (s - 1.0), away = length(at.xz - uCam.xz) / uMist.z;
  vec2 en = vec2(at.x, -at.z);
  if (above <= 0.0 || away >= 1.0) discard;

  // The harbor lies out of the wind and keeps more of it
  float sheltered = smoothstep(uWaterLevel + 1.0, uWaterLevel + 7.0, min(landAt(en + vec2(170.0, 0.0)), landAt(en - vec2(170.0, 0.0))));
  float broad = texture(tBanks, at.xz / 1130.0 - uBlown[0]).r;
  // The broad banks pull the finer patterns out of shape, or one would see from the air that they repeat
  vec2 p = drawnOut(at.xz), q = p / 190.0 - uBlown[1] + broad * vec2(0.42, 0.3) + above * vec2(0.004, 0.002);
  float billow = texture(tBanks, q).g;
  float wisp = texture(tBanks, p / 53.0 - uBlown[2] + above * vec2(0.007, -0.004) + billow * vec2(0.1, -0.1)).b;
  float roof = 0.36 + 0.75 * broad + 0.18 * sheltered, r = above / (uMist.w * roof);
  float field = 0.28 * broad + 0.34 * billow + 0.38 * wisp + 0.05 * sheltered + 0.3 * (uMist.y - 0.75);
  // The higher, the fewer: what is left at the top are tongues. Seen from high above all of it is softer
  float dens = saturate((field - 0.44 - 0.36 * r) * mix(4.0, 2.7, smoothstep(60.0, 400.0, uCam.y - uWaterLevel)));

  vec3 dir = normalize(to);
  float level = uShells.w * (1.0 - smoothstep(0.015, 0.085, abs(dir.y)));
  float path = upright ? level * vPart.x / length(dir.xz) : (1.0 - level) * vPart.x / max(abs(dir.y), 0.003);
  float a = (1.0 - exp(-uMist.x * dens * path * over)) * (1.0 - smoothstep(0.72, 1.0, away));
  if (a < 0.002) discard;
  // The low sun comes in through the top, and from the side where a bank faces it
  float flank = length(uKeyDir.xz), facing = (billow - texture(tBanks, q + drawnOut(uKeyDir.xz) * 0.12).g) * flank;
  float reach = exp(-0.012 * uMist.w * max(roof - above / uMist.w, 0.0) / max(uKeyDir.y, 0.06)) * clamp(1.0 + 2.6 * facing, 0.25, 1.9);
  vec3 c = vLight * (0.8 + 0.14 * dens + 0.14 * min(above / uMist.w, 1.0) + 0.12 * facing) + vSun * reach + spanLight(at.xz) * uExposure * vThrough;
  color = vec4(c * a, a);
}
