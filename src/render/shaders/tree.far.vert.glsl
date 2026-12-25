// A whole tree as a picture: the two views nearest to the eye's direction, lit at the corners.
in uint aId;
uniform float uThin;      // distance where trees begin to thin out, those that stay growing wider
uniform vec2 uSheet;      // size of the sheet of pictures
uniform float uTexel;     // metres a pixel in the light's view
out vec4 vP;              // place in the first and the second picture
flat out vec4 vR0, vR1;   // where those pictures are in the sheet
flat out vec4 vMix;       // share of the second, coverage, leaves left; for shadows a seed, else 1 where it is but the inside of a crown
flat out vec4 vLod;       // mip level of both pictures, below 0 where they are magnified; mistletoe; which are mirrored (1, 2) or taken from above (4, 8); evergreen (16), a pine (32), brush (64)
#if !defined(SHADOW) && !defined(CORE)
out vec4 vThrough;        // air; height above the ground in w
out vec4 vAdd;            // light added by the air; height of the point in w
out vec4 vSky;            // from above; the picture's upward tilt in w
out vec4 vSide;           // from the side; the picture's forward tilt in w
out vec3 vCity;
out vec4 vSun;            // key light; how much of it gets to the wood of a bare crown
flat out vec4 vL;         // direction of the key light in the picture's axes; turn of pictures taken from above
flat out vec3 vLeaf;
flat out vec4 vBloom;
flat out vec4 vWood;      // bark, and how much paler the twigs are
#endif

/** Picture for a direction: `side` 1 asks for the second nearest. The far half of a circle is the mirror image. */
void view(int row, float az, int side, out int index, out float flip) {
  flip = 1.0;
  if (row == 2) { index = 10; return; }
  float n = row == 0 ? 8.0 : 6.0;
  float k = mod(az / 6.2831853, 1.0) * n;
  int i = int(floor(k + 0.5)) + side * (fract(k) < 0.5 ? 1 : -1);
  int m = int(n);
  i = (i % m + m) % m;
  if (row == 0) { if (i > 3) { flip = -1.0; i -= 4; } index = i; }
  else index = 4 + i;
}

void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  Tree t = treeAt(aId);
  vec3 mid = t.foot + vec3(0.0, t.H * 0.5, 0.0);
  float real = distance(uBendCenter, mid);
#ifdef SHADOW
  vec3 eye = mid + uKeyDir * 1000.0;
  float dist = real;
#else
  vec3 eye = uCam;
  vec4 at = toClip(mid);
  float reach = max(t.H, t.R * 2.0) * 1.2 * projectionMatrix[1][1];
  if (abs(at.x) > at.w + reach || abs(at.y) > at.w + reach || at.w < -reach) return;
  float dist = distance(eye, mid);
#endif
  vec3 to = eye - mid;
  float d = length(to);
  vec3 dir = to / d;

  // Thinning: each tree fades at its own distance, its neighbours fill the gap.
  float share = min(1.0, uThin * t.thin / dist), keep = 1.16 * pow(share, 1.3);
  float cover = 1.0 - smoothstep(keep * 0.86, keep, t.rank);
  vec4 leaf = foliage(t);
  float inner = 0.0;
#if !defined(SHADOW) && !defined(MIRROR)
  // Close by the branches and sprays take over. Behind them the picture stays on as the dark inside of the crown, or the sky
  // would shine through each gap between two sprays. Not for whoever stands below: turned to the eye it would lean over them.
  float near = uNear[t.model];
  inner = 1.0 - smoothstep(near * 0.84, near * 0.92, real);
  if (inner > 0.0) cover *= mix(1.0, smoothstep(0.25, 0.8, leaf.a) * smoothstep(1.2, 2.0, distance(eye.xz, t.foot.xz) / max(t.R, 0.3 * t.H)), inner);
#endif
  if (isBrush(t)) cover *= mix(0.62, 1.0, saturate(leaf.a)); // half of it is weeds, of which winter leaves stalks
  if (cover < 0.004) return;
  t.scale.x *= pow(share, -0.5);
  float R = t.R * pow(share, -0.5);

  float el = asin(clamp(dir.y, -1.0, 1.0)), az = atan(dir.x, dir.z);
  float turn = (az - t.yaw) * t.flip;
  // Which row of views, and whether another row or a neighbour in the row is close enough to blend in.
  float e = max(el, 0.0) + (t.late - 0.5) * 0.08;
  int row = e < 0.27 ? 0 : e < 0.95 ? 1 : 2;
  float rowMix = 0.5 * (1.0 - smoothstep(0.0, 0.09, min(abs(e - 0.27), abs(e - 0.95))));
  float k = mod(turn / 6.2831853, 1.0) * (row == 0 ? 8.0 : 6.0);
  float colMix = row == 2 ? 0.0 : 0.5 * (1.0 - smoothstep(0.0, 0.2, abs(fract(k) - 0.5)));
  int row1 = row, side = 1;
  float mixed = max(rowMix, colMix);
  if (rowMix >= colMix) { side = 0; row1 = row == 1 ? (e < 0.6 ? 0 : 2) : 1; }
  int i0, i1;
  float f0, f1;
  view(row, turn, 0, i0, f0);
  view(row1, turn, side, i1, f1);
  vec4 r0 = texelFetch(tModel, ivec2(1 + 2 * i0, t.model), 0), m0 = texelFetch(tModel, ivec2(2 + 2 * i0, t.model), 0);
  vec4 r1 = texelFetch(tModel, ivec2(1 + 2 * i1, t.model), 0), m1 = texelFetch(tModel, ivec2(2 + 2 * i1, t.model), 0);

  vec3 right = vec3(cos(az), 0.0, -sin(az));
  vec3 up = cross(dir, right);

  // Heights in the picture shrink and crowns deepen as one looks down; keep the size right between the rows.
  float c = cos(max(el, 0.0)), s = max(dir.y, 0.0);
  float tall = t.H * c + 2.0 * R * s;
  vec2 z0 = vec2(t.scale.x, tall / (t.size.x * cos(m0.w) + 2.0 * t.size.y * sin(m0.w)));
  vec2 z1 = vec2(t.scale.x, tall / (t.size.x * cos(m1.w) + 2.0 * t.size.y * sin(m1.w)));
  vec2 h0 = m0.xy * z0 * 0.5, h1 = m1.xy * z1 * 0.5;
  if (row == 2) h0 = vec2(max(h0.x, h0.y));
  if (row1 == 2) h1 = vec2(max(h1.x, h1.y));
  float y0 = m0.z * z0.y, y1 = m1.z * z1.y;
  vec2 lo = vec2(-h0.x, y0 - h0.y), hi = vec2(h0.x, y0 + h0.y);
  if (mixed > 0.004) { lo = min(lo, vec2(-h1.x, y1 - h1.y)); hi = max(hi, vec2(h1.x, y1 + h1.y)); }
  else mixed = 0.0;

#ifdef SHADOW
  float px = uTexel;
#else
  // Never smaller than two pixels: beyond that the tree grows faint instead of flickering.
  float px = d * uPixel;
  vec2 size = hi - lo, want = max(size, vec2(2.2 * px));
  cover *= (size.x * size.y) / (want.x * want.y);
  vec2 grow = (want - size) * 0.5;
  lo -= grow; hi += grow;
  h0 += grow; h1 += grow;
  if (cover < 0.004) return;
#endif
  vec2 corner = vec2((gl_VertexID & 1) == 0 ? lo.x : hi.x, (gl_VertexID & 2) == 0 ? lo.y : hi.y);
  f0 *= t.flip;
  f1 *= t.flip;
  // One picture from above serves every direction by turning in its plane.
  mat2 spin = mat2(cos(turn), sin(turn), -sin(turn), cos(turn));
  vec2 p0 = vec2(corner.x * f0, corner.y - y0) / h0, p1 = vec2(corner.x * f1, corner.y - y1) / h1;
  if (row == 2) p0 = spin * p0;
  if (row1 == 2) p1 = spin * p1;
  vP = vec4(p0, p1) * 0.5 + 0.5;
  vR0 = r0;
  vR1 = r1;
  vec2 lod = log2(max(abs(vec2(r0.w / h0.y, r1.w / h1.y)) * 0.5 * uSheet.y * px, 1e-3));
  vLod = vec4(clamp(lod - 0.35, -4.0, 5.0), t.mist, (f0 < 0.0 ? 1.0 : 0.0) + (f1 < 0.0 ? 2.0 : 0.0) + (row == 2 ? 4.0 : 0.0) + (row1 == 2 ? 8.0 : 0.0) + (isEvergreen(t.model) ? 16.0 : 0.0) + (t.model == PINE ? 32.0 : 0.0) + (isBrush(t) ? 64.0 : 0.0));

  vec4 bloom = blossom(t);
#ifdef SHADOW
  inner = fract(t.yaw * 7.31 + t.late);
#endif
  vMix = vec4(mixed, cover, max(leaf.a, bloom.a * 0.8), inner);
  float high = corner.y * c;
  vec3 w = t.foot + right * corner.x + up * corner.y;
  w.xz += sway(t.foot.xz, max(high, 0.0), t.H, t.late + t.yaw);
  // Bring the picture forward to the middle of the crown, along the line of sight so that it stays in place.
  float ahead = t.H * 0.5 * s + R * 0.35;
#if defined(SHADOW)
  gl_Position = toClip(w + dir * ahead);
#elif defined(CORE)
  ahead = mix(ahead, t.H * 0.42 * s - R * 0.12, inner);
  gl_Position = toClip(mix(w, eye, clamp((ahead - max(0.4, d * 0.001)) / d, -0.3, 0.5))); // a little behind the picture itself
#else
  ahead = mix(ahead, t.H * 0.42 * s - R * 0.12, inner);
  if (t.foot.y + t.H < uClipY) return;
  gl_Position = toClip(mix(w, eye, clamp(ahead / d, -0.3, 0.5)));
  vec3 seen = t.foot + right * corner.x * 0.8 + vec3(0.0, clamp(high, 0.12 * t.H, 0.92 * t.H), 0.0);
  vec3 T, A;
  airTo(seen, T, A);
  vThrough = vec4(T, high);
  vAdd = vec4(A, w.y);
  vec4 city = cityLight(t.foot.xz + right.xz * corner.x * 0.8, max(high, 0.0), t.H);
  vCity = city.xyz;
  vec3 near_ = handedOn(city.w) + burstsOn(seen);
  vSky = vec4(skyIrradiance(vec3(0.0, 1.0, 0.0)) * city.w / PI + near_, up.y);
  vSide = vec4(skyIrradiance(normalize(vec3(dir.x, 0.12, dir.z))) * city.w / PI + near_, dir.y);
  // For a piece of forest the light is looked up above all its neighbours, or one of them would hold it in the dark as a whole.
  vec3 key = t.model < PATCHES ? keyOn(t, seen) : keyLight(seen, (t.H * 1.05 - max(high, 0.0)) / max(uKeyDir.y, 0.12));
  // What shows of a crown lies on the near side of its middle.
  vec3 front = right * corner.x + up * corner.y + dir * (0.62 * t.H * dir.y + 0.4 * R);
  vSun = vec4(key, mix(inCrown(front, t.H, R, 0.0).x, 1.0, saturate(leaf.a)));
  vL = vec4(dot(uKeyDir, right), dot(uKeyDir, up), dot(uKeyDir, dir), turn);
  vLeaf = leaf.rgb;
  vBloom = vec4(bloom.rgb, bloom.a > 0.0 ? mix(2.0, bloom.a, smoothstep(0.02, 0.25, leaf.a)) : 0.0);
  vWood = vec4(barkOf(t), uBark[t.model].a);
#endif
}
