// Street lamps, yard masts and the like, seen as points. An instance is 16 bytes; what a lamp of its kind looks like from
// each side comes from a table. The intensity is spread over a small disc of pixels, so the brightness reaching the eye is
// right at any distance; in fog a halo of scattered light surrounds the lamps nearby.
#include <mad_lightmap>
#include <mad_vertex>
in vec3 aHead;  // the light source: east, up, south
in vec4 aLamp;  // kind + 32 x state (1 out of order, 2 failing) + 128 when it stayed sodium; direction of the arm in 256ths of a turn; light in 64ths; place in the order of thinning
uniform vec4 uKinds[KINDS * 4];
uniform float uPixel, uLampOn, uClipY;
uniform vec4 uLamps;  // distance up to which all lamps are drawn, share of LED among city lamps, among private ones, twinkle
uniform vec4 uGame;   // floodlights at the ballpark and at the stadium; share of the police's camera boxes put up so far, 1 when nothing shall flash
out vec2 vP;
out vec3 vL;
out vec3 vHalo;
out vec3 vShape;      // disc radius and lamp radius as shares of the sprite, halo radius in metres
void main() {
  float amber = step(127.5, aLamp.x);
  float code = aLamp.x - 128.0 * amber;
  float state = floor(code / 32.0);
  int k = int(code - state * 32.0 + 0.5) * 4;
  vec4 about = uKinds[k + 2];  // thousands of lumens old and new, radius, share of the light that goes backwards
  vec4 more = uKinds[k + 3];   // 0 city, 1 private, 2 ballpark, 3 stadium, 4 police; colour: 0 street, 1 white; brightness class
  vec3 w = aHead;
  vec3 toCam = uCam - w;
  float d = max(length(toCam), 0.5);
  vec3 v = toCam / d;
  float seed = hash12(w.xz), seed2 = fract(seed * 61.7);

  // Far away only some lamps are drawn, bright kinds first, and those stand in for the others.
  float keep = min(uLamps.x * uLamps.x / (d * d), 12.0);
  float place = exp2(aLamp.w / 23.0 - 8.0);
  float shown = 1.0 - smoothstep(0.7 * keep, keep, place);
  float gain = shown / clamp(0.85 * keep * more.z, 0.004, 1.0);

  float led = more.x < 0.5 ? step(clamp((w.x + 14000.0) / 36000.0, 0.0, 1.0) * 0.8 + 0.2 * seed2, uLamps.y) * (1.0 - amber) : step(seed2, uLamps.z);
  vec4 cd = mix(uKinds[k], uKinds[k + 1], led);
  float klm = mix(about.x, about.y, led) * aLamp.z / 64.0;
  float t = -v.y;
  float c = t > 0.0 ? (t < 0.42 ? mix(cd.z, cd.y, smoothstep(0.0, 0.42, t)) : mix(cd.y, cd.x, smoothstep(0.42, 1.0, t))) : mix(cd.z, cd.w, smoothstep(0.0, 0.25, -t));
  float turn = aLamp.y * PI / 128.0;
  float front = dot(vec2(v.x, -v.z), vec2(cos(turn), sin(turn))) / max(length(v.xz), 1e-3);
  c *= mix(mix(about.w, 1.0, smoothstep(-0.35, 0.45, front)), 1.0, saturate(t * 1.4 - 0.4));
  float I = c * klm; // kcd
  // Beyond the detailed part of the light map the pool under the lamp is drawn here, as a soft dot.
  I += klm * 0.12 / PI * 0.45 * max(v.y, 0.0) * (1.0 - middleSquare(vec2(w.x, -w.z)));

  float on = more.x > 2.5 ? uGame.y : more.x > 1.5 ? uGame.x : saturate(uLampOn * 1.6 - 0.6 * seed);
  if (more.x > 3.5) {
    // Two blue lamps on a camera box, in turn: two quick flashes and a pause.
    float x = mod(uTime + seed * 97.0, 0.8);
    on = step(seed2, uGame.z) * mix(step(x, 0.09) + step(abs(x - 0.27), 0.045), 0.23, uGame.w);
  }
  on *= powerAt(w.xz);
  if (state > 0.5) {
    // A failing lamp comes on, burns for a while and drops out again.
    float ph = fract(uTime / (24.0 + 50.0 * seed2) + seed);
    on *= state > 1.5 ? smoothstep(0.0, 0.05, ph) * (1.0 - smoothstep(0.5, 0.52, ph)) * (0.8 + 0.2 * sin(uTime * 21.0 + seed * 60.0)) : 0.0;
  }
  // Crowns and roofs around a lamp hide it from low angles. Nearby they are drawn; far off the map of the sky it sees
  // tells how likely that is, so that streets under trees sparkle through here and there and open roads stay lines.
  float away = smoothstep(800.0, 2400.0, d) * step(about.z, 0.5);
  if (away > 0.0 && uLightFarRect.w > 1.5 && max(abs(w.x), abs(w.z)) < 20400.0) {
    float open = textureLod(tLight, vec3(vec2(w.x, -w.z) / 40960.0, 2.0), 0.0).a;
    float clear = pow(open, 1.6 / (0.4 + 2.0 * max(v.y, 0.0)));
    float turnOut = fract(seed * 97.3);
    on *= mix(1.0, mix(0.05, 1.0, smoothstep(turnOut - 0.14, turnOut + 0.14, clear)), away);
  }
  on *= 0.8 + 0.4 * fract(seed * 31.7); // glasses age and get dirty

  // Warm air over roofs makes far lights dance.
  float shake = uLamps.w * smoothstep(1800.0, 11000.0, d);
  if (shake > 0.0) on *= 1.0 + shake * sin(uTime * (7.0 + 5.0 * seed) + seed * 97.0) * sin(uTime * (3.1 + 4.0 * seed2) + seed2 * 41.0);

  vec3 colour = more.y > 0.5
    ? mix(seed > 0.45 ? vec3(0.93, 1.04, 0.92) : vec3(1.95, 0.82, 0.12), mix(vec3(1.06, 0.99, 0.86), vec3(0.96, 1.0, 1.12), seed), led)
    : mix(vec3(1.95, 0.82, 0.12), vec3(1.25, 0.98, 0.58), led);
  if (more.x > 3.5) colour = vec3(0.02, 0.4, 9.5);

  float size = about.z / (d * uPixel);
  float r = max(size, 1.15) + 0.6;
  float px = r * uPixel * d;
  vec3 power = colour * I * on * gain;
  vec3 L = power / (PI * px * px * 0.46);
  float fogM = layerDepth(uCam.y - uFog.x, w.y - uFog.x, uHaze.w, d) * uHaze.z;
  float airM = layerDepth(uCam.y, w.y, uHaze.y, d) * uHaze.x + fogM;
  vec3 through = exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * d + airM)) * uExposure;
  through *= mix(1.0, mix(0.03, 1.6, uBelong), uLens.a);
  vL = L * through;
  if (more.x > 3.5) vL *= min(1.0, 14.0 / max(vL.b, 1e-3)); // the eye still sees blue where a camera burns out

  // Single scattering around a point source falls off with the distance from it; lamps shed light on the air below them.
  float fogHere = uHaze.z * exp(-max(w.y - uFog.x, 0.0) / uHaze.w);
  float wide = min(min(13.0, 0.35 / max(fogHere, 1e-4)), d * 0.22);
  vHalo = vec3(0.0);
  if (fogHere > 4e-4 && d < 900.0) {
    vHalo = colour * klm * cd.y * 0.55 * on * gain * fogHere * 0.42 * through;
    if (max(vHalo.r, vHalo.g) * 0.4 > 3e-3) r = max(r, wide / (d * uPixel));
    else vHalo = vec3(0.0);
  }
  float whole = r * uPixel * d;
  vShape = vec3(px / whole, size * uPixel * d / px, whole);
  vP = position.xy;
  vec3 b = bend(w) + v * min(0.6 + about.z, d * 0.5);
  vec4 clip = projectionMatrix * viewMatrix * vec4(b, 1.0);
  clip.xy += position.xy * vec2(r * uPixel) * vec2(projectionMatrix[0][0], projectionMatrix[1][1]) * clip.w;
  if (shown <= 0.0 || max(max(vL.r, vL.g), max(vHalo.r, vHalo.g)) < 2e-4 || w.y < uClipY) clip = vec4(2.0, 2.0, 2.0, 1.0);
  gl_Position = clip;
}
