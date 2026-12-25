in vec2 vP;
in vec3 vCol;
out vec4 outColor;
void main() { outColor = vec4(vCol * exp(-dot(vP, vP) * 1.6), 1.0); }
