// The ground under a car and a few metres around it, as a flat piece in the car's own axes.
#include <mad_vertex>
in vec4 aPlace; // ground below its middle, heading
in vec4 aSize;  // half its length, half its width, height of its floor, strength
in vec3 aMore;  // height of its roof, rise of the track, metres from the middle to each truck
uniform vec3 uCam, uKeyDir;
out vec2 vAt;            // metres to the right and ahead of the middle
out vec3 vWorld;
flat out vec4 vSize;
flat out vec4 vMore;     // height of the roof, metres to the trucks, how far a ray of the sun shifts sideways for each metre up, whether it comes from above at all
void main() {
  vAt = position.xy * (aSize.yx + vec2(5.0, 2.5));
  float c = cos(aPlace.w), s = sin(aPlace.w);
  vec3 w = aPlace.xyz + vec3(vAt.x * c + vAt.y * s, vAt.y * aMore.y, vAt.x * s - vAt.y * c);
  vWorld = w;
  vSize = aSize;
  vMore = vec4(aMore.x, aMore.z, (uKeyDir.x * c + uKeyDir.z * s) / max(uKeyDir.y, 0.02), step(0.02, uKeyDir.y));
  // Nearer to the eye on the same line of sight: ballast is not as flat as this piece.
  vec3 view = uCam - w;
  float d = max(length(view), 0.01);
  gl_Position = toClip(w + view / d * min(0.12 + 0.018 * d, 2.2));
}
