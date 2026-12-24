in vec4 aPos;
uniform vec4 uQuant;
#ifdef INSTANCED
in vec4 iPlace;
in vec4 iPose;
#endif
void main() {
  vec3 p = aPos.xyz * uQuant.w + uQuant.xyz;
#ifdef INSTANCED
  float cp = cos(iPose.x), sp = sin(iPose.x), cr = cos(iPose.y), sr = sin(iPose.y), cy = cos(iPlace.w), sy = sin(iPlace.w);
  p *= iPose.z;
  p.xy = vec2(p.x * cr + p.y * sr, -p.x * sr + p.y * cr);
  p.yz = vec2(p.y * cp - p.z * sp, p.y * sp + p.z * cp);
  p.xz = vec2(p.x * cy - p.z * sy, p.x * sy + p.z * cy);
  vec3 w = p + iPlace.xyz;
#else
  vec3 w = (modelMatrix * vec4(p, 1.0)).xyz;
#endif
  gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
}
