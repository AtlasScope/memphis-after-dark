// Turns relief and tone into what the ground shader reads: slope (RG), tone around one half (B), height (A).
precision highp float;
uniform sampler2D tRelief;
uniform float uMetres; // width of one tile
in vec2 vUv;
out vec4 outColor;
void main() {
  float px = 1.0 / float(textureSize(tRelief, 0).x);
  vec4 c = textureLod(tRelief, vUv, 0.0);
  float l = textureLod(tRelief, vUv - vec2(px, 0.0), 0.0).r, r = textureLod(tRelief, vUv + vec2(px, 0.0), 0.0).r;
  float d = textureLod(tRelief, vUv - vec2(0.0, px), 0.0).r, u = textureLod(tRelief, vUv + vec2(0.0, px), 0.0).r;
  vec2 slope = vec2(r - l, u - d) / (2.0 * px * uMetres);
  vec2 mean = textureLod(tRelief, vec2(0.5), 12.0).rg;
  outColor = vec4(clamp(slope * 0.25 + 0.5, 0.0, 1.0), clamp(0.5 * c.g / mean.g, 0.0, 1.0), clamp(0.5 * c.r / max(mean.r, 1e-5), 0.0, 1.0));
}
