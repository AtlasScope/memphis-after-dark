// Trunks, limbs and thin wood: each piece is a strip that turns to the eye and is shaded as a round stem.
uniform highp usampler2D tWood; // two texels a piece: its lower and its upper end
#ifdef THIN
out vec4 vCol;        // lit colour, coverage
out vec2 vLine;       // distance from the middle, half width, both in pixels
#else
out vec3 vWorld;
out vec3 vSideways, vToward;
out vec4 vStem;       // across and along in metres, radius, height
out float vOpen;
out float vFoot;      // height above the lowest line of the trunk, as the eye sees it; 9 further up
flat out vec4 vBase;  // colour of the bark; fade
flat out vec3 vTurn;  // where the bark pattern starts; radius of the trunk above its flare; depth of the furrows
/** Radius of the trunk of each model at breast height, and how rough its bark is: magnolias and crepe myrtles are smooth. */
const vec2 BARK[PATCHES] = vec2[PATCHES](
  vec2(0.42, 1.0), vec2(0.42, 1.0), vec2(0.34, 0.9), vec2(0.34, 0.9), vec2(0.32, 1.0), vec2(0.32, 1.0), vec2(0.42, 0.9), vec2(0.42, 0.9), vec2(0.13, 1.0),
  vec2(0.42, 0.8), vec2(0.28, 1.0), vec2(0.30, 0.25), vec2(0.06, 0.15), vec2(0.17, 0.7), vec2(0.13, 0.7), vec2(0.045, 0.4), vec2(0.022, 0.2));
#endif

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  uint k = uint(gl_VertexID >> 2);
  if (aBlock.z + k >= aBlock.w) return;
  Tree t = treeAt(aBlock.x);
  float fade = nearFade(t);
  if (fade <= 0.003) return;
  uint i = (aBlock.y + k) * 2u;
  uvec4 a = texelFetch(tWood, ivec2(i & 2047u, i >> 11u), 0), b = texelFetch(tWood, ivec2((i & 2047u) + 1u, i >> 11u), 0);
  uvec4 q = (gl_VertexID & 1) == 0 ? a : b;
  float fat = sqrt(t.scale.x * t.scale.y);
  mat3 m = stand(t);
  vec3 scale = t.scale.xyx;
  vec3 p = placeOf(q.x, q.y);
  float r = float(q.y >> 16u) / 40000.0 * fat;
  vec3 along = normalize(m * (octDecode(q.z & 255u, (q.z >> 8u) & 255u) * scale));
  vec3 w = blown(t, t.foot + m * (p * scale), flexAt(t, p));
  // A trunk ends where its near side meets the ground as that is drawn. The depth of the ground gives way to what stands
  // on it, so a foot that is too low would show.
  float sunk = 0.0, above = 9.0;
  if (w.y < t.foot.y + 1.5) {
    vec3 down = uCam - w;
    float flat_ = max(length(down.xz), 0.2);
    vec2 front = w.xz + down.xz / flat_ * r;
    float g = groundAt(front);
    if (abs(g - t.foot.y) > 1.2) g = t.foot.y;
    if (p.y < 0.01) { sunk = g - w.y; w = vec3(front.x, g, front.y); above = 0.0; }
    else above = w.y - g + r * max(down.y, 0.0) / flat_;
  }
  vec3 to = uCam - w;
  float d = length(to), px = max(d * uPixel, 1e-5);
  to /= d;
  // The thinner end decides who draws the piece: solid wood, or lines finer than the grid of pixels.
  bool thin = float(b.y >> 16u) / 40000.0 * fat < 0.8 * uPixel * distance(uCam, t.foot + m * (placeOf(a.x, a.y) * scale));
#ifdef THIN
  if (!thin) return;
#else
  if (thin) return;
#endif
  vec3 across = cross(along, to);
  float l = length(across);
  across = l > 0.02 ? across / l : normalize(cross(along, vec3(0.31, 0.2, 0.93)));
  float side = (gl_VertexID & 2) == 0 ? -1.0 : 1.0;
  float open = float(q.z >> 24u) / 255.0;
  float leaves = foliage(t).a, shade = mix(1.0, 0.25 + 0.75 * open, leaves), h = max(w.y - t.foot.y, 0.0);
  vec2 inside = inCrown(w - t.foot, t.H, t.R, leaves);
  vec3 bark = barkOf(t);
#ifdef THIN
  float rp = r / px, wide = max(rp, 0.5) + 0.6;
  vLine = vec2(side * wide, rp);
  w += across * side * wide * px;
  vec3 T, A;
  airTo(w, T, A);
  vec3 base = bark * mix(vec3(1.0), uBark[t.model].a * TWIG, saturate(1.0 - (r - 0.006) / 0.05) * 0.8);
  vec4 city = cityLight(w.xz, h, t.H);
  vec3 sky = (skyIrradiance(vec3(0.0, 1.0, 0.0)) + skyIrradiance(normalize(vec3(to.x, 0.1, to.z)))) * 0.5 / PI;
  vec3 e = to - along * dot(to, along), s = uKeyDir - along * dot(uKeyDir, along);
  float sine = length(s);
  float phase = twigPhase(dot(e, s) / max(length(e) * sine, 1e-3)) * sine * 1.12;
  vec3 lit = base * (keyOn(t, w) * phase * inside.x + (sky * 0.85 * city.w + handedOn(city.w) + burstsOn(w)) * inside.y + lampsOn(city.xyz, h, 0.0)) * shade;
  lit = mix(lit, sky * SNOW, uSnow * 0.35);
  vCol = vec4(lens(lit * T + A), fade);
#else
  vWorld = w;
  vSideways = across;
  vToward = to;
  vStem = vec4(side * r, float(q.w) * 0.002 * t.scale.y + sunk, r, h); // not -1..1 across, or a strip that widens would bend its furrows
  // In a wood in leaf a trunk sees other trunks and the dark undersides of crowns wherever it looks.
  vOpen = shade * inside.y * mix(1.0, 0.55, leaves * (1.0 - smoothstep(0.15, 0.6, lightMapAt(w.xz).b)) * (1.0 - smoothstep(0.5, 0.9, h / t.H)));
  vFoot = above;
  vBase = vec4(bark * mix(1.0, inside.x, 0.7 - 0.7 * leaves), fade); // leaves throw their shade into the shadow maps
  vTurn = vec3(atan(dot(to, m * vec3(0.0, 0.0, 1.0)), dot(to, m * vec3(1.0, 0.0, 0.0))), BARK[min(t.model, PATCHES - 1)] * vec2(fat, 1.0));
  w += across * side * r;
#endif
  gl_Position = toClip(w);
}
