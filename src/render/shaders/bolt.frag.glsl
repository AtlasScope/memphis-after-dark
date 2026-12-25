precision highp float;
in vec2 vP;
in vec3 vL;
out vec4 outColor;
void main() { outColor = vec4(vL * exp(-3.2 * vP.x * vP.x), 0.0); }
