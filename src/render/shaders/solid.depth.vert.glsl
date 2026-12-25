in vec4 aPos;
uniform vec4 uQuant;
uniform float uCell; // as in solid.vert.glsl
in vec4 aNrm;
#ifdef INSTANCED
in vec4 iPlace;
in vec4 iPose;
#endif
void main() {
  vec3 q = aPos.xyz;
  if (uCell > 0.0) q = (floor((q + 0.5) / uCell) + 0.5) * uCell;
  vec3 p = q * uQuant.w + uQuant.xyz;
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
  vec4 seen = viewMatrix * vec4(w, 1.0);
#ifndef INSTANCED
  if (uCell > 0.0) {
    // Each face keeps the plane in which it lay, or it would shade itself: see solid.vert.glsl.
    vec3 n = vec3(aNrm.x, 1.0 - abs(aNrm.x) - abs(aNrm.y), aNrm.y);
    float t = max(-n.y, 0.0);
    n.x += n.x >= 0.0 ? -t : t;
    n.z += n.z >= 0.0 ? -t : t;
    n = mat3(viewMatrix) * mat3(modelMatrix) * normalize(n);
    vec3 moved = mat3(viewMatrix) * mat3(modelMatrix) * ((aPos.xyz - q) * uQuant.w);
    seen.z += dot(moved, n) / (n.z < 0.0 ? min(n.z, -0.15) : max(n.z, 0.15));
  }
#endif
  gl_Position = projectionMatrix * seen;
}
