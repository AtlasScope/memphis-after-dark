#include <mad_sky>
// Glass of the passenger terminal. It shows what stands behind it, a little darker, and mirrors the sky below the edge of the
// roof. The bronze bars between the panes are drawn here as well, for a viewer at any distance.
in vec3 vWorld;
in vec2 vAt;       // panes along the wall, height
flat in vec2 vFace; // where the wall faces, east and south
uniform float uLampOn;
out vec4 outColor;

/** Share of a pixel, px metres wide, that a bar of width w covers at a distance d from its middle. */
float covers(float d, float w, float px) { return saturate((w * 0.5 - abs(d)) / px + 0.5) * min(1.0, w / px + 0.2); }

void main() {
  vec3 V = normalize(uCam - vWorld), N = vec3(vFace.x, 0.0, vFace.y);
  if (dot(N, V) < 0.0) N = -N;
  float nv = max(dot(N, V), 0.02);
  // Bars every metre and a half and at two heights. They stand out from the glass, so they look wider from the side.
  const float pane = 1.55;
  vec2 px = max(vec2(fwidth(vAt.x) * pane, fwidth(vAt.y)), 1e-4);
  float wide = 0.08 + 0.13 * min(sqrt(max(1.0 - nv * nv, 0.0)) / nv, 6.0);
  float bar = mix(covers((fract(vAt.x + 0.5) - 0.5) * pane, wide, px.x), wide / pane, smoothstep(0.5, 1.0, px.x / pane));
  bar = max(bar, max(covers(vAt.y - 44.8, 0.12, px.y), covers(vAt.y - 47.5, 0.12, px.y)));
  // What it mirrors: the sky, and above it the underside of the roof with the light of its lamps.
  float schlick = 0.04 + 0.96 * pow(max(1.0 - nv, 0.0), 5.0), F = 2.0 * schlick / (1.0 + schlick);
  vec3 R = reflect(-V, N), gold = vec3(1.32, 0.97, 0.36) * uLampOn * uExposure;
  float edge = (51.6 - vAt.y) / (vFace.y < -0.5 ? 22.0 : 8.0), rise = R.y / max(length(R.xz), 1e-3);
  vec3 below = skyIrradiance(vec3(0.0, -1.0, 0.0)) * 0.2 + gold * 0.004;
  vec3 mirror = mix(envRadiance(R, 0.04), below, smoothstep(edge - 0.12, edge + 0.12, rise));
  vec3 frame = (skyIrradiance(N) * 0.4 / PI + gold * 0.0045 * exp(-abs(vAt.y - 47.4) / 2.5)) * vec3(0.040, 0.034, 0.027) * PI;
  vec3 haze = applyAtmosphere(vec3(0.0), vWorld), clear = max(applyAtmosphere(vec3(1.0), vWorld) - haze, 0.0);
  outColor = vec4(mix(mirror * F * clear, applyAtmosphere(frame, vWorld), bar), mix(1.0 - 0.66 * (1.0 - F), 1.0, bar));
}
