#include <mad_common>
uniform sampler2D tEnvMap;
in vec2 vUv;
out vec4 outColor;
vec3 octDecode(vec2 f) {
  f = f * 2.0 - 1.0;
  vec3 n = vec3(f.x, 1.0 - abs(f.x) - abs(f.y), f.y);
  float t = saturate(-n.y);
  n.x += n.x >= 0.0 ? -t : t;
  n.z += n.z >= 0.0 ? -t : t;
  return normalize(n);
}
void main() {
  vec3 n = octDecode(vUv);
  vec3 t = normalize(cross(abs(n.y) < 0.95 ? vec3(0, 1, 0) : vec3(1, 0, 0), n));
  vec3 b = cross(n, t);
  vec3 s = vec3(0.0);
  const int N = 72;
  for (int i = 0; i < N; i++) {
    float u = (float(i) + 0.5) / float(N);
    float ph = float(i) * 2.399963;
    float r = sqrt(u);
    vec3 d = t * (r * cos(ph)) + b * (r * sin(ph)) + n * sqrt(1.0 - u);
    vec2 uv = vec2(fract(atan(d.x, -d.z) / (2.0 * PI)), asin(clamp(d.y, -1.0, 1.0)) / PI + 0.5);
    s += textureLod(tEnvMap, uv, 3.0).rgb;
  }
  outColor = vec4(s * PI / float(N), 1.0);
}
