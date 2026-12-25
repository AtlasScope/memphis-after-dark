#include <mad_surface>
in vec3 vWorld;
in vec3 vOn;
flat in vec3 vNormal;
flat in vec4 vPaint;
flat in vec2 vTall;
out vec4 outColor;
void main() {
  if (vPaint.a < 1.0 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= vPaint.a) discard;
  if (vTall.y > 0.0) {
    // Asphalt that only the sky lights
    if (vWorld.y < uClipY || keyShadow(vWorld, vec3(0.0, 1.0, 0.0)) < 0.5) discard;
    outColor = vec4(applyAtmosphere(skyIrradiance(vec3(0.0, 1.0, 0.0)) * mix(vec3(0.075), vec3(0.6), uSnow * 0.6) * 0.8 / PI, vWorld), 1.0);
    return;
  }
  Surface s;
  s.albedo = srgbToLinear(vPaint.rgb);
  s.normal = normalize(vNormal);
  s.rough = 0.35; s.metal = 0.0; s.ao = 1.0; s.translucency = 0.0; s.height = vOn.y * vTall.x; s.emissive = vec3(0.0);
  if (vTall.x < 2.3) {
    // Windows all round between belt and roof, the windscreen seen from above
    float glass = vNormal.y > 0.7 ? smoothstep(0.55, 0.7, abs(vOn.z)) : smoothstep(0.5, 0.58, vOn.y) * (1.0 - smoothstep(0.9, 0.97, vOn.y));
    s.albedo *= mix(1.0, 0.12, glass);
    s.rough = mix(s.rough, 0.08, glass);
  }
  if (vNormal.y < 0.7) s.ao = 0.45 + 0.55 * smoothstep(0.0, 0.5, vOn.y);
#ifdef PARK
  float lies = 0.95;
#else
  float lies = 0.4;
#endif
  if (uSnow > 0.0) { lies *= uSnow * smoothstep(0.4, 0.8, s.normal.y); s.albedo = mix(s.albedo, vec3(0.78, 0.80, 0.84), lies); s.rough = mix(s.rough, 0.9, lies); }
  outColor = vec4(shadeSurface(s, vWorld), 1.0);
}
