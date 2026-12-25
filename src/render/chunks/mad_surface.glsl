#ifndef MAD_SURFACE
#define MAD_SURFACE
#include <mad_lightmap>
uniform vec4 uBeamAt[2], uBeamTo[2];
uniform vec4 uBurstAt[2], uBurstColor[2];
uniform vec3 uKeyDir, uKeyColor;
uniform float uCloudShadow;
uniform float uWindowLevel, uHour, uNight, uWet, uSnow, uClipY, uPixel;
uniform highp sampler2DShadow tShadow0, tShadow1, tShadow2;
uniform mat4 uShadowMat[3];
uniform vec4 uShadowTexel;               // metres per texel for each cascade
uniform float uShadowOn;
uniform vec4 uStroke;                    // lightning: direction towards it, light on the city in klx

float shadowTap(highp sampler2DShadow s, vec3 p, float r) {
  vec2 t = vec2(r) / vec2(textureSize(s, 0));
  float v = texture(s, p);
#ifdef HIGH_SHADOWS
  v += texture(s, vec3(p.xy + vec2(t.x, t.y * 0.4), p.z)) + texture(s, vec3(p.xy + vec2(-t.x * 0.4, t.y), p.z));
  v += texture(s, vec3(p.xy + vec2(-t.x, -t.y * 0.4), p.z)) + texture(s, vec3(p.xy + vec2(t.x * 0.4, -t.y), p.z));
  v += texture(s, vec3(p.xy + t * vec2(1.6, 1.6), p.z)) + texture(s, vec3(p.xy + t * vec2(-1.6, 1.6), p.z));
  v += texture(s, vec3(p.xy + t * vec2(1.6, -1.6), p.z)) + texture(s, vec3(p.xy + t * vec2(-1.6, -1.6), p.z));
  return v / 9.0;
#else
  v += texture(s, vec3(p.xy + t * vec2(0.7, 0.7), p.z)) + texture(s, vec3(p.xy + t * vec2(-0.7, 0.7), p.z)) + texture(s, vec3(p.xy + t * vec2(0.0, -0.9), p.z));
  return v * 0.25;
#endif
}
float inBox(vec3 p) { vec3 a = abs(p - 0.5); return max(a.x, max(a.y, a.z)); }
/** Share of the sun or moon that reaches a point past clouds, buildings and trees. */
float keyShadow(vec3 world, vec3 n) {
  float sky = cloudShadeAt(world.xz);
  if (uShadowOn < 0.5) return sky;
  float slope = sqrt(1.0 - saturate(dot(n, uKeyDir)));
  vec3 p = (uShadowMat[0] * vec4(world + n * uShadowTexel.x * (0.7 + 1.6 * slope), 1.0)).xyz;
  float b = inBox(p);
  if (b < 0.485) return sky * shadowTap(tShadow0, p, 1.2);
  p = (uShadowMat[1] * vec4(world + n * uShadowTexel.y * (0.7 + 1.6 * slope), 1.0)).xyz;
  b = inBox(p);
  if (b < 0.485) return sky * shadowTap(tShadow1, p, 1.1);
  p = (uShadowMat[2] * vec4(world + n * uShadowTexel.z * (0.7 + 1.6 * slope), 1.0)).xyz;
  b = inBox(p);
  if (b < 0.49) return sky * mix(shadowTap(tShadow2, p, 1.0), 1.0, smoothstep(0.44, 0.49, b));
  return sky;
}

#ifndef MAD_LAMPS_AROUND
/** Street light averaged over the surrounding block, for what bounces up onto walls. */
float lampsAround(vec2 xz) {
  vec2 en = vec2(xz.x, -xz.y);
  vec2 uv = (en - uLightRect.xy) * uLightRect.zw;
  vec2 e = abs(uv - 0.5);
  if (max(e.x, e.y) < 0.5) { float m = textureLod(tLight, uv, 5.0).r; return m * m; }
  uv = (en - uLightFarRect.xy) * uLightFarRect.zw;
  e = abs(uv - 0.5);
  if (max(e.x, e.y) < 0.5) { float m = textureLod(tLightFar, uv, 2.0).r; return m * m; }
  return 0.0;
}
#endif

struct Surface {
  vec3 albedo;
  vec3 normal;
  float rough;
  float metal;
  vec3 emissive;   // physical radiance, kcd/m2
  float ao;
  float translucency; // leaves and fabric let light through
  float height;    // metres above the local ground
};

float D_GGX(float nh, float a) { float a2 = a * a; float d = nh * nh * (a2 - 1.0) + 1.0; return a2 / (PI * d * d + 1e-7); }
float V_Smith(float nv, float nl, float a) { float k = a * 0.5; return 0.25 / ((nv * (1.0 - k) + k) * (nl * (1.0 - k) + k)); }
vec3 envBRDF(vec3 f0, float rough, float nv) {
  vec4 c0 = vec4(-1.0, -0.0275, -0.572, 0.022), c1 = vec4(1.0, 0.0425, 1.04, -0.04);
  vec4 r = rough * c0 + c1;
  float a004 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
  vec2 ab = vec2(-1.04, 1.04) * a004 + r.zw;
  return f0 * ab.x + ab.y;
}

/** Fireworks on a surface, klx. Close by they are far brighter than the night the camera is set for: the eye gives way, so does this. */
float burstLux(float power, float r2) { float e = power / r2; return e / (1.0 + 36.0 * e); }
/** The same on leaves and blades, which take light from every side: exposed, over pi. */
vec3 burstsOn(vec3 world) {
  vec3 e = vec3(0.0);
  for (int i = 0; i < 2; i++) {
    vec3 to = uBurstAt[i].xyz - world;
    e += uBurstColor[i].rgb * burstLux(uBurstAt[i].w, dot(to, to) + 300.0);
  }
  return e * uExposure * 0.5 / PI;
}
#ifndef MAD_NO_SHADE // vertex shaders use the functions above but cannot discard
#ifdef WET_GROUND
uniform sampler2D tReflect;
uniform mat4 uReflectMat;
uniform vec4 uStreet;                    // strength, height of the mirror, angle of one of its pixels, -

/** Slope of the rings that drops draw in standing water. */
vec2 dropRings(vec2 p) {
  vec2 sum = vec2(0.0);
  for (int i = 0; i < 2; i++) {
    vec2 q = p * (i == 0 ? 3.3 : 5.1) + float(i) * 17.3, cell = floor(q);
    float h = hash12(cell + float(i) * 31.0), t = uTime * (0.9 + 0.7 * h) + h * 57.0, life = fract(t);
    vec2 d = q - cell - 0.35 - 0.3 * hash22(cell + floor(t) * 7.0);
    float r = length(d), off = r - life * 0.32;
    sum += d / max(r, 0.001) * sin(off * 70.0) * exp(-off * off * 700.0) * (1.0 - life);
  }
  return sum;
}

/** What a wet street shows of the things that stand on it, already exposed, and how far to trust it. Rough asphalt draws the picture out towards the eye. */
vec4 streetMirror(vec3 world, vec3 V, vec3 N, float rough) {
  const float AWAY = 14.0; // how far off the mirrored things usually stand, metres
  const int LOOKS = 6;
  float dist = length(uCam - world);
  float calm = 1.0 - smoothstep(0.08, 0.2, rough);
  float sigma = rough * rough * 0.75;
  vec2 slope = -N.xz / max(N.y, 0.3);
  if (calm > 0.0 && dist < 40.0) slope += dropRings(world.xz) * 0.05 * calm * (1.0 - smoothstep(12.0, 40.0, dist));
  slope += (vec2(vnoise(world.xz * 21.0), vnoise(world.zx * 21.0 + 5.0)) - 0.5) * sigma * (1.0 - smoothstep(6.0, 30.0, dist));
  vec2 toward = normalize(V.xz + 1e-5);
  float jitter = vnoise(world.xz * 67.0) - 0.5;
  vec2 blur = max(vec2(2.4 * max(V.y, 0.04), 10.4 / float(LOOKS)) * sigma * AWAY / (AWAY + dist) / uStreet.z, 1.0) / vec2(textureSize(tReflect, 0));
  vec4 sum = vec4(0.0);
  float all = 0.0;
  for (int i = 0; i < LOOKS; i++) {
    float g = ((float(i) + 0.5 + jitter * 0.9) / float(LOOKS) * 2.0 - 1.0) * 2.0;
    vec2 sl = slope - toward * g * sigma;
    vec3 r = reflect(-V, normalize(vec3(-sl.x, 1.0, -sl.y)));
    r = normalize(vec3(r.x, abs(r.y) + 0.002, r.z));
    vec4 q = uReflectMat * vec4(world + r * AWAY, 1.0);
    vec2 uv = q.xy / q.w * 0.5 + 0.5, e = abs(uv - 0.5);
    float inside = (1.0 - smoothstep(0.44, 0.5, e.x)) * (1.0 - smoothstep(0.44, 0.5, e.y)) * step(0.0, q.w), w = exp(-0.5 * g * g);
    if (inside > 0.0) sum += vec4(textureGrad(tReflect, uv, vec2(blur.x, 0.0), vec2(0.0, blur.y)).rgb, 1.0) * inside * w;
    all += w;
  }
  return vec4(sum.rgb / max(sum.a, 1e-4), sum.a / all * uStreet.x * (1.0 - smoothstep(2.0, 5.0, abs(world.y - uStreet.y))));
}
#endif

/** Share of the pixel that is window glass, set by `glaze`: it mirrors the houses across the street, not just their mean light. */
float gPane = 0.0;

/**
 * The other side of the street as a window shows it. R: mirrored line of sight, N: where the wall faces, up: metres above the street,
 * line: sine of the angle to which houses hide the sky, sky and sun: exposed light on them. Radiance, and in a how much of it is house.
 */
vec4 acrossTheStreet(vec3 world, vec3 R, vec3 N, float up, float line, vec3 sky, vec3 sun) {
  const float AWAY = 25.0;
  vec2 face = normalize(N.xz + 1e-5), along = vec2(face.y, -face.x);
  float slant = max(dot(R.xz, face), 0.12), t = AWAY / slant, a = 0.03 + uPixel * (length(uCam - world) + t) / slant;
  float u = dot(world.xz + R.xz * t, along), y = up + R.y * t, steep = line / sqrt(max(1.0 - line * line, 0.03));
  if (y < 0.0) return vec4(vec3(0.19, 0.175, 0.16) * (sky + 0.4 * sun * max(uKeyDir.y, 0.0)) / PI, 1.0);
  float lot = floor(u / 11.0);
  vec3 h = hash32(vec2(lot, floor(dot(world.xz, face) / 20.0)));
  float roof = AWAY * steep * (0.45 + 1.1 * h.x), house = 1.0 - smoothstep(-a, a, y - roof);
  vec3 stone = mix(vec3(0.21, 0.115, 0.085), vec3(0.46, 0.42, 0.35), h.y) * (0.75 + 0.5 * h.z);
  // Sun on that side falls over the roofs of this one, so the lower floors stay in its shade.
  float lit = max(-dot(uKeyDir.xz, face), 0.0), shade = AWAY * (steep * 0.8 - uKeyDir.y / max(lit, 0.05));
  float every = 2.2 + 1.6 * h.z, storey = 3.4 + 0.7 * h.y, x = (fract(u / every) - 0.5) * every, z = (fract(y / storey) - 0.5) * storey;
  vec2 pane = clamp(vec2(every * 0.27 - abs(x), storey * 0.29 - abs(z)) / a + 0.5, 0.0, 1.0);
  float window = mix(pane.x * pane.y, 0.31, smoothstep(0.5, 1.5, a));
  vec3 light = sky * 0.55 + sun * lit * smoothstep(-1.5, 1.5, y - shade);
  return vec4(mix(stone, vec3(0.035), window * 0.85) * light / PI, house);
}

/** Full lighting for one opaque surface. Returns exposed radiance with atmosphere applied. */
vec3 shadeSurface(Surface s, vec3 world) {
  if (world.y < uClipY) discard;
  // At the edge of a sliver of a triangle the values of its corners are carried on far beyond them
  s.ao = saturate(s.ao);
  vec3 V = normalize(uCam - world);
  vec3 N = s.normal;
  float nv = max(dot(N, V), 1e-3);
  vec4 lt = lightTexel(world.xz + N.xz * 2.2);
  // Streets sit in the shade of the buildings around them; the sky opens up with height.
  float open = skyViewAt(lt.a, max(s.height, 0.0));
  float vis = s.ao * open;
  vec3 f0 = mix(vec3(0.04 + 0.05 * gPane), s.albedo, s.metal); // a window has two panes and four surfaces
  vec3 diff = s.albedo * (1.0 - s.metal);

  float nl = dot(N, uKeyDir);
  vec3 L = vec3(0.0);
  float wrapped = mix(max(nl, 0.0), saturate(nl * 0.5 + 0.5) * 0.75, s.translucency);
  if (wrapped > 0.0 && uKeyColor.g > 0.0) {
    float sh = keyShadow(world, N) * uCloudShadow;
    vec3 E = uKeyColor * sh;
    L += diff / PI * E * wrapped;
    if (nl > 0.0) {
      vec3 H = normalize(V + uKeyDir);
      float a = max(s.rough * s.rough, 0.002);
      float nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0);
      vec3 F = f0 + (1.0 - f0) * pow(max(1.0 - vh, 0.0), 5.0); // rounding can lift vh above 1
      L += E * nl * F * D_GGX(nh, a) * V_Smith(nv, nl, a);
    }
  }
  // Street lamps shine down from about nine metres; above that only light bounced off the ground remains.
  float h = max(s.height, 0.0);
  float facing = mix(0.58, 1.0, saturate(N.y)) * mix(1.0, 0.35, saturate(-N.y));
  // The lamps hang only a little higher than low roofs and to one side: hardly any of the light in the street gets there.
  float roof = smoothstep(0.55, 0.9, N.y) * smoothstep(2.5, 5.5, h);
  float direct = facing * (1.0 - smoothstep(6.0, 13.0, h)) * (1.0 - 0.84 * roof);
  float bounce = 0.05 * exp(-h / 16.0) * mix(1.0, 1.5, saturate(-N.y));
  float grid = powerAt(world.xz);
  vec3 Ea = lampLight(lt) * (direct + bounce);
  float warm = warmLight(lt);
  vec3 block = uLampLevel > 0.0 ? lampLight(lightAround(world.xz + N.xz * 24.0)) * vec3(1.0, 0.92, 0.8) : vec3(0.0);
  Ea += block * 0.34 * mix(1.0, 0.12, saturate(N.y)) * exp(-h / 85.0);
  Ea += warm * vec3(1.0, 0.78, 0.52) * (exp(-h / 4.5) + 0.05 * exp(-h / 18.0)) * mix(0.8, 1.0, saturate(N.y)) * (1.0 - 0.95 * roof);
  L += diff / PI * Ea * s.ao * grid;
  for (int i = 0; i < 2; i++) {
    if (uBeamAt[i].w <= 0.0) continue; // searchlights of tows
    vec3 to = uBeamAt[i].xyz - world;
    float r2 = dot(to, to);
    to /= sqrt(r2);
    L += diff / PI * uBeamAt[i].w * smoothstep(uBeamTo[i].w, 1.0, dot(-to, uBeamTo[i].xyz)) / r2 * max(dot(N, to), 0.0);
  }
  for (int i = 0; i < 2; i++) {
    if (uBurstAt[i].w <= 0.0) continue; // fireworks: a ball of stars, which glass and wet stone show as a patch of light
    vec3 to = uBurstAt[i].xyz - world;
    float wide = uBurstColor[i].w, r2 = dot(to, to) + wide * wide * 0.3, blur = wide * wide / r2 + 0.3 * s.rough * s.rough;
    to /= sqrt(r2);
    // Grass, brick and dry asphalt have no gloss, not even at a grazing angle
    float gloss = 1.0 - smoothstep(0.35, 0.75, s.rough);
    vec3 F = (f0 + (1.0 - f0) * pow(max(1.0 - nv, 0.0), 5.0)) * gloss;
    float seen = smoothstep(1.0 - 0.9 * blur, 1.0 - 0.1 * blur, dot(reflect(-V, N), to)) / (PI * blur);
    L += uBurstColor[i].rgb * vis * (diff / PI * burstLux(uBurstAt[i].w, r2) * (0.8 * max(dot(N, to), 0.0) + 0.1 + 0.1 * N.y) + F * seen * uBurstAt[i].w / r2);
  }
  // The bolt gives a hard light, the cloud it lights up from within a soft one.
  if (uStroke.w > 0.0) L += diff / PI * uStroke.w * vec3(0.78, 0.87, 1.0) * (0.7 * max(dot(N, uStroke.xyz), 0.0) + 0.3 * (0.6 + 0.4 * N.y)) * s.ao;
  L = L * uExposure;

  vec3 amb = skyIrradiance(N) * vis;
  // Walls and crowns that hide the sky are lit themselves, by the rest of the sky and here and there by the sun.
  vec3 sky = skyIrradiance(vec3(0.0, 1.0, 0.0)), sun = uKeyColor * uCloudShadow * uExposure;
  vec3 walls = vec3(0.30, 0.26, 0.21) * (0.35 * sky + sun * (0.19 * length(uKeyDir.xz) + 0.25 * max(uKeyDir.y, 0.0)));
  amb += walls * (1.0 - open) * s.ao;
  L += diff / PI * amb;
  vec3 R = reflect(-V, N);
  float horizon = saturate(1.0 + R.y * 1.4);
#ifndef MIRROR_FLOOR
#define MIRROR_FLOOR 0.25 // share of the surroundings that reaches even a hidden surface
#endif
  // Smooth things mirror the sky where they look over the roofs, and below that the houses that hide it.
  float line = sqrt(max(1.0 - open * open, 0.0)), over = smoothstep(line * 0.7 - 0.05, line * 1.1 + 0.05, R.y);
  walls = (walls + block * grid * uExposure * exp(-h / 30.0) * 0.25) / PI;
  if (gPane > 0.0 && line > 0.1 && uNight < 0.9) {
    vec4 there = acrossTheStreet(world, R, N, h, line, sky, sun * cloudShadeAt(world.xz));
    walls = mix(walls, there.rgb, gPane * there.a * (1.0 - uNight));
    over = mix(over, 1.0 - there.a, gPane);
  }
  float free = mix(mix(over, open, saturate(s.rough * 1.6)) * s.ao, 1.0, MIRROR_FLOOR * (1.0 - gPane));
  vec3 around = envRadiance(R, s.rough) * free + walls * (1.0 - free) * s.ao;
#ifdef WET_GROUND
  if (uStreet.x > 0.0 && N.y > 0.85 && s.rough < 0.55) {
    vec4 m = streetMirror(world, V, N, s.rough);
    around = mix(around, m.rgb, m.a * (1.0 - smoothstep(0.4, 0.55, s.rough)));
  }
#endif
  L += around * envBRDF(f0, s.rough, nv) * horizon;
  L += s.emissive * uExposure;
  // A mirror picture has no smoothing: a lamp far smaller than its pixel would fill a whole one and smear into a streak.
  return applyAtmosphere(clamp(L, 0.0, uClipY > -1e5 ? 40.0 : 6e4), world);
}
#endif
#endif
