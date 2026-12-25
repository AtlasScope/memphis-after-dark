#include <mad_surface>
#include <wire_light>
in vec3 vWorld;
in vec4 vPlace;
in float vUp;
flat in vec3 vAxis;
flat in vec4 vLook;
#ifdef SOLID
in vec3 vNormal;
#endif
out vec4 outColor;
const int FENCE = 9, LACE_BAR = 10;
#ifndef SOLID
/** Half the width of a string of insulators along it: discs 25 cm wide, one every 14.6 cm, each with a thin neck. */
float discs(float along, float px) {
  float f = fract(along / 0.146), fine = saturate(1.6 - px / 0.05);
  return mix(0.74, mix(0.36, 1.0, smoothstep(0.12, 0.55, f) * (1.0 - smoothstep(0.7, 0.84, f))), fine);
}
#endif

void main() {
  int look = int(vLook.x + 0.5), stuff = look & 15;
  float tone = vLook.z;
  vec3 albedo = vec3(0.243, 0.25, 0.254) * (0.82 + 0.36 * tone); // zinc that has stood in the rain for years
  float shine = 0.07, rough = 0.62, metal = 0.15;
  if (stuff == 1) { albedo = mix(vec3(0.115, 0.066, 0.043), vec3(0.15, 0.085, 0.055), tone); shine = 0.03; rough = 0.85; metal = 0.0; }
  else if (stuff == 2) { albedo = mix(vec3(0.085, 0.062, 0.046), vec3(0.205, 0.175, 0.145), tone); shine = 0.02; rough = 0.92; metal = 0.0; }
  else if (stuff == 3 || stuff == 8) { albedo = tone > 0.55 ? vec3(0.32, 0.33, 0.34) : vec3(0.17, 0.115, 0.09); shine = 0.10; rough = 0.25; metal = 0.0; }
  else if (stuff == 5) { albedo = vec3(0.42, 0.40, 0.37); shine = 0.02; rough = 0.9; metal = 0.0; }
  else if (stuff == 6) { albedo = vec3(0.36, 0.39, 0.40); shine = 0.06; rough = 0.45; metal = 0.0; }
  else if (stuff == 7) { albedo = vec3(0.36, 0.37, 0.38); shine = 0.16; rough = 0.45; metal = 0.4; }
#ifdef SOLID
  if (stuff == LACE_BAR) {
    // Only the chords and the zigzag are there; the faces of the far side show through the gaps
    float px = max(length(fwidth(vWorld)) * 0.5, 1e-4);
    if (abs(dot(vNormal, vAxis)) > 0.8 || lacing(vec2(vPlace.w * vPlace.z, vPlace.y + (mod(vPlace.x, 2.0) > 0.5 ? 1.15 * vPlace.z : 0.0)), vPlace.z, px) < 0.45) discard;
  }
  Surface s;
  s.normal = normalize(vNormal);
  if (dot(s.normal, uCam - vWorld) < 0.0) s.normal = -s.normal;
  float fine = saturate(1.6 - length(uCam - vWorld) / 26.0);
  if (stuff == 2 && fine > 0.0) {
    // Cracks along the grain, and the darker foot where the tar has stayed
    float grain = vnoise(vec2(vPlace.x * 9.0 + vLook.w * 40.0, vPlace.y * 1.1)) * 0.6 + vnoise(vec2(vPlace.x * 31.0, vPlace.y * 2.3 + vLook.w * 9.0)) * 0.4;
    albedo *= mix(1.0, 0.62 + 0.72 * grain, fine);
    albedo *= 1.0 - 0.6 * fine * smoothstep(0.62, 0.7, vnoise(vec2(vPlace.x * 14.0 + 3.0, vPlace.y * 0.55 + vLook.w * 20.0)));
  }
  if (stuff == 2) albedo *= mix(0.6, 1.0, smoothstep(0.2, 1.6, vUp));
  s.albedo = albedo; s.rough = rough; s.metal = metal; s.translucency = 0.0; s.height = vUp; s.emissive = vec3(0.0);
  s.ao = stuff <= 1 && (look & 16) != 0 ? vPlace.w : 1.0;
  // In the shadow maps a bar is a strip through its middle; from a little nearer to the sun it does not see its own
  outColor = vec4(shadeSurface(s, vWorld + uKeyDir * 1.6 * vPlace.z), 1.0);
#else
  if (vWorld.y < uClipY) discard;
  float wide = vPlace.y;
  bool beads = stuff == 3 || stuff == 8;
  if (beads) wide *= discs(vPlace.z, vPlace.w);
  if (stuff <= 1 || beads) wide = plain(wide);
  float cover = coverOf(vPlace.x, wide) * vLook.y;
  if (stuff == LACE_BAR && vLook.y > 0.0) {
    // Front and back face, whose zigzags cross
    vec2 at = vec2(vPlace.x * vPlace.w, vPlace.z);
    float r = vPlace.y * vPlace.w, open = (1.0 - lacing(at, r, vPlace.w)) * (1.0 - lacing(vec2(-at.x, at.y), r, vPlace.w));
    // The zigzag stays true as long as its bars lie two pixels apart; beyond that its average share of steel takes over
    cover = mix(1.0 - open, cover, smoothstep(0.6, 1.1, vPlace.w / r));
  } else if (stuff == FENCE) {
    // Chain link: a grey veil that thickens at a slant, a rail on top and a post every three metres. Half of every thin
    // wire lies in its own shade or behind its neighbour, so the veil is darker than a beam of the same steel
    float h = vPlace.x * vPlace.w, px = vPlace.w, slant = max(abs(dot(normalize(uCam - vWorld), normalize(cross(vAxis, vec3(0.0, 1.0, 0.0))))), 0.2);
    float r = vPlace.y * px, inside = step(abs(h), r);
    cover = (1.0 - pow(0.93, 1.0 / slant)) * step(h, r - 0.3);
    albedo *= 0.6;
    cover = max(cover, thread(h - r + 0.3, 0.024, px));
    cover = max(cover, thread((abs(fract(vPlace.z / 3.05) - 0.5) - 0.5) * 3.05 * slant, 0.032, px));
    cover = max(cover, 0.05 * step(r - 0.3, h)) * max(inside, coverOf(vPlace.x, vPlace.y)) * vLook.y;
  }
  if (cover < 0.002) discard;
  vec3 V = normalize(uCam - vWorld), T = normalize(vAxis);
  vec3 N = normalize(V - T * dot(V, T) + vec3(0.0, 1e-4, 0.0));
  float shade = keyShadow(vWorld, N);
  if (beads) {
    // Near enough its round glaze shows: the side turned to the light, and a dark rim under each disc
    float full = smoothstep(1.0, 3.0, wide), x = clamp(vPlace.x / max(wide, 0.5), -0.96, 0.96);
    vec3 side = normalize(cross(T, V));
    N = normalize(mix(N, N * sqrt(1.0 - x * x) + side * x, full));
    albedo *= mix(1.0, 0.55 + 0.6 * smoothstep(0.3, 0.75, fract(vPlace.z / 0.146)), full);
  }
  vec3 c = cylinder(albedo, shine, 0.22, T, V, shade);
  if (beads && uKeyColor.g > 0.0) {
    float facing = saturate(dot(N, uKeyDir)), full = smoothstep(1.0, 3.0, wide), gloss = pow(saturate(dot(N, normalize(uKeyDir + V))), 90.0);
    vec3 ambient = albedo / PI * skyIrradiance(N) + envRadiance(reflect(-V, N), 0.3) * 0.05;
    c = mix(c, uKeyColor * uCloudShadow * shade * uExposure * (albedo / PI * facing + 1.1 * gloss * step(0.0, dot(N, uKeyDir))) + ambient, full);
  }
  if (uLampLevel > 0.0) {
    vec3 lm = lightMapAt(vWorld.xz);
    float direct = 0.6 * (1.0 - smoothstep(6.0, 13.0, vUp)) + 0.05 * exp(-max(vUp, 0.0) / 16.0);
    c += albedo / PI * (lm.r * uLampLevel * uLampColor + lm.g * uWarmLevel * vec3(1.0, 0.78, 0.52)) * direct * powerAt(vWorld.xz) * uExposure;
  }
  outColor = vec4(applyAtmosphere(c, vWorld) * cover, cover);
#endif
}
