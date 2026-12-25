#include <mad_vertex>
in vec4 aPos;   // quantised position, window pattern
in vec4 aNrm;
in vec4 aCol;   // sRGB colour 0..1, material id / 255
in vec4 aGlow;  // luminance code, program, occlusion, height of the ground under this part
in vec2 aUv;
uniform vec4 uQuant; // origin xyz, metres per step
uniform float uGround; // height of the ground the model stands on, where the part does not say
uniform float uCell;   // far away: edge of the cells in which corners are gathered, in steps, see meshes.decode.ts; near by 0
uniform vec3 uCam;
#ifdef INSTANCED
in vec4 iPlace; // position, heading (radians clockwise from north)
in vec4 iPose;  // pitch, roll, scale, state bits
in vec4 iTint;  // linear paint colour, seed
#endif
out vec3 vWorld;
out vec3 vNormal;
out vec3 vColor;
out vec2 vUv;
out float vHeight;
out vec2 vShine;       // luminance kcd/m2, openness
flat out ivec3 vKind; // material, window pattern, program
flat out vec4 vInst;  // paint, seed
flat out int vState;
void main() {
  vec3 q = aPos.xyz;
  // Bright things stay whole and where they are.
  if (uCell > 0.0 && aGlow.x < 149.5) q = (floor((q + 0.5) / uCell) + 0.5) * uCell;
  vec3 p = q * uQuant.w + uQuant.xyz;
  vec3 n = vec3(aNrm.x, 1.0 - abs(aNrm.x) - abs(aNrm.y), aNrm.y);
  float t = max(-n.y, 0.0);
  n.x += n.x >= 0.0 ? -t : t;
  n.z += n.z >= 0.0 ? -t : t;
  n = normalize(n);
  vInst = vec4(1.0);
  vState = 1;
#ifdef INSTANCED
  float cp = cos(iPose.x), sp = sin(iPose.x), cr = cos(iPose.y), sr = sin(iPose.y), cy = cos(iPlace.w), sy = sin(iPlace.w);
  p *= iPose.z;
  // Models face -Z: roll about the length, pitch the nose up, then turn to the heading.
  p.xy = vec2(p.x * cr + p.y * sr, -p.x * sr + p.y * cr); n.xy = vec2(n.x * cr + n.y * sr, -n.x * sr + n.y * cr);
  p.yz = vec2(p.y * cp - p.z * sp, p.y * sp + p.z * cp); n.yz = vec2(n.y * cp - n.z * sp, n.y * sp + n.z * cp);
  p.xz = vec2(p.x * cy - p.z * sy, p.x * sy + p.z * cy); n.xz = vec2(n.x * cy - n.z * sy, n.x * sy + n.z * cy);
  vHeight = p.y;
  vec3 w = p + iPlace.xyz;
  vInst = iTint;
  vState = int(iPose.w + 0.5);
#else
  vec3 w = (modelMatrix * vec4(p, 1.0)).xyz;
  n = normalize(mat3(modelMatrix) * n);
  vHeight = w.y - (aGlow.w > 0.5 ? modelMatrix[3].y + aGlow.w * 0.5 - 32.5 : uGround);
#endif
  vWorld = w;
  vNormal = n;
  vColor = aCol.rgb;
  vUv = aUv / 32.0;
  vShine = vec2(aGlow.x > 0.5 ? pow(10.0, (aGlow.x - 1.0) / 254.0 * 6.0 - 5.0) : 0.0, 1.0 - aGlow.z / 255.0);
  vKind = ivec3(int(aCol.a * 255.0 + 0.5), int(aPos.w + 0.5), int(aGlow.y + 0.5));
  gl_Position = toClip(w);
#ifndef INSTANCED
  if (uCell > 0.0) {
    // A sign and the wall behind it may now share their cells. So each face keeps the depth of the plane in which it lay:
    // the corner slides along the line of sight, which is not seen, until it meets that plane.
    vec3 sight = normalize(w - uCam);
    float facing = dot(sight, n);
    vec3 moved = mat3(modelMatrix) * ((aPos.xyz - q) * uQuant.w);
    float slide = dot(moved, n) / (facing < 0.0 ? min(facing, -0.15) : max(facing, 0.15));
    vec4 there = toClip(w + sight * slide);
    gl_Position.z = there.z / there.w * gl_Position.w;
  }
#endif
}
