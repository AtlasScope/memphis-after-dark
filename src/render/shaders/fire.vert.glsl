#include <mad_vertex>
// Fire in the open, the light of a furnace behind its louvres, dust under a spout: upright pictures in one call. They turn to
// the camera, except an opening in a wall. None is ever drawn thinner than a pixel; it gets paler instead.
in vec4 aAt;    // foot, kind: 0 flame, 1 opening in a wall, 2 cloud, 3 fume lit from below
in vec4 aSize;  // height, width, lean to the east and to the south per metre of height
in vec4 aLook;  // luminance in kcd/m2 or density, seed, colour 0..1, heading of an opening
                // (seed of fume: metres to the south of the middle of its row, so that a row of pictures shares one cloud)
uniform vec3 uCam;
uniform float uPixel;
out vec3 vWorld;
out vec2 vAt;          // across -1..1, up 0..1
out vec2 vRow;         // metres to the right and up from the middle of a row of fume
flat out vec4 vFire;   // kind, strength, seed, colour
flat out vec4 vSize;   // height, width, one pixel in metres, share of a pixel that is covered
void main() {
  vec3 foot = aAt.xyz, axis = normalize(vec3(aSize.z, 1.0, aSize.w)), side;
  float tall = aSize.x, wide = aSize.y, d = distance(foot + axis * tall * 0.5, uCam), px = max(d * uPixel, 1e-4);
  vec3 rise;
  if (aAt.w > 0.5 && aAt.w < 1.5) {
    side = vec3(cos(aLook.w), 0.0, sin(aLook.w));
    rise = vec3(0.0, 1.0, 0.0);
  } else {
    // Seen from above, a flame is short and round.
    vec3 V = normalize(foot + axis * tall * 0.5 - uCam);
    float along = dot(axis, V);
    vec3 up = axis - V * along;
    float l = max(length(up), 1e-3);
    up /= l;
    side = cross(V, up);
    tall = tall * l + wide * 0.8 * abs(along);
    rise = up;
  }
  float w = max(wide, px * 1.6), h = max(tall, px * 1.6);
  vec3 at = foot + side * position.x * w * 0.5 + rise * (position.y * h - (h - tall) * 0.5);
  vWorld = at;
  vAt = position.xy;
  vRow = vec2(dot(at - foot + vec3(0.0, 0.0, aLook.y), side), at.y - foot.y);
  vFire = vec4(aAt.w, aLook.xyz);
  vSize = vec4(h, w, px, wide * tall / (w * h));
  gl_Position = toClip(at);
}
