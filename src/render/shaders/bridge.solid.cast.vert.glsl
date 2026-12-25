void main() {
  vec3 p = position;
#ifdef CAR
  vec3 n = vec3(0.0);
  couple(p, n);
#endif
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
