// firework.table.glsl goes before this. What hangs in the air around the stars: the glow of a burst in the haze, and the
// smoke it leaves, which drifts off with the wind and is lit from inside by whatever bursts next.
in vec2 aPuff; // row of the shell; 0 for the glow, otherwise the number of the puff
uniform float uPixel, uClipY;
uniform vec4 uFlareAt[4];    // the strongest lights in the sky: place, thousands of candela
uniform vec3 uFlareColor[4];
out vec2 vP;
out vec4 vTint;              // exposed light; how much of what lies behind is covered
flat out vec3 vForm;         // seed, exposed light of the flash, age
out vec2 vToward;            // direction of the light across the puff
void main() {
  Shell s = shellAt(aPuff.x);
  float k = aPuff.y, a = s.age;
  vec3 middle = s.burst;
  float size;
  bool gone = a <= 0.0;
  vForm = vec3(s.seed * 0.013 + k * 3.1, 0.0, a);
  vToward = vec2(0.0);
  vP = position.xy;
  if (k < 0.5) {
    bool bang = s.kind == 9;
    float burning = smoothstep(0.0, 0.06, a) * (1.0 - smoothstep(s.life * 0.55, s.life, a));
    if (s.kind == 7) burning *= 0.35;
    if (s.kind == 2 || s.kind == 3) burning *= 0.4;
    middle.y -= 1.6 * a * a / (1.0 + 0.35 * a);
    middle.xz += uGale * max(a - 0.4, 0.0);
    size = s.reach * (bang ? 3.6 : 1.9) + 10.0;
    float d = distance(uCam, middle);
    vec3 air = airBetween(middle, d) * uExposure * mix(1.0, 0.25, uLens.a);
    vTint = vec4(s.color * s.strength * burning * 1.7e-4 * air, 0.0);
    vForm.y = (1.0 - uCalm) * exp(-a * (bang ? 22.0 : 18.0)) * (bang ? 0.06 : 0.02) * air.g;
    gone = gone || a > s.life || s.kind == 12;
  } else {
    vec2 h = hash22(vec2(k, s.seed));
    vec3 off = toward(k + 40.0, s.seed) * s.reach * (0.2 + 0.4 * h.x) * (1.0 - exp(-1.8 * a));
    middle += off;
    middle.y += 0.3 * a;
    middle.xz += uGale * (0.85 + 0.35 * h.y) * a;
    size = s.reach * (0.26 + 0.24 * h.y) * (1.0 - exp(-2.6 * a)) + 1.6 * pow(max(a, 0.0), 0.8);
    float thick = s.kind == 9 ? 0.5 : s.kind == 11 ? 0.42 : 0.3;
    float cover = thick * s.smoke * smoothstep(0.0, 0.7, a) * exp(-a / 24.0) * (1.0 - smoothstep(52.0, 74.0, a));
    vec3 eye = uCam - middle;
    float d = length(eye);
    eye /= max(d, 1.0);
    // Flown through, it thins out before it fills the picture
    cover *= smoothstep(0.4, 1.6, d / size);
    vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), eye)), up = cross(eye, right);
    vec3 light = vec3(0.0);
    for (int i = 0; i < 4; i++) {
      if (uFlareAt[i].w <= 0.0) continue;
      vec3 to = uFlareAt[i].xyz - middle;
      float r2 = dot(to, to) + size * size * 0.6;
      // Burning metal gives white light as well as the color of its salt
      vec3 E = mix(vec3(luma(uFlareColor[i])), uFlareColor[i], 0.62) * uFlareAt[i].w / r2;
      // Light that comes from behind shines through thin smoke all the better
      E *= 0.75 + 0.5 * saturate(-dot(normalize(to), eye));
      light += E * 0.075;
      vToward += vec2(dot(to, right), dot(to, up)) / sqrt(r2) * luma(E);
    }
    vToward /= max(luma(light) / 0.075, 1e-9);
    vec3 night = skyIrradiance(vec3(0.0, 1.0, 0.0)) * 0.24 + cityGlowAt(middle.xz) * uExposure * 0.7;
    // Even in a finale it keeps its folds instead of burning out
    light *= uExposure / (1.0 + 0.85 * luma(light) * uExposure);
    vTint = vec4(applyAtmosphere(light + night, middle), cover);
    gone = gone || cover < 0.004;
  }
  vec3 eye = normalize(uCam - middle), right = normalize(cross(vec3(0.0, 1.0, 0.0), eye)), up = cross(eye, right);
  vec3 world = middle + (right * position.x + up * position.y) * size;
  if (middle.y + size < uClipY) gone = true;
  gl_Position = gone ? vec4(2.0, 2.0, 2.0, 1.0) : toClip(world);
}
