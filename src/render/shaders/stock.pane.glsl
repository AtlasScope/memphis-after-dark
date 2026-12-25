#include <mad_surface>
// Window glass of a trolley near by: the wooden room shows through, sky and street lie on it as a reflection.
in vec3 vWorld, vNormal;
in vec3 vModel, vModelN;
in vec2 vUv;
in vec3 vShine;
flat in vec3 vColor, vLetter, vSecond, vThird;
flat in vec3 vEye;
flat in ivec4 vKind;
flat in vec4 vLook;
flat in vec4 vLit;
out vec4 outColor;
void main() {
  if (vWorld.y < uClipY || vLit.x < 0.5) discard;
  vec3 V = normalize(uCam - vWorld), N = normalize(vNormal);
  if (dot(N, V) < 0.0) N = -N;
  vec2 bow = vec2(vnoise(vModel.zy * 1.4 + vLook.x * 9.0), vnoise(vModel.yz * 1.2 + 4.0)) - 0.5;
  N = normalize(N + vec3(bow.x, bow.y, bow.x) * 0.012);
  float nv = saturate(dot(N, V)), f = 0.04 + 0.96 * pow(max(1.0 - nv, 0.0), 5.0);
  f = min(f * 1.9, 1.0); // two faces of the pane
  vec3 R = reflect(-V, N);
  vec3 light = envRadiance(R, 0.05) * f;
  float nl = max(dot(N, uKeyDir), 0.0);
  if (nl > 0.0) {
    vec3 H = normalize(V + uKeyDir);
    light += uKeyColor * uCloudShadow * nl * f * D_GGX(max(dot(N, H), 0.0), 0.004) * 0.25 / max(nv, 0.1) * uExposure;
  }
  float dust = 0.045 + 0.05 * fbm(vModel.zy * 3.0);
  vec3 grey = vec3(0.35) / PI * (skyIrradiance(N) + lightMapAt(vWorld.xz).r * uLampLevel * uLampColor * uExposure);
  outColor = vec4(light + grey * dust, clamp(f + dust, 0.0, 1.0));
}
