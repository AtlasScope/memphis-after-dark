// Final image: bloom, white balance, filmic tone curve (AgX), grade, grain, dither.
uniform sampler2D tScene;
uniform sampler2D tBloom;
uniform float uBloom;
uniform float uGrain;
uniform float uVignette;
uniform float uSeed;
uniform vec3 uWhite;       // per-channel white balance gain
uniform vec4 uLook;        // x contrast, y saturation, z lift, w highlight desaturation
uniform vec2 uTexel;
uniform float uSharpen;
uniform float uFade;       // 0 black .. 1 image
uniform vec3 uShade;       // tint of the shadows
in vec2 vUv;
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
vec3 toSrgb(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }

void main() {
  vec3 c = texture(tScene, vUv).rgb;
  if (uSharpen > 0.0) {
    vec3 n = texture(tScene, vUv + vec2(0., uTexel.y)).rgb, s = texture(tScene, vUv - vec2(0., uTexel.y)).rgb;
    vec3 e = texture(tScene, vUv + vec2(uTexel.x, 0.)).rgb, w = texture(tScene, vUv - vec2(uTexel.x, 0.)).rgb;
    vec3 lo = min(c, min(min(n, s), min(e, w))), hi = max(c, max(max(n, s), max(e, w)));
    c = clamp(c + (c * 4.0 - n - s - e - w) * uSharpen, lo, hi);
  }
  c = mix(c, texture(tBloom, vUv).rgb, uBloom);
  vec2 q = vUv - 0.5;
  c *= 1.0 - uVignette * smoothstep(0.2, 0.95, dot(q, q) * 2.2);
  c *= uWhite * uFade;
  float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c *= mix(uShade, vec3(1.0), smoothstep(0.0, 0.16, sqrt(max(lum, 0.0)) * 0.4));
  c = toSrgb(agx(max(c, 0.0)));
  float g = hash(gl_FragCoord.xy + uSeed * 61.7) + hash(gl_FragCoord.xy * 1.37 + uSeed * 23.1) - 1.0;
  float l = dot(c, vec3(0.3, 0.6, 0.1));
  c += g * (uGrain * (0.35 + 0.65 * (1.0 - l)) + 0.6 / 255.0);
  outColor = vec4(c, 1.0);
}
