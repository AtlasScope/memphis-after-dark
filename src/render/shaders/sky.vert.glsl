uniform mat4 uInvViewProj;
out vec3 vDir;
void main() {
  vec4 a = uInvViewProj * vec4(position.xy, 0.5, 1.0);
  vDir = a.xyz / a.w - cameraPosition;
#ifdef USE_REVERSED_DEPTH_BUFFER
  gl_Position = vec4(position.xy, 0.0, 1.0);
#else
  gl_Position = vec4(position.xy, 1.0, 1.0);
#endif
}
