#include <mad_surface>
in vec3 vWorld, vNormal;
in vec3 vOver, vUnder;
in vec4 vFeather;
flat in vec4 vBird;
out vec4 outColor;
void main() {
  if (vBird.y > 5.5) {
    // Where it stands it takes the light from the ground
    float r = length(vec2(vFeather.y, vFeather.x));
    float dark = 0.5 * (1.0 - smoothstep(0.25, 1.0, r)) * vBird.z;
    if (dark < 0.004) discard;
    outColor = vec4(applyAtmosphere(vec3(0.0), vWorld) * dark, dark);
    return;
  }
  bool over = gl_FrontFacing;
  vec3 n = normalize(over ? vNormal : -vNormal), albedo = over ? vOver : vUnder;
  float px = max(length(fwidth(vWorld)), 1e-5), part = vBird.y;
  // Feathers lie in rows. The lines between them show from close by and melt into the mean colour farther away.
  if (part > 0.5 && part < 3.5) {
    float s = vFeather.x * vBird.w, line = 0.0, size = 0.02 * (0.4 + vBird.w);
    if (part > 1.5 && part < 2.5) line = smoothstep(0.55, 1.0, abs(vFeather.y)) * 0.34 + 0.2 * exp(-vFeather.y * vFeather.y * 90.0);
    else if (part > 2.5) { float c = abs(fract(vFeather.y) - 0.5) * 2.0; line = smoothstep(0.7, 1.0, c) * 0.3; }
    else { float c = abs(fract(s / size) - 0.5) * 2.0; line = smoothstep(0.6, 1.0, c) * 0.16; }
    albedo *= 1.0 - line * (1.0 - smoothstep(0.15 * size, 0.7 * size, px));
  }
  float mottle = vnoise(vec2(vFeather.x * 40.0 + vBird.x * 91.0, vFeather.y * 3.0 + dot(vWorld, vec3(3.0)))) - 0.5;
  albedo *= 1.0 + 0.1 * mottle * (1.0 - smoothstep(0.004, 0.02, px));
  Surface s;
  s.albedo = albedo;
  s.normal = n;
  s.rough = part > 4.5 ? 0.12 : 0.62;
  s.metal = 0.0;
  s.emissive = vec3(0.0);
  s.ao = part == 4.0 ? 0.75 : 1.0;
  s.translucency = vFeather.w * 0.55;
  s.height = vFeather.z;
  outColor = vec4(applyAtmosphere(shadeSurface(s, vWorld), vWorld), 1.0) * vBird.z;
}
