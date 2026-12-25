// Glowing lines for the lens: one instanced quad per segment, a constant number of pixels wide.
#include <mad_vertex>
in vec4 aStart;  // east, up, south; metres along the path or seconds of the day
in vec4 aEnd;
in vec2 aStyle;  // weight 0..1, phase 0..1
uniform float uPixel, uWidth;
uniform vec2 uView; // drawing size in pixels
out float vAlong;
out float vSide;
flat out vec2 vStyle;
out vec3 vEnds; // how far past the first and the last point, 0..1 over the overlap; times w, to be straight on the screen
void main() {
  vec4 a = viewMatrix * vec4(bend(aStart.xyz), 1.0);
  vec4 b = viewMatrix * vec4(bend(aEnd.xyz), 1.0);
  float ta = 0.0, tb = 1.0;
  float near = -1.5;
  if (a.z > near && b.z > near) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  if (a.z > near) ta = (near - a.z) / (b.z - a.z);
  if (b.z > near) tb = (near - a.z) / (b.z - a.z);
  vec4 ca = projectionMatrix * mix(a, b, ta), cb = projectionMatrix * mix(a, b, tb);
  vec2 pa = ca.xy / ca.w * uView, pb = cb.xy / cb.w * uView;
  vec2 d = pb - pa;
  d /= max(length(d), 1e-4);
  bool end = position.x > 0.0;
  vec4 c = end ? cb : ca;
  float w = uWidth * (0.6 + 0.7 * aStyle.x);
  vec2 off = vec2(-d.y, d.x) * position.y * w + d * position.x * w * 0.5;
  c.xy += off / uView * c.w;
  gl_Position = c;
  float len = length(pb - pa), x = end ? len + 0.5 * w : -0.5 * w;
  vEnds = vec3(vec2(x, x - len) / w + 0.5, 1.0) * c.w;
  vAlong = mix(aStart.w, aEnd.w, end ? tb : ta);
  vSide = position.y;
  vStyle = aStyle;
}
