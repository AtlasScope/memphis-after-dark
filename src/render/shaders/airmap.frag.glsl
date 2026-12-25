// A map of the air over the city: R the glow of its lamps, G how much of the sun or moon gets past the clouds.
#include <mad_cloudshape>
uniform sampler2D tGlowSource;
uniform vec4 uGlowRect;
uniform vec3 uKeyDir;
in vec2 vUv;
out vec4 outColor;
void main() {
  vec2 en = uGlowRect.xy + vUv / uGlowRect.zw;
  float light = 1.0;
  // A closed deck has no gaps to draw, and light from the very edge of the sky comes in under the clouds.
  float gaps = (1.0 - smoothstep(0.7, 0.92, uCloud.x)) * smoothstep(0.02, 0.09, uKeyDir.y);
  if (uCloud.x > 0.01 && gaps > 0.0) {
    float slant = 1.0 / max(uKeyDir.y, 0.05);
    vec2 ground = vec2(en.x, -en.y) * 0.001;
    float depth = 0.0;
    const int N = 5;
    for (int i = 0; i < N; i++) {
      float hn = (float(i) + 0.5) / float(N);
      float h = uCloud.y + hn * uCloud.z;
      vec2 p = ground + uKeyDir.xz * slant * h;
      depth += cloudDensity(vec3(p.x, h, p.y), hn, 0);
    }
    light = mix(1.0, exp(-depth / float(N) * uCloud.z * slant * 9.0), gaps);
  }
  outColor = vec4(texture(tGlowSource, vUv).r, light, 0.0, 1.0);
}
