#ifdef CAR
in vec4 iCar;
#endif
void main() {
  vec3 p = position;
#ifdef CAR
  float c = cos(iCar.w), s = sin(iCar.w);
  p = vec3(p.x * c - p.z * s, p.y, p.x * s + p.z * c) + iCar.xyz;
#endif
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
