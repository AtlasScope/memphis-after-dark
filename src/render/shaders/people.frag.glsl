// Cloth, skin and hair of a person. Faces have planes and quiet tones, no portraits: brows, lips and beards are drawn around the
// landmarks of the head, and fade as soon as they get smaller than a pixel.
#include <mad_surface>
uniform vec4 uFaces[8]; // for each skeleton: left eye and chin, mouth and top of the head
in vec3 vWorld;
in vec3 vNormal;
in vec3 vRest;
in vec3 vShade;
flat in ivec4 vWhat;
flat in vec4 vTone;
flat in vec4 vSecond;
out vec4 outColor;

const int SKIN = 0, HAIR = 1, TOP = 2, UNDER = 3, BOTTOM = 4, SHOES = 5, SOLE = 6, EXTRA = 7, BAG = 8, GLOW = 9, EYE = 10;

float blob(vec2 p, vec2 r) { p /= r; return exp(-dot(p, p) * 1.4); }
/** Share of a line or a small thing that is still seen when a pixel covers `px` metres. */
float seen(float size, float px) { return smoothstep(size * 1.6, size * 0.4, px); }

/** Threads, checks and prints. Returns a factor for the cloth and mixes in the second colour. */
vec3 woven(vec3 c, vec3 other, int pattern, vec3 p, float px, float seed) {
  float arm = smoothstep(0.17, 0.21, abs(p.x));
  // Along a sleeve the pattern runs with the arm, which hangs a little away from the body in the rest pose
  float along = mix(p.y, p.y * 0.77 - abs(p.x) * 0.64, arm), across = mix(p.x, p.z * 1.3, max(arm, smoothstep(0.05, 0.1, abs(p.z)) * 0.4));
  if (pattern == 1) {
    float w = 0.055 + 0.05 * fract(seed * 7.3), a = px * 1.2 / w, x = fract(along / w);
    float s = clamp((0.25 - abs(x - 0.5)) / max(a, 0.02) + 0.5, 0.0, 1.0);
    c = mix(c, other, mix(s, 0.5, smoothstep(0.6, 1.5, a)));
  } else if (pattern == 2) {
    vec2 q = vec2(along, across) / 0.095;
    vec2 t = abs(fract(q) - 0.5), a = vec2(px / 0.095 * 1.2 + 0.03);
    vec2 band = clamp((vec2(0.2) - t) / a + 0.5, 0.0, 1.0), thin = clamp((vec2(0.035) - abs(t - 0.38)) / a + 0.5, 0.0, 1.0);
    c = mix(c, other, (band.x + band.y) * 0.42) * (1.0 - 0.45 * max(thin.x, thin.y) * seen(0.01, px));
  } else if (pattern == 3) {
    // A print on the chest: blocks of an imagined word, and nobody's
    vec2 q = vec2(p.x, p.y - 1.27);
    if (p.z < 0.0) {
      vec2 e = abs(q) - vec2(0.115, 0.05);
      float x = floor((q.x + 0.115) / 0.033), inside = step(max(e.x, e.y), 0.0) * step(0.2, hash12(vec2(x, floor(seed * 91.0))) + step(abs(q.y), 0.03) * 0.6);
      c = mix(c, other, inside * step(0.12, fract((q.x + 0.115) / 0.033)) * seen(0.05, px) * 0.85);
    }
  } else if (pattern == 4) {
    // Blossoms of five petals with a few leaves, strewn over the cloth
    vec2 q = vec2(across, along) * (13.0 + 9.0 * fract(seed * 5.7)), id = floor(q), f = fract(q) - 0.5;
    f -= (vec2(hash12(id + 3.1), hash12(id + 7.7)) - 0.5) * 0.45;
    float a = atan(f.y, f.x), size = 0.2 + 0.14 * hash12(id + 1.3), r = length(f) / (size * (0.8 + 0.2 * cos(a * 5.0 + 6.0 * hash12(id))));
    float petal = 1.0 - smoothstep(0.86, 1.0, r), heart = 1.0 - smoothstep(0.2, 0.3, r), leaf = 1.0 - smoothstep(0.08, 0.12, length(vec2(f.x + f.y, (f.x - f.y) * 0.4) - 0.24));
    float d = seen(0.035, px);
    c = mix(c, vec3(0.045, 0.07, 0.03), leaf * 0.7 * d);
    c = mix(c, other, petal * d);
    c = mix(mix(c, other * vec3(0.8, 0.45, 0.1), heart * d), mix(c, other, 0.22), 1.0 - d);
  } else if (pattern == 5) {
    float yoke = smoothstep(1.33, 1.345, p.y) + arm * 0.9;
    c = mix(c, other, clamp(yoke, 0.0, 1.0));
  }
  return c;
}

void main() {
  float fade = vSecond.a;
  if (fade < 1.0 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= fade) discard;
  int zone = vWhat.x, marks = vWhat.y, pattern = vWhat.z;
  vec3 V = uCam - vWorld;
  float dist = length(V), px = uPixel * dist, seed = fract(float(vWhat.w) * 0.618034);
  V /= dist;
  vec3 N = normalize(vNormal) * (gl_FrontFacing ? 1.0 : -1.0);
  Surface s;
  s.metal = 0.0;
  s.emissive = vec3(0.0);
  s.translucency = 0.12;
  s.height = vShade.z;
  s.ao = vShade.y;
  s.rough = vTone.a;
  vec3 c = vTone.rgb, p = vRest;
  float paint = vShade.x;
  vec4 eye = uFaces[(marks & 3) * 2], mouth = uFaces[(marks & 3) * 2 + 1];
  bool dog = (marks & 3) == 3;

  if (dog) {
    // One in three is patched, one in three has a dark back, the rest are of one colour; belly, chest and paws are paler
    float coat = vnoise(p.zy * 9.0 + seed * 50.0), kind = fract(seed * 3.0 + 0.17);
    float pale = max((1.0 - smoothstep(0.36, 0.43, p.y)) * (1.0 - smoothstep(0.22, 0.3, abs(p.z))) * step(0.29, p.y), max(1.0 - smoothstep(0.05, 0.09, p.y), (1.0 - smoothstep(-0.5, -0.46, p.z)) * (1.0 - smoothstep(0.66, 0.68, p.y))));
    if (seed < 0.33) c = mix(c, vSecond.rgb, smoothstep(0.45, 0.55, coat));
    else if (seed < 0.6) c *= mix(1.0, 0.3, smoothstep(0.44, 0.52, p.y + 0.05 * coat) * step(-0.3, p.z));
    c = mix(c, c * 1.5 + 0.03, pale * kind);
    // Ears hang beside the skull
    c *= 1.0 - 0.45 * smoothstep(0.058, 0.07, abs(p.x)) * step(0.63, p.y) * smoothstep(-0.40, -0.385, p.z);
    float nose = blob(p.zy - vec2(-0.552, 0.67), vec2(0.014, 0.012)), look = blob(vec2(abs(p.x) - 0.045, p.y - 0.726), vec2(0.009)) * step(p.z, -0.39);
    c = mix(c, vec3(0.008), clamp(nose + look, 0.0, 1.0) * seen(0.02, px));
    c *= 0.86 + 0.28 * vnoise(vec2(p.x * 160.0 + p.z * 40.0, p.y * 30.0 + p.z * 90.0));
    s.rough = 0.75;
  } else if (zone == SKIN) {
    s.rough = 0.5;
    s.translucency = 0.05;
    if (p.y > eye.w - 0.03 && abs(p.x) < 0.12) {
      vec2 q = vec2(abs(p.x), p.y);
      bool front = p.z < eye.z + 0.055;
      float close = seen(0.011, px);
      if (front) {
        // Lips a little darker and warmer, hollows of the eyes, brows
        float lips = blob(vec2(p.x, p.y - mouth.y), vec2(0.024, 0.0105));
        c = mix(c, c * vec3(0.86, 0.56, 0.55), lips * 0.75 * seen(0.018, px));
        float hollow = blob(q - vec2(abs(eye.x), eye.y + 0.003), vec2(0.021, 0.013));
        c *= 1.0 - 0.3 * hollow * seen(0.03, px);
        vec2 b = q - vec2(abs(eye.x) + 0.002, eye.y + 0.0225 - 5.0 * squared(q.x - abs(eye.x) - 0.006));
        c = mix(c, vSecond.rgb, blob(b, vec2(0.019, 0.0042)) * 0.8 * close);
        if ((marks & 8) != 0) {
          // Beard: jaw, chin and upper lip, soft at its edge
          float jaw = smoothstep(eye.y - 0.045, eye.y - 0.075, p.y) * (1.0 - smoothstep(eye.w + 0.012, eye.w - 0.012, p.y) * 0.6);
          float cheek = smoothstep(0.0, 0.022, length(vec2(p.x * 0.9, p.y - mouth.y - 0.03)) - 0.043);
          float rim = max(cheek * jaw, blob(vec2(p.x, p.y - mouth.y - 0.0155), vec2(0.03, 0.007)));
          rim *= 1.0 - 0.9 * lips;
          c = mix(c, vSecond.rgb * 1.15, clamp(rim, 0.0, 1.0) * (0.45 + 0.4 * seed));
        }
      }
      if ((marks & 16) != 0) {
        // Shaved or very short hair, with a clean line
        float hair = smoothstep(0.44, 0.44 + 0.08 + px * 4.0, paint);
        float up = smoothstep(eye.y + 0.015, eye.y + 0.075, p.y);
        c = mix(c, vSecond.rgb * (0.9 + 0.25 * vnoise(p.xy * 400.0 + p.z * 311.0)), hair * mix(0.3 + 0.35 * seed, 0.94, up));
        s.rough = mix(s.rough, 0.85, hair);
      }
      // Warm where blood is near the surface
      c *= mix(vec3(1.0), vec3(1.06, 0.97, 0.95), blob(q - vec2(0.045, eye.y - 0.03), vec2(0.03, 0.025)));
    }
  } else if (zone == EYE) {
    vec2 q = vec2(abs(p.x) - abs(eye.x), p.y - eye.y);
    float iris = 1.0 - smoothstep(0.0058, 0.0072, length(q));
    c = mix(vec3(0.21, 0.18, 0.165), vec3(0.016, 0.009, 0.006), max(iris, 1.0 - seen(0.010, px)));
    s.rough = 0.3;
    s.ao *= 0.55;
  } else if (zone == HAIR) {
    int grows = (marks >> 6) & 7;
    s.rough = 0.62;
    float d = seen(0.012, px);
    if (grows == 1) {
      // Tight curls: a surface of small dark hollows
      float a = vnoise(p.xy * 190.0 + p.z * 97.0) + 0.6 * vnoise(p.zy * 310.0 + p.x * 53.0);
      c *= mix(1.0, 0.45 + 0.75 * a, d);
      N = normalize(N + d * 0.55 * (vec3(vnoise(p.yz * 170.0), vnoise(p.xz * 170.0 + 31.0), vnoise(p.xy * 170.0 + 57.0)) - 0.5));
      s.rough = 0.95;
    } else if (grows == 2) {
      // Locs and braids: ropes side by side, each with its own twist
      float a = atan(p.x, p.z + 0.01) * 0.1 / 0.0115, rope = abs(fract(a) - 0.5) * 2.0, id = floor(a);
      float down = smoothstep(mouth.w - 0.02, mouth.w - 0.06, p.y);
      c *= mix(1.0, (0.35 + 0.85 * (1.0 - rope * rope)) * (0.85 + 0.3 * sin(p.y * 520.0 + id * 2.0 + a * 6.0)), d * down);
      s.rough = 0.85;
    } else {
      float a = atan(p.x, p.z) * 60.0 + p.y * 14.0;
      float strand = vnoise(vec2(a, p.y * 9.0)) * 0.6 + vnoise(vec2(a * 2.7, p.y * 21.0)) * 0.4;
      c *= mix(1.0, 0.6 + 0.8 * strand, seen(0.02, px));
      s.rough = 0.42;
    }
  } else if (zone == GLOW) {
    // A screen in use
    c = vec3(0.02);
    s.rough = 0.15;
    if ((marks & 32) != 0 && gl_FrontFacing) s.emissive = mix(vec3(0.62, 0.8, 1.0), vec3(1.0, 0.95, 0.85), seed) * mix(0.16, 0.05, uNight);
  } else {
    int mask = marks >> 9;
    if (zone == TOP) {
      c = woven(c, vSecond.rgb, pattern, p, px, seed);
      // Folds and seams that the painter of the pattern put there
      c *= mix(1.0, 0.72 + 0.56 * paint, 0.6);
      if ((mask & 2) != 0) {
        // Down between seams
        float arm = smoothstep(0.19, 0.22, abs(p.x)), along = mix(p.y, p.y * 0.77 - abs(p.x) * 0.64, arm) / 0.072, f = fract(along) - 0.5, k = seen(0.05, px);
        N = normalize(N + vec3(0.0, 1.0, 0.0) * f * 1.1 * k);
        s.ao *= mix(1.0, 1.0 - 0.55 * smoothstep(0.36, 0.5, abs(f)), k);
      }
    } else if (zone == BOTTOM) {
      if ((mask & 1) != 0) {
        // Washed denim: pale on the thigh and at the seams
        c = mix(c * 0.72, c * 1.55 + 0.012, smoothstep(0.3, 0.85, paint));
      } else c *= mix(1.0, 0.75 + 0.5 * paint, 0.5);
    } else if (zone == SHOES) {
      if (p.y < 0.024 && (mask & 4) != 0) c = mix(c, vec3(0.42, 0.41, 0.39), seen(0.025, px));
      else if (p.y < 0.012) c *= 0.5;
      s.rough = (mask & 4) != 0 ? 0.8 : 0.42;
    } else if (zone == SOLE) {
      c = vec3(0.022);
      s.rough = 0.8;
    } else c *= 0.7 + 0.6 * paint;
    // The weave shows from close by
    c *= 1.0 + (hash12(floor(p.xy * 900.0) + floor(p.z * 900.0)) - 0.5) * 0.12 * seen(0.003, px);
    float edge = pow(1.0 - saturate(dot(N, V)), 3.0);
    c *= 1.0 + 0.7 * edge; // fibres stand up along the outline and catch light from behind
  }
  s.albedo = c * mix(1.0, 0.78, uWet * step(2.0, float(zone)));
  // Along the outline a normal between two corners looks away from the eye: cloth is no mirror there
  float facing = dot(N, V);
  if (facing < 0.22) N = normalize(N + V * (0.22 - facing));
  s.normal = N;
  // Lamps stand to one side: what faces the brighter side of the street gets more of their light
  if (uLampLevel > 0.0) {
    vec4 a = lightTexel(vWorld.xz + N.xz * 5.0), b = lightTexel(vWorld.xz - N.xz * 5.0);
    float x = dot(lampLight(a), vec3(0.3, 0.6, 0.1)) + warmLight(a), y = dot(lampLight(b), vec3(0.3, 0.6, 0.1)) + warmLight(b);
    s.ao *= 1.0 + 0.6 * uNight * (x - y) / (x + y + 1e-5);
  }
  outColor = vec4(shadeSurface(s, vWorld), 1.0);
}
