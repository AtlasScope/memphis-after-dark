void main() {
  vec3 p = position;
  vec3 n = facing();
#ifdef CAR
  couple(p, n);
#else
  turnGlobe(p, n, true, vec3(viewMatrix[0].z, viewMatrix[1].z, viewMatrix[2].z));
#endif
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
