#ifndef MAD_VERTEX
#define MAD_VERTEX
// World position to clip space, with the drop of the horizon over distance.
// Every world-space vertex shader ends with `gl_Position = toClip(world);`
uniform vec3 uBendCenter;
vec3 bend(vec3 w) { vec2 d = w.xz - uBendCenter.xz; w.y -= dot(d, d) * 6.73e-8; return w; }
vec4 toClip(vec3 world) { return projectionMatrix * viewMatrix * vec4(bend(world), 1.0); }
#endif
