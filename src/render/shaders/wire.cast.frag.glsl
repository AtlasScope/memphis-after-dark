in float vRun;
flat in float vKeep;
out vec4 outColor;
void main() {
  if (fract(floor(vRun) * 0.618034) > vKeep) discard;
  outColor = vec4(1.0);
}
