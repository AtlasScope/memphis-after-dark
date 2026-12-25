// The shells in the air, one row each, as src/world/Fireworks.ts writes them.
uniform highp sampler2D tShells;
uniform float uNow;  // seconds, on the clock the rows count by
uniform vec2 uGale;  // wind where they burst, metres a second towards east and south
uniform float uCalm; // 1 for visitors who asked for less motion: nothing blinks or flashes

struct Shell {
  vec3 burst;
  float age;      // seconds since it burst, negative on the way up
  vec3 mortar;
  float rise;     // seconds it takes to get there
  float reach;    // how far its stars get, metres
  float life;     // how long they burn, seconds
  int kind;       // KINDS in Fireworks.ts
  float seed;
  vec3 color;     // of its stars, strongest channel 1
  float strength; // against a red star
  vec3 second;    // what they turn into or hold inside
  float count;    // of stars, the rising shell itself included
  float smoke;    // share of its smoke that is drawn
  float each;     // light of one star, when a few stand for many
};
Shell shellAt(float row) {
  int y = int(row + 0.5);
  vec4 a = texelFetch(tShells, ivec2(0, y), 0), b = texelFetch(tShells, ivec2(1, y), 0), c = texelFetch(tShells, ivec2(2, y), 0);
  vec4 d = texelFetch(tShells, ivec2(3, y), 0), e = texelFetch(tShells, ivec2(4, y), 0), f = texelFetch(tShells, ivec2(5, y), 0);
  return Shell(a.xyz, uNow - a.w, b.xyz, b.w, c.x, c.y, int(c.z + 0.5), c.w, d.rgb, d.w, e.rgb, e.w, f.x, f.y);
}
vec3 toward(float k, float seed) { // a direction, evenly spread
  vec2 h = hash22(vec2(k * 1.37 + 3.1, seed * 0.37 + 11.7));
  float y = h.x * 2.0 - 1.0, a = h.y * 6.2831853, r = sqrt(1.0 - y * y);
  return vec3(r * cos(a), y, r * sin(a));
}
/** What the air leaves of a light. */
vec3 airBetween(vec3 w, float d) {
  float airM = layerDepth(uCam.y, w.y, uHaze.y, d) * uHaze.x + layerDepth(uCam.y - uFog.x, w.y - uFog.x, uHaze.w, d) * uHaze.z;
  return exp(-(vec3(7.87e-6, 14.59e-6, 30.25e-6) * d + airM));
}
