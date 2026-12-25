// Sprays of twigs with their leaves: small pictures that keep to their branch and turn about it to the eye.
uniform highp usampler2D tSpray;
uniform float uGloss[MODELS];
out vec4 vUv;          // place in the card, coverage, height
flat out vec4 vL;      // direction of the light in the card's axes; leaves kept
out vec4 vThrough, vAdd; // air; w: flowers sit all along the twigs; height
out vec3 vE, vSun;
out vec4 vN;           // outward direction in the card's axes; gloss
flat out vec4 vLeaf;   // colour; how much a pixel full of them covers
flat out vec4 vTwigs;  // colour of the wood; a number for each spray
flat out vec4 vFlower; // colour; whether this spray ends in flowers

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  uint k = uint(gl_VertexID >> 2);
  uint place = aBlock.z + k;
  if (place >= aBlock.w) return;
  Tree t = treeAt(aBlock.x);
  float fade = nearFade(t);
  if (fade <= 0.003) return;
  uint i = aBlock.y + k;
  uvec4 q = texelFetch(tSpray, ivec2(i & 2047u, i >> 11u), 0);
  uint kind = q.y >> 24u;
  bool ball = kind == 28u, needles = kind >= 16u && kind < 20u; // mistletoe, only where it grows; pine
  if (ball && t.mist < 0.5) return;
  mat3 m = stand(t);
  vec3 scale = t.scale.xyx, p = placeOf(q.x, q.y);
  vec3 along = normalize(m * (octDecode(q.z & 255u, (q.z >> 8u) & 255u) * scale));
  vec3 outward = normalize(m * octDecode((q.z >> 16u) & 255u, q.z >> 24u));
  float open = float(q.w & 255u) / 255.0, hue = float((q.w >> 8u) & 255u) / 255.0, total = float(q.w >> 16u);
  // Fewer cards further away, each a little larger; the last ones shrink to nothing instead of vanishing.
  float share = float(aBlock.w) / total;
  float last = ball ? 1.0 : saturate((float(aBlock.w) - float(place)) / (0.14 * float(aBlock.w)) + step(0.999, share));
  float len = float((q.y >> 16u) & 255u) / 100.0 * mix(1.0, sqrt(t.scale.x * t.scale.y), 0.55) * (ball ? 1.0 : min(pow(share, -0.46), 2.3) * last);
  vec4 leaf = foliage(t), bloom = blossom(t);
  float flex = flexAt(t, p);
  vec3 w = blown(t, t.foot + m * (p * scale), flex);
  // Sprays give way to whoever moves through a crown: right before the eye they are seen to be flat.
  vec3 to = uCam - w;
  len *= smoothstep(0.7, 1.9, length(to - along * clamp(dot(to, along), 0.0, 1.2 * len)));
  if (len < 0.01) return;
  to = normalize(to);
  // Seen end on, a spray still has some spread. In a breeze its tip nods.
  vec3 jitter = fract(vec3(hue * 7.3, hue * 13.7, hue * 29.1)) - 0.5;
  float v = length(uWind);
  jitter += sin(uTime * vec3(3.9, 5.3, 4.6) + hue * 40.0 + w.xyz * 0.4) * min(0.03 * v, 0.45) * (ball ? 0.2 : 1.0);
  vec3 axis = normalize(along - to * dot(along, to) * 0.6 + jitter * 0.35);
  vec3 side = normalize(cross(axis, to) + 1e-5);
  vec2 c = vec2((gl_VertexID & 1) == 0 ? 0.0 : 1.0, (gl_VertexID & 2) == 0 ? 0.0 : 1.0);
  w += (side * (c.x - 0.5) + axis * (c.y - 0.05)) * 1.16 * len;
  float mirrored = hue > 0.5 ? c.x : 1.0 - c.x;
  vUv = vec4((float(kind & 7u) + mix(0.012, 0.988, mirrored)) / 8.0, (float(kind >> 3u) + mix(0.988, 0.012, c.y)) / 4.0, fade, w.y - t.foot.y);
  float left = ball ? 1.0 : max(leaf.a >= 0.995 ? 1.0 : saturate(leaf.a * (0.5 + hue)), bloom.a * 0.8);
  vec3 T, A;
  airTo(w, T, A);
  vThrough = vec4(T, ball || bloom.a <= 0.0 ? 0.0 : 1.0 - smoothstep(0.02, 0.25, leaf.a));
  vAdd = vec4(A, w.y);
  // The light turns across a spray as it does across the crown, or each card would show as one big leaf.
  vec3 round = normalize((w - t.foot - vec3(0.0, t.H * 0.6, 0.0)) / vec3(t.R, t.H * 0.45, t.R));
  vec3 nrm = normalize(outward * 0.7 + round * 0.6 + to * 0.25), face = cross(side, axis);
  vec2 inside = ball ? vec2(1.0) : inCrown(w - t.foot, t.H, t.R, leaf.a);
  float dim = mix(inside.y, 0.30 + 0.70 * open, leaf.a), h = max(w.y - t.foot.y, 0.0);
  vec4 city = cityLight(w.xz, h, t.H);
  vE = (skyIrradiance(nrm) / PI * city.w + handedOn(city.w) + burstsOn(w)) * dim + lampsOn(city.xyz, h, nrm.y) * mix(0.55, 1.0, dim);
  vSun = keyOn(t, w);
  vE += vSun * HANDED * (0.4 + 0.6 * open) * leaf.a;
  vSun *= inside.x * mix(1.0, smoothstep(0.05, 0.45, open), leaf.a * 0.6);
  vL = vec4(dot(uKeyDir, side), dot(uKeyDir, axis), dot(uKeyDir, face), left);
  vN = vec4(dot(nrm, side), dot(nrm, axis), dot(nrm, face), ball ? 0.0 : uGloss[t.model]);
  vFlower = vec4(bloom.rgb, ball ? 0.0 : smoothstep(0.0, 0.1, bloom.a * smoothstep(0.1, 0.5, open) * smoothstep(0.2, 0.5, h / t.H) * 1.1 - hue));
  vLeaf = vec4(ball ? MISTLETOE : leaf.rgb * mix(0.87, 1.13, hue), ball ? 1.25 : needles ? 1.3 : 0.85);
  vTwigs = vec4(barkOf(t) * uBark[t.model].a * TWIG, fract(hue * 7.31 + float(place) * 0.618));
  gl_Position = toClip(w);
}
