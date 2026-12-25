#include <mad_common>
#include <mad_vertex>
#include <plant_place>
in vec4 aCol;   // sRGB colour 0..1, material id / 255
in vec2 aUv;
#ifdef INSTANCED
in vec4 iTint;  // linear paint colour, seed
#endif
out vec3 vWorld;
out vec3 vNormal;
out vec3 vColor;
out vec2 vUv;
out float vHeight;
out vec2 vShine;       // luminance kcd/m2, openness
flat out ivec2 vKind;  // material, program
flat out vec4 vInst;   // paint, seed
void main() {
  float gone;
  vec3 w = placed(vNormal, vHeight, gone);
  vWorld = w;
  vColor = aCol.rgb;
  vUv = aUv / 32.0;
  vShine = vec2(aGlow.x > 0.5 ? pow(10.0, (aGlow.x - 1.0) / 254.0 * 6.0 - 5.0) : 0.0, 1.0 - aGlow.z / 255.0);
  vKind = ivec2(int(aCol.a * 255.0 + 0.5), int(aGlow.y + 0.5));
#ifdef INSTANCED
  vInst = iTint;
#elif defined(FLEET)
  vInst = vec4(srgbToLinear(aCol.rgb), fract(aUnit * 0.6180339));
  if (vKind.x == 5 || vKind.x == 43) vColor = vec3(1.0); // the paint of each machine is baked into its colour
#else
  vInst = vec4(0.5);
#endif
  gl_Position = gone > 0.0 ? vec4(2.0, 2.0, 2.0, 1.0) : toClip(w);
}
