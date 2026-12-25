// The lamp globes over the walkway to Mud Island. Only half of each ball is built, and it always turns toward whoever
// looks at it, be it the eye or the light: a round outline without spending triangles on the side nobody sees.
in vec4 aNormal; // octahedral normal, place between lower and upper chord (x 127, 0 outside the shows), open sky
in vec4 aLook;   // material and channel, paint or lane layout, lamp light, height above ground in quarter metres
const float BALL = 0.21; // metres, as in pipeline/models/bridges/mud.py
vec3 facing() {
  vec3 n = vec3(aNormal.x, 1.0 - abs(aNormal.x) - abs(aNormal.y), aNormal.y);
  float t = max(-n.y, 0.0);
  n.x += n.x >= 0.0 ? -t : t;
  n.z += n.z >= 0.0 ? -t : t;
  return normalize(n);
}
/** eye: from the ball toward whoever looks. The middle of a ball lies on a grid of five centimetres, so that rounding
 *  leaves no dents in it. */
void turnGlobe(inout vec3 p, inout vec3 n, bool parallel, vec3 eye) {
  if ((int(aLook.x + 0.5) & 15) != 12) return;
  vec3 o = floor((p - n * BALL) * 20.0 + 0.5) / 20.0;
  vec3 z = normalize(parallel ? eye : eye - o);
  vec3 x = normalize(abs(z.y) < 0.9 ? vec3(z.z, 0.0, -z.x) : vec3(0.0, -z.z, z.y));
  n = x * n.x + cross(z, x) * n.y + z * n.z;
  p = o + n * BALL;
}
