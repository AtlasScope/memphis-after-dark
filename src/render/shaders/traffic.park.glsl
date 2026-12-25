// Finds the car on a stall. The same as src/world/traffic/stay.ts.
uniform highp usampler2D tPick;
uniform highp sampler2D tStalls, tKinds;
uniform vec4 uFull[11]; // how full, change during a fade, share of the stay that has passed, share that a fade takes
uniform vec4 uTurn[11]; // number of the stay, share by which stalls differ, share between two cars
uniform vec3 uFrom;     // where the camera was when the cars near it were given bodies
uniform float uNear;

uint hash32(uint x) { x = (x ^ (x >> 16)) * 0x45d9f3bu; x = (x ^ (x >> 16)) * 0x45d9f3bu; return x ^ (x >> 16); }

struct Stander { vec3 at; float heading, pitch, shown; uint car; };

Stander stand() {
  Stander s;
  s.shown = 0.0; s.at = vec3(0.0); s.heading = 0.0; s.pitch = 0.0; s.car = 0u;
  uint e = texelFetch(tPick, ivec2((gl_InstanceID >> 4) & 255, gl_InstanceID >> 12), 0).r;
  int k = gl_InstanceID & 15;
  if (k > int(e >> 24)) return s;
  int i = int(e & 0xffffffu) + k;
  vec4 p = texelFetch(tStalls, ivec2(i & 1023, i >> 10), 0);
  uint code = uint(abs(p.w)), use = code >> 20;
  uint h = hash32(floatBitsToUint(p.x) ^ (floatBitsToUint(p.z) * 73856093u));
  vec4 full = uFull[use], turn = uTurn[use];
  float z = full.z + turn.y * float(h & 65535u) / 65536.0, over = step(1.0, z), x = z - over;
  uint g = hash32(h ^ ((uint(turn.x + over) & 65535u) * 19349663u));
  float share = min(1.0, min(x, 1.0 - turn.z - x) / full.w);
  float q = 0.6 * (float((code >> 15) & 31u) + 0.5) / 32.0 + 0.4 * float(g & 65535u) / 65536.0;
  float rank = q < 0.4 ? q * q / 0.48 : q < 0.6 ? (q - 0.2) / 0.6 : 1.0 - (1.0 - q) * (1.0 - q) / 0.48;
  s.shown = clamp(min(share, (full.x - rank) / full.y), 0.0, 1.0);
  s.car = hash32(g ^ 0x9e3779b9u);
  s.heading = float(code & 1023u) / 1024.0 * 6.2831853;
  s.pitch = (float((code >> 10) & 31u) - 16.0) / 100.0;
  s.at = p.xyz;
  // One in eight stands the other way round, but not at a kerb (a negative number), and nobody exactly in the middle
  if (((s.car >> 12) & 7u) == 0u && p.w > 0.0) { s.heading += 3.14159265; s.pitch = -s.pitch; }
  vec2 off = vec2(float((s.car >> 15) & 63u), float((s.car >> 21) & 63u)) / 63.0 - 0.5;
  s.at.xz += vec2(sin(s.heading), -cos(s.heading)) * off.x * 0.7 + vec2(cos(s.heading), sin(s.heading)) * off.y * 0.3;
  s.heading += (float(s.car >> 27) / 31.0 - 0.5) * 0.05;
  return s;
}
