// Final image: bloom, white balance, tone curve, grade, grain, dither. Two curves share the work: AgX by night, which lets
// lamps and sunsets glow without turning to paint, and a crisper photographic print by day.
uniform sampler2D tScene;
uniform sampler2D tBloom;
uniform sampler2D tAround;  // the same picture, very blurred: how bright it is around here
uniform float uBloom;
uniform float uGrain;
uniform float uVignette;
uniform float uSeed;
uniform vec3 uWhite;       // per-channel white balance gain
uniform vec4 uLook;        // x contrast, y saturation, z lift (all three AgX), w share of the daylight print
uniform vec2 uTexel;
uniform float uSharpen;
uniform float uFade;       // 0 black .. 1 image
uniform float uIris;       // closes a little when the camera looks towards a low sun
uniform vec3 uShade;       // tint of the shadows
uniform float uLift;       // stops by which deep shade opens
in vec2 vUv;
flat in float vOpen;      // opens under the shade of a cloud
out vec4 outColor;

float hash(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }

const mat3 SRGB_TO_2020 = mat3(0.6274, 0.0691, 0.0164, 0.3293, 0.9195, 0.0880, 0.0433, 0.0113, 0.8956);
const mat3 REC2020_TO_SRGB = mat3(1.6605, -0.1246, -0.0182, -0.5876, 1.1329, -0.1006, -0.0728, -0.0083, 1.1187);
const mat3 AGX_IN = mat3(0.856627153315983, 0.137318972929847, 0.11189821299995, 0.0951212405381588, 0.761241990602591, 0.0767994186031903, 0.0482516061458583, 0.101439036467562, 0.811302368396859);
const mat3 AGX_OUT = mat3(1.1271005818144368, -0.1413297634984383, -0.14132976349843826, -0.11060664309660323, 1.157823702216272, -0.11060664309660294, -0.016493938717834573, -0.016493938717834257, 1.2519364065950405);

vec3 agxCurve(vec3 x) {
  vec3 x2 = x * x, x4 = x2 * x2;
  return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232;
}
vec3 agx(vec3 c) {
  c = AGX_IN * (SRGB_TO_2020 * c);
  c = clamp((log2(max(c, 1e-10)) + 12.47393) / 16.5, 0.0, 1.0);
  c = agxCurve(c);
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = pow(max(c + uLook.z, 0.0), vec3(uLook.x));
  c = l + uLook.y * (c - l);
  c = AGX_OUT * c;
  c = pow(max(c, 0.0), vec3(2.2));
  return clamp(REC2020_TO_SRGB * c, 0.0, 1.0);
}
const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);
/** Toe, straight line and shoulder (after Uchimura). */
vec3 printCurve(vec3 x) {
  const float A = 1.05, M = 0.22, L = 0.4, TOE = 1.35;
  const float L0 = (1.0 - M) * L / A, S0 = M + L0, S1 = M + A * L0, CP = -A / (1.0 - S1);
  vec3 w0 = 1.0 - smoothstep(vec3(0.0), vec3(M), x), w2 = step(vec3(M + L0), x), w1 = 1.0 - w0 - w2;
  return M * pow(x / M, vec3(TOE)) * w0 + (M + A * (x - M)) * w1 + (1.0 - (1.0 - S1) * exp(CP * (x - S0))) * w2;
}
/** Each channel bends on its own, as in film, then a third of the original hue is put back. */
vec3 daylight(vec3 c) {
  float l = dot(c, LUMA), t = printCurve(vec3(l)).r;
  vec3 own = printCurve(c), hue = c / max(l, 1e-6) * t;
  float top = max(hue.r, max(hue.g, hue.b));
  if (top > 1.0) hue = t + (hue - t) * clamp((1.0 - t) / max(top - t, 1e-6), 0.0, 1.0);
  vec3 o = mix(own, hue, 0.35);
  float g = dot(o, LUMA);
  return clamp(g + 1.18 * (o - g), 0.0, 1.0);
}
vec3 toSrgb(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }

void main() {
  vec3 c = texture(tScene, vUv).rgb;
  if (uSharpen > 0.0) {
    vec3 n = texture(tScene, vUv + vec2(0., uTexel.y)).rgb, s = texture(tScene, vUv - vec2(0., uTexel.y)).rgb;
    vec3 e = texture(tScene, vUv + vec2(uTexel.x, 0.)).rgb, w = texture(tScene, vUv - vec2(uTexel.x, 0.)).rgb;
    vec3 lo = min(c, min(min(n, s), min(e, w))), hi = max(c, max(max(n, s), max(e, w)));
    c = clamp(c + (c * 4.0 - n - s - e - w) * uSharpen, lo, hi);
  }
  c = mix(vec3(0.0), min(c, vec3(4096.0)), greaterThanEqual(c, vec3(0.0)));
  c = mix(c, texture(tBloom, vUv).rgb, uBloom);
  vec2 q = vUv - 0.5;
  c *= 1.0 - uVignette * smoothstep(0.2, 0.95, dot(q, q) * 2.2);
  // An eye wanders and adapts: the shade opens, the sky beside it keeps its blue.
  float around = dot(texture(tAround, vUv).rgb, LUMA) * uIris;
  float open = 1.0 + (vOpen - 1.0) * (1.0 - smoothstep(0.1, 0.55, around));
  open *= exp2(uLift * (1.0 - smoothstep(0.02, 0.2, around * open)));
  c *= uWhite * uFade * uIris * open;
  float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c *= mix(uShade, vec3(1.0), smoothstep(0.0, 0.16, sqrt(max(lum, 0.0)) * 0.4));
  c = max(c, 0.0);
  float print = uLook.w;
  c = toSrgb(print >= 1.0 ? daylight(c) : print <= 0.0 ? agx(c) : mix(agx(c), daylight(c), print));
  float g = hash(gl_FragCoord.xy + uSeed * 61.7) + hash(gl_FragCoord.xy * 1.37 + uSeed * 23.1) - 1.0;
  float l = dot(c, vec3(0.3, 0.6, 0.1));
  c += g * (uGrain * (0.35 + 0.65 * (1.0 - l)) + 0.6 / 255.0);
  outColor = vec4(c, 1.0);
}
