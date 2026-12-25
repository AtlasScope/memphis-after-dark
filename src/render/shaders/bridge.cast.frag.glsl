in float vAlong;
flat in float fKeep;
out vec4 o;
void main() {
  if (fract(floor(vAlong) * 0.618034) > fKeep) discard;
  o = vec4(1.0);
}
