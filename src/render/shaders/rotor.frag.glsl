#include <mad_surface>
uniform float uOpen; // scene seconds that pass while the shutter is open
in vec3 vWorld;
in vec2 vDisc;
flat in vec4 vSpin;
out vec4 outColor;

/** Mean of a pattern that is 1 on the first `w` of every unit, over a window `f` wide around x. */
float sweep(float x, float w, float f) {
  vec2 e = x + f * vec2(0.5, -0.5), k = floor(e);
  vec2 q = w * k + min(e - k, w);
  return saturate((q.x - q.y) / f);
}

void main() {
  float r = length(vDisc);
  if (r > 1.0) discard;
  float speed = vSpin.x, blades = vSpin.y;
  // Whole seconds and the rest apart: their product with the speed stays exact, so slow wheels do not jerk.
  float turn = fract(speed * floor(uTime)) + speed * fract(uTime) + vSpin.z;
  float a = atan(vDisc.y, vDisc.x) / (2.0 * PI);
  float pixel = length(vec2(dFdx(vDisc.x), dFdy(vDisc.y))) / max(6.2832 * r, 0.05);
  float at = (a - turn) * blades + 0.35 * r; // blades are swept back
  float blade = sweep(fract(at) + 4.0, 0.52 - 0.16 * r, max((abs(speed) * uOpen + pixel) * blades, 0.004));
  float hub = 1.0 - smoothstep(0.17, 0.19, r);
  float tip = 1.0 - smoothstep(0.93, 0.95, r);
  Surface s;
  blade *= tip * (1.0 - hub);
  s.albedo = mix(vec3(0.016, 0.017, 0.018), vec3(0.20, 0.205, 0.21), max(blade, hub * 0.8));
  vec2 along = vDisc / max(r, 1e-3);
  s.normal = normalize(vec3(-along.y, 0.0, along.x) * 0.38 * blade + vec3(0.0, 1.0, 0.0));
  s.rough = 0.5; s.metal = 0.0; s.emissive = vec3(0.0); s.translucency = 0.0;
  s.ao = mix(0.35, 0.75, blade); // it runs inside the cowl
  s.height = vSpin.w;
  outColor = vec4(shadeSurface(s, vWorld), 1.0);
}
