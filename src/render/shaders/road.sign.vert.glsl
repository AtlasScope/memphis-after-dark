// Signals, stop signs and street names close to the camera. What burns stands in tPhase, see src/world/roads/Signs.ts.
#include <mad_vertex>
in vec4 aNormal;  // w: height above the walk / 8 m
in vec2 aUv;
in vec2 aSignal;  // texel of the light that this part shows, and its paint
uniform sampler2D tPhase;
out vec3 vWorld;
out vec3 vNormal;
out vec2 vUv;
out float vFoot;
flat out ivec2 vPaint; // paint, 1 for the arrows of a left turn
flat out vec4 vLit;    // how brightly red, yellow and green burn; for people: walk, and the seconds left
void main() {
  vec3 w = (modelMatrix * vec4(position, 1.0)).xyz;
  int k = int(aSignal.x + 0.5);
  ivec2 at = ivec2(k % 256, k / 256);
  vPaint = ivec2(int(aSignal.y + 0.5), k & 1);
  vLit = texelFetch(tPhase, at, 0);
  if (vPaint.x == 8) vLit = vec4(vLit.a, texelFetch(tPhase, at + ivec2(1, 0), 0).a * 255.0, 0.0, 0.0);
  vWorld = w;
  vNormal = aNormal.xyz;
  vFoot = aNormal.w * 8.0;
  vUv = aUv;
  gl_Position = toClip(w);
}
