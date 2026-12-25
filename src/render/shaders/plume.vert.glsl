#include <mad_common>
#include <mad_vertex>
// plume.shape.glsl goes before this. A sleeve of rings around the steam above one bank of fans. The picture is made in the fragment shader.
// position: angle around (0..1), way up (0..1), 0 on the axis for the caps
in vec4 aAt;
in vec4 aGrid;
in vec4 aFlow;
in vec4 aMore;
in vec4 aLook;
in vec4 aMix;
uniform float uInside; // this call draws the plumes that hold the camera, or all others
out vec3 vWorld;
void main() {
  vAt = aAt; vGrid = aGrid; vFlow = aFlow; vMore = aMore; vLook = aLook; vMix = aMix;
  float u = max(length(uDrift), 0.5), jet = aFlow.y * aAt.w / (0.333 + u / aFlow.y);
  vRise = vec2(3.0 * jet * jet / u, 4.0 * aFlow.z * aFlow.z * aFlow.z);
  float h = aFlow.w * pow(position.y, 1.6);
  vec2 wind = plumeWind(), across = vec2(-wind.y, wind.x);
  vec2 along = vec2(sin(aFlow.x), -cos(aFlow.x)), side = vec2(-along.y, along.x);
  float a = position.x * 6.2831853;
  vec2 d = wind * cos(a) + across * sin(a);
  vec2 half_ = max(aGrid.xy - 1.0, 0.0) * 0.5 * aGrid.zw;
  float m = plumeSlope(h), r = plumeRadius(h) * 1.5;
  vec2 rim = wind * cos(a) * r * sqrt(1.0 + m * m) + across * sin(a) * r;
  rim += along * half_.x * sign(dot(d, along)) + side * half_.y * sign(dot(d, side));
  vec2 xz = aAt.xz + uDrift * plumeAge(h) + rim * position.z;
  vWorld = vec3(xz.x, aAt.y + h - 0.5, xz.y);
  bool gone = abs(floor(aLook.w) - uInside) > 0.5 || aMore.z <= 0.0;
  gl_Position = gone ? vec4(2.0, 2.0, 2.0, 1.0) : toClip(vWorld);
}
