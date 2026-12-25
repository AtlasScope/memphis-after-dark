// Premultiplied: black with a share for the shadow of contact, light with none for the pool of the lamps.
#include <mad_sky>
uniform float uWet, uClipY, uSnow;
in vec2 vAt;
in vec3 vWorld;
flat in vec4 vSize;
flat in vec4 vGlow;
flat in float vShade;
out vec4 outColor;

/** Candela of one low beam, by the angle to the side and the angle below the horizon. */
float beam(float side, float down) {
  float hot = 17000.0 * exp(-pow((side - 0.03) / 0.13, 2.0) - pow((down - 0.024) / 0.03, 2.0));
  float wide = 4200.0 * exp(-side * side / 0.3) * exp(-pow((down - 0.055) / 0.12, 2.0));
  return hot + wide + 700.0 * exp(-side * side / 0.5 - down / 0.4);
}

void main() {
  if (vWorld.y < uClipY) discard;
  if (vShade > 0.0) {
    vec2 e = abs(vec2(vAt.y, vAt.x)) - vSize.xy + 0.25;
    float d = length(max(e, 0.0)) + min(max(e.x, e.y), 0.0) - 0.25;
    float a = 0.88 * (1.0 - smoothstep(-0.55, 0.12, d)) + 0.24 * (1.0 - smoothstep(0.0, 0.85, d));
    outColor = vec4(0.0, 0.0, 0.0, min(a, 0.9) * vShade);
    return;
  }
  float ahead = vAt.y - vSize.z, lux = 0.0;
  if (ahead <= 0.05) discard;
  for (int i = 0; i < 2; i++) {
    float x = vAt.x + (i == 0 ? vSize.w : -vSize.w), flat_ = sqrt(x * x + ahead * ahead), h = max(vGlow.w, 0.3);
    float r2 = flat_ * flat_ + h * h;
    lux += beam(atan(x, ahead), atan(h, flat_)) * h / (r2 * sqrt(r2));
  }
  // Worn asphalt; water swallows most of it and throws the rest ahead, snow shines
  float albedo = mix(mix(0.095, 0.045, uWet), 0.6, uSnow * 0.7);
  vec3 L = vGlow.rgb * lux * 0.001 * albedo / PI;
  vec3 far = applyAtmosphere(L, vWorld) - applyAtmosphere(vec3(0.0), vWorld);
  outColor = vec4(max(far, vec3(0.0)), 0.0);
}
