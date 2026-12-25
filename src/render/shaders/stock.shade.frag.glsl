// How much of the sky a car hides from the ground, taken as an endless box over it. Laid over the picture as black with a
// share. Without this, trains hover whenever no sun draws a shadow.
#include <mad_surface>
in vec2 vAt;
in vec3 vWorld;
flat in vec4 vSize;
flat in vec4 vMore;
out vec4 outColor;

/** Share of the sky between the zenith and an edge `x` metres aside and `h` metres up. */
float upTo(float x, float h) { return x / sqrt(x * x + h * h); }
/** Share hidden by a box of half width w: from below its floor closes the view, from beside it the wall as well. */
float hidden(float x, float w, float low, float high) { return 0.5 * (upTo(x + w, low) - upTo(x - w, x > w ? high : low)); }

void main() {
  if (vWorld.y < uClipY) discard;
  float x = abs(vAt.x), y = abs(vAt.y), l = vSize.x, w = vSize.y, low = vSize.z, high = vMore.x;
  float a = hidden(x, w, low, high) * hidden(y, l, low, high);
  a *= (1.0 - smoothstep(w + 1.5, w + 5.0, x)) * (1.0 - smoothstep(l + 0.4, l + 2.5, y));
  // Wheels and their frames shut out the rest.
  a = max(a, 0.93 * (1.0 - smoothstep(w - 0.7, w + 0.25, x)) * (1.0 - smoothstep(1.0, 2.3, abs(y - vMore.y))));
  // The sun does not care about the sky: where it reaches, the shade is weak.
  float from = vAt.x + vMore.z * low, to = vAt.x + vMore.z * high;
  float clear = vMore.w * smoothstep(-0.25, 0.15, max(min(from, to) - w, -w - max(from, to)));
  vec4 lt = lightTexel(vWorld.xz);
  float soft = luma(skyIrradiance(vec3(0.0, 1.0, 0.0))) * lt.a + luma(lampLight(lt) + warmLight(lt) * vec3(1.0, 0.78, 0.52)) * uExposure;
  float hard = luma(uKeyColor) * uCloudShadow * max(uKeyDir.y, 0.0) * uExposure * clear;
  a *= vSize.w * soft / max(soft + hard, 1e-6);
  outColor = vec4(applyAtmosphere(vec3(0.0), vWorld) * a, a);
}
