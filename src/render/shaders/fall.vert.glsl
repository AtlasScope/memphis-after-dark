// Rain and snow in a box that follows the camera and wraps around it.
#include <mad_lightmap>
#include <mad_vertex>
in vec4 aSeed;
uniform vec3 uFall;     // velocity, m/s
uniform float uSnowing, uPixel, uNight, uFloor; // uFloor: height of the ground under the camera
out vec2 vP;
out vec4 vC;
const float BOX = 46.0;
void main() {
  vec3 v = uFall * (0.85 + 0.3 * aSeed.w);
  vec3 p = aSeed.xyz * BOX + v * uTime;
  if (uSnowing > 0.5) p.xz += vec2(sin(uTime * 1.3 + aSeed.w * 40.0), cos(uTime * 1.1 + aSeed.x * 40.0)) * 0.35;
  p = mod(p - uCam, BOX) - BOX * 0.5 + uCam;
  float d = length(p - uCam);
  vec3 dir = normalize(v), side = normalize(cross(p - uCam, dir));
  float w = max(uSnowing > 0.5 ? 0.011 : 0.0022, d * uPixel * 0.6);
  vec3 up = uSnowing > 0.5 ? normalize(cross(side, p - uCam)) : dir;
  float len = uSnowing > 0.5 ? w * 2.0 : 0.15 + 0.13 * aSeed.y;
  vec3 q = p + side * position.x * w + up * (position.y - 0.5) * len;
  gl_Position = toClip(q);
  vP = vec2(position.x, position.y * 2.0 - 1.0);
  float thin = uSnowing > 0.5 ? min(1.0, 0.011 / w) : min(1.0, 0.0022 / w);
  vec3 lm = lightMapAt(p.xz);
  // Street lamps shine down: above their heads the rain falls in the dark.
  float below = exp(-max(p.y - uFloor - 7.0, 0.0) / 4.0);
  vec3 sky = skyIrradiance(vec3(0.0, 1.0, 0.0)), lamps = (lm.r * uLampLevel * uLampColor * 2.0 + lm.g * uWarmLevel) * uExposure * powerAt(p.xz) * below;
  // By day a drop differs little from what is behind it; at night the lamps pick it out.
  float a = (uSnowing > 0.5 ? 0.85 : mix(0.15, 0.30, uNight)) * thin * smoothstep(0.6, 2.5, d) * (1.0 - smoothstep(BOX * 0.32, BOX * 0.5, d));
  // A flake is white. A drop shows its surroundings upside down: the sky, and of a lamp no more than a spark as it falls past.
  float spark = 0.05 + 0.5 * pow(fract(aSeed.w * 91.7), 9.0);
  vC = uSnowing > 0.5 ? vec4((sky + lamps) / PI * 0.9, a) : vec4((sky * 0.55 + lamps * spark) / PI, a);
}
