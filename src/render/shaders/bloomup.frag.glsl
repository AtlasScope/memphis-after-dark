uniform sampler2D tSrc;
uniform sampler2D tBase;
uniform vec2 uTexel;
uniform float uSpread;
in vec2 vUv;
out vec4 outColor;
void main() {
  vec2 o = uTexel;
  vec3 c = texture(tSrc, vUv).rgb * 4.0;
  c += (texture(tSrc, vUv + vec2(o.x, 0.)).rgb + texture(tSrc, vUv - vec2(o.x, 0.)).rgb + texture(tSrc, vUv + vec2(0., o.y)).rgb + texture(tSrc, vUv - vec2(0., o.y)).rgb) * 2.0;
  c += texture(tSrc, vUv + o).rgb + texture(tSrc, vUv - o).rgb + texture(tSrc, vUv + vec2(o.x, -o.y)).rgb + texture(tSrc, vUv + vec2(-o.x, o.y)).rgb;
  outColor = vec4(mix(texture(tBase, vUv).rgb, c / 16.0, uSpread), 1.0);
}
