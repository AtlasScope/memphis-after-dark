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
in vec4 vStem;        // across and along in metres, radius, height
in float vOpen, vFoot; // how open to the sky; height above the ground as drawn, 9 further up
flat in vec4 vBase;
flat in vec3 vTurn;
/** Ridges that part and join again, broken into plates: the tone in x, the tilt of the surface in y. `at`: metres around the stem and along it. */
vec2 ridges(vec2 at, float skin) {
  float d = at.x + vnoise(at * vec2(5.0, 1.9) + 3.0) * 0.10 + vnoise(at * vec2(19.0, 8.0)) * 0.016;
  float a = abs(vnoise(vec2(d * 29.0, at.y * 4.4)) - 0.5), b = abs(vnoise(vec2(d * 29.0 + 0.5, at.y * 4.4)) - 0.5);
  float fine = vnoise(vec2(d * 61.0 + 5.0, at.y * 15.0)), rough = (vnoise(at * vec2(95.0, 52.0)) - 0.5) * skin;
  float plate = smoothstep(0.0, 0.52, a * 1.25 + 0.62 * (fine - 0.32));
  return vec2(mix(0.40, 1.20, plate) * (1.0 + 0.7 * rough), (a - b) * 2.6 + (fine - 0.5) * 0.5 + 0.4 * rough);
}
void main() {
  if (vBase.a < 0.996 && hash12(gl_FragCoord.xy) > vBase.a) discard;
  float s = clamp(vStem.x / vStem.z, -0.999, 0.999), c = sqrt(1.0 - s * s);
  // A round trunk meets the ground in a curve, seen from above, and grass and leaves lie against it.
  if (vFoot < 1.0) {
    float turn = (vTurn.x + asin(s)) * max(vStem.z, 0.1), slope = max(vToward.y, 0.0) / max(length(vToward.xz), 0.2);
    if (vFoot < vStem.z * (1.0 - c) * slope + 0.08 * vnoise(vec2(turn * 9.0, 3.0)) + 0.014 * vnoise(vec2(turn * 45.0, 7.0))) discard;
  }
  vec3 side = normalize(vSideways), toward = normalize(vToward - side * dot(vToward, side));
  vec3 n = toward * c + side * s;
  float r = vStem.z, dist = length(uCam - vWorld);
  vec3 bark = vBase.rgb;
  // Furrows keep their number up the stem and are only stretched by its flare. Thinner wood and what is far off have them in
  // steps of twice the size, one passing into the next.
  float px = dist * uPixel, detail = (1.0 - smoothstep(0.02, 0.07, px)) * smoothstep(0.02, 0.09, r) * vTurn.z;
  if (detail > 0.0) {
    vec2 at = vec2((vTurn.x + asin(s)) * vTurn.y, vStem.y);
    float step_ = clamp(log2(vTurn.y / max(r, 0.03)), 0.0, 4.0) + max(log2(px / 0.0125), 0.0), k = floor(step_), f = smoothstep(0.25, 0.75, step_ - k);
    float skin = 1.0 - smoothstep(0.005, 0.013, px);
    vec2 b = ridges(at * exp2(-k), skin);
    if (f > 0.0) b = mix(b, ridges(at * exp2(-k - 1.0), skin), f);
    float plain = 0.62 * smoothstep(0.009, 0.026, px); // furrows run together with distance: a tone, not a pattern of spots
    bark *= mix(1.0, mix(b.x, 0.86, plain), detail);
    n = normalize(n + side * b.y * detail * c * (1.0 - plain));
  }
  bark *= mix(1.0, 0.86, (1.0 - detail / max(vTurn.z, 0.01)) * vTurn.z);
  // Rain throws soil and bits of leaves against the foot, which stands in the shade of what lies about it.
  float low = min(vStem.w, vFoot);
  if (low < 0.8) bark *= mix(vec3(0.40, 0.34, 0.27), vec3(1.0), smoothstep(0.0, 0.6, low + 0.22 * vnoise(vec2((vTurn.x + s) * 5.0, vStem.y * 6.0))));
  // Moss and algae keep to the shaded north side near the ground.
  float moss = saturate(-n.z * 1.2 - 0.1) * (1.0 - smoothstep(0.2, 3.5, vStem.w)) * smoothstep(0.35, 0.75, vnoise(vec2(vStem.y * 4.0, s * 3.0) + vTurn.x)) * smoothstep(0.08, 0.2, r);
  bark = mix(bark, vec3(0.050, 0.066, 0.022), moss * 0.55);
  Surface f;
  f.albedo = mix(bark, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.35, 0.8, n.y));
  f.normal = n;
  f.rough = mix(0.92, 0.6, uWet);
  f.metal = 0.0;
  f.emissive = vec3(0.0);
  f.ao = vOpen * mix(0.5, 1.0, smoothstep(0.0, 0.9, low));
  f.translucency = 0.0;
  f.height = vStem.w;
  outColor = vec4(shadeSurface(f, vWorld + n * r), 1.0);
}
#endif
