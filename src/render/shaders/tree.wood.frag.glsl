precision highp float;
out vec4 outColor;
#ifdef THIN
in vec4 vCol;
in vec2 vLine;
void main() {
  float x = abs(vLine.x), r = vLine.y;
  float a = clamp(min(x + 0.5, r) - max(x - 0.5, -r), 0.0, 1.0) * vCol.a;
  if (a < 0.004) discard;
  outColor = vec4(vCol.rgb, a);
}
#else
#include <mad_surface>
in vec3 vWorld;
in vec3 vSideways, vToward;
in vec4 vStem;
in float vOpen, vFoot;
flat in vec4 vBase;
flat in vec3 vTurn;
/** Ridges that part and join again, broken into plates: the tone in x, the tilt of the surface in y. `u` runs around the stem, `v` along it. */
vec2 ridges(float u, float v, float skin) {
  float d = u + vnoise(vec2(u * 5.0 + 3.0, v * 1.7)) * 0.12 + vnoise(vec2(u * 17.0, v * 6.0)) * 0.018;
  float a = abs(vnoise(vec2(d * 27.0, v * 3.4)) - 0.5), b = abs(vnoise(vec2(d * 27.0 + 0.5, v * 3.4)) - 0.5);
  float plate = smoothstep(0.0, 0.55, a * 1.5 + 0.45 * (vnoise(vec2(d * 52.0 + 5.0, v * 8.0)) - 0.35));
  float rough = (vnoise(vec2(u * 95.0, v * 42.0)) - 0.5) * skin;
  return vec2(mix(0.40, 1.24, plate) * (1.0 + 0.6 * rough), (a - b) * 3.0 + 0.35 * rough);
}
void main() {
  if (vBase.a < 0.996 && hash12(gl_FragCoord.xy) > vBase.a) discard;
  float s = clamp(vStem.x, -0.999, 0.999), c = sqrt(1.0 - s * s);
  // A round trunk meets the ground in a curve, seen from above, and grass and leaves lie against it.
  if (vFoot < 1.0) {
    float turn = (vTurn.x + asin(s)) * max(vStem.z, 0.1), slope = max(vToward.y, 0.0) / max(length(vToward.xz), 0.2);
    if (vFoot < vStem.z * (1.0 - c) * slope + 0.08 * vnoise(vec2(turn * 9.0, 3.0)) + 0.014 * vnoise(vec2(turn * 45.0, 7.0))) discard;
  }
  vec3 side = normalize(vSideways), toward = normalize(vToward - side * dot(vToward, side));
  vec3 n = toward * c + side * s;
  float r = vStem.z, dist = length(uCam - vWorld);
  vec3 bark = vBase.rgb;
  // Furrows keep their number up the stem and are only stretched by its flare. Thinner wood has them in steps of half the
  // size, one passing into the next.
  float px = dist * uPixel, detail = (1.0 - smoothstep(0.008, 0.028, px)) * smoothstep(0.02, 0.09, r) * vTurn.z;
  if (detail > 0.0) {
    float turn = (vTurn.x + asin(s)) * vTurn.y, skin = 1.0 - smoothstep(0.004, 0.011, px);
    float step_ = clamp(log2(vTurn.y / max(r, 0.03)), 0.0, 5.0), k = floor(step_), f = smoothstep(0.3, 0.7, step_ - k);
    vec2 b = ridges(turn * exp2(-k), vStem.y, skin);
    if (f > 0.0) b = mix(b, ridges(turn * exp2(-k - 1.0), vStem.y, skin), f);
    bark *= mix(1.0, b.x, detail);
    n = normalize(n + side * b.y * detail * c);
  }
  // Rain throws soil and bits of leaves against the foot.
  if (vStem.w < 0.8) bark *= mix(vec3(0.52, 0.47, 0.40), vec3(1.0), smoothstep(0.0, 0.55, vStem.w + 0.25 * vnoise(vec2((vTurn.x + s) * 5.0, vStem.y * 6.0))));
  // Moss and algae keep to the shaded north side near the ground.
  float moss = saturate(-n.z * 1.2 - 0.1) * (1.0 - smoothstep(0.2, 3.5, vStem.w)) * smoothstep(0.35, 0.75, vnoise(vec2(vStem.y * 4.0, s * 3.0) + vTurn.x)) * smoothstep(0.08, 0.2, r);
  bark = mix(bark, vec3(0.050, 0.066, 0.022), moss * 0.55);
  Surface f;
  f.albedo = mix(bark, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.35, 0.8, n.y));
  f.normal = n;
  f.rough = mix(0.92, 0.6, uWet);
  f.metal = 0.0;
  f.emissive = vec3(0.0);
  f.ao = vOpen * mix(0.55, 1.0, smoothstep(0.0, 0.9, vStem.w));
  f.translucency = 0.0;
  f.height = vStem.w;
  outColor = vec4(shadeSurface(f, vWorld + n * r), 1.0);
}
#endif
