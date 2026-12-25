// Steel members, one instance a bar. `aBar` holds the number of the bar and, in its top byte, how far it has faded in.
//
// Two versions: with depth, for members a pixel or two wide and more, all six sides of the section; and THIN, for
// everything finer and for fences and railings, a strip that is never narrower than a pixel and pales instead.
#include <mad_common>
#include <mad_vertex>
uniform float uPixel, uClipY;
in uint aBar;
out vec3 vWorld;
out vec2 vFace;          // metres along the bar and across the face
out vec2 vLine;          // THIN: pixels from the middle line, half the width in pixels
out vec2 vShow;          // place in the light show
out float vLamp;         // klx from the roadway lamps
flat out vec4 fFace;     // half the face across, length, period of the pattern, cover
flat out vec4 fNormal;   // outward normal, seed
flat out vec4 fAxis;     // along the bar, 1 on the inner side of a hollow section
flat out ivec4 fKind;    // pattern, shape, paint and above it the open sky in 1/31, light group
flat out vec3 fGlow0, fGlow1; // show light at both ends, klx
flat out float vBelong;

const float OUT = 0.9; // pixels of soft edge

vec3 showAt(int group, vec2 s) {
  if (group == ARCH || group == INNER) return mix(flood(1, s.x), flood(0, s.x), s.y) * (group == INNER ? 0.45 : 1.0);
  if (group == NORTH) return flood(2, s.x);
  if (group == STRIP || group == FENCE) return flood(3, s.x);
  return vec3(0.0);
}

void hide() { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); }

void main() {
  Bar r = barOf(aBar & 0xffffffu);
  if (r.below && uCam.y > max(r.p0.y, r.p1.y)) { hide(); return; }
  float fade = float(aBar >> 24) / 255.0;
  vec3 mid = 0.5 * (r.p0 + r.p1);
  int corner = gl_VertexID & 3;
  float end = corner == 1 || corner == 2 ? 1.0 : 0.0, v = corner >= 2 ? 1.0 : -1.0;
  vec3 p = mix(r.p0, r.p1, end);
  vFace = vec2(end * r.len, 0.0);
  vShow = mix(r.show.xy, r.show.zw, end);
  vLamp = mix(r.lamp.x, r.lamp.y, end);
  vLine = vec2(0.0, 1e3);
  vBelong = belongsTo(r.channel);
  fGlow0 = showAt(r.group, r.show.xy);
  fGlow1 = showAt(r.group, r.show.zw);
  fAxis = vec4(r.a, 0.0);
  fNormal = vec4(r.n, r.seed);
  fFace = vec4(1.0, r.len, r.period, fade);
  fKind = ivec4(PLAIN, r.shape, r.paint | int(r.open * 31.0 + 0.5) << 8, r.group);
  vWorld = p;

#ifdef THIN
  vec3 toCam = uCam - p;
  float dist = max(length(toCam), 0.05), px = dist * uPixel;
  vec3 V = toCam / dist, side = cross(r.a, V);
  float s = length(side);
  side = s > 1e-3 ? side / s : r.n;
  float tilt = dot(r.b, side);
  if (r.shape == SCREEN) {
    // A flat screen in its true place. Seen edge on, it still covers a pixel.
    float h = 0.5 * r.d, hp = h * abs(tilt) / px;
    float grow = h + OUT * px / max(abs(tilt), 0.02);
    vec3 o = abs(tilt) > 0.02 ? r.b * v * grow : side * v * OUT * px;
    fFace.x = h;
    fKind.x = r.pat.x;
    fNormal.xyz = r.n * (dot(r.n, V) < 0.0 ? -1.0 : 1.0);
    vFace.y = v * grow;
    vLine = vec2(v * (hp + OUT), hp);
    p += o;
  } else {
    float across = dot(r.n, side);
    float faceN = r.d * abs(tilt), faceB = r.w * abs(across), hw = 0.5 * (faceN + faceB);
    float cover = 1.0;
    if (r.shape == ROUND) {
      hw = 0.5 * r.w;
      fNormal.xyz = normalize(cross(side, r.a));
      fKind.x = r.pat.x == LEDS ? LEDS : PLAIN;
    } else {
      int lid = dot(r.b, V) > 0.0 ? r.pat.y : r.pat.z;
      float cn = meanCover(r.pat.x, 0.5 * r.d, r.period), cb = meanCover(lid, 0.5 * r.w, r.period);
      // Through the holes in one side the other side shows
      if (r.shape == OPEN) { cn = 1.0 - (1.0 - cn) * (1.0 - cn); cb = 1.0 - (1.0 - cb) * (1.0 - cb); }
      cover = (cn * faceN + cb * faceB) / max(faceN + faceB, 1e-4);
      fNormal.xyz = normalize(r.n * sign(dot(r.n, V)) * faceN + r.b * sign(dot(r.b, V)) * faceB + 1e-5);
      p += V * min(0.5 * min(r.w, r.d), 0.3 * dist);
    }
    float hp = hw / px;
    fFace.x = hw;
    fFace.w *= cover;
    vLine = vec2(v * (hp + OUT), hp);
    vFace.y = v * (hw + OUT * px);
    p += side * v * (hw + OUT * px);
  }
#else
  // Sides facing away come first in the index, so that they lie behind the holes of the ones facing the camera.
  int q = gl_VertexID >> 2;
  vec3 view = uCam - mid;
  float cn = dot(view, r.n), cb = dot(view, r.b), sn = cn < 0.0 ? -1.0 : 1.0, sb = cb < 0.0 ? -1.0 : 1.0;
  float hw = 0.5 * r.w, hd = 0.5 * r.d;
  vec3 n = r.n, across = r.b, o = vec3(0.0);
  float h = hd, inner = 0.0;
  int pat = r.pat.x;
  bool drawn = true;
  if (r.shape == ROUND) {
    vec3 f = view - r.a * dot(view, r.a);
    f = normalize(f + r.n * 1e-5);
    vec3 g = cross(r.a, f);
    float t = (float(q) - 3.0 + 0.5 * (v + 1.0)) * PI / 6.0;
    // Out to where the outline of the round bar is seen from this near
    n = f * cos(t) + g * sin(t);
    o = n * hw;
    h = hw * PI / 2.0;
    vFace.y = t * hw;
    fNormal.xyz = f;
    pat = r.pat.x;
  } else {
    if (r.shape == BOX) {
      if (q < 3) drawn = false;
      else if (q == 3) { n = r.n * sn; o = n * hw; drawn = abs(cn) > hw; }
      else if (q == 4) { n = r.b * sb; o = n * hd; across = r.n; h = hw; pat = sb > 0.0 ? r.pat.y : r.pat.z; drawn = abs(cb) > hd; }
      else {
        float ce = dot(view, r.a), se = ce < 0.0 ? -1.0 : 1.0;
        n = r.a * se;
        p = mid + r.a * se * r.len * 0.5;
        o = r.n * (end * 2.0 - 1.0) * hw;
        vFace.x = (end * 2.0 - 1.0) * hw;
        pat = PLAIN;
        drawn = abs(ce) > r.len * 0.5;
      }
    } else if (r.shape == OPEN) {
      bool back = q < 3;
      int k = q % 3;
      float turn = back ? -1.0 : 1.0;
      if (k == 0) { o = r.n * sn * turn * hw; n = r.n * sn; if (!back && abs(cn) < hw) n = -n; }
      else if (k == 1) {
        float sd = sb * turn;
        o = r.b * sd * hd; n = r.b * sb; if (!back && abs(cb) < hd) n = -n;
        across = r.n; h = hw; pat = sd > 0.0 ? r.pat.y : r.pat.z;
      } else drawn = false;
      inner = back ? 1.0 : 0.0;
    } else if (r.shape == IBEAM) {
      float t = clamp(0.03 * r.d, 0.014, 0.045);
      if (q == 0) { n = r.n * sn; h = hd - t; }
      else if (q < 3) {
        float up = q == 1 ? 1.0 : -1.0;
        // The camera sees the upper or the lower face of each flange
        float face = cb > up * hd ? 1.0 : -1.0;
        o = r.b * (up * hd - (up * face > 0.0 ? 0.0 : up * t));
        n = r.b * face; across = r.n; h = hw; pat = q == 1 ? r.pat.y : r.pat.z;
        inner = up * face > 0.0 ? 0.0 : 0.5;
      } else if (q < 5) {
        // The rim of a flange, a few centimetres high: never less than a pixel, paler instead
        float up = q == 3 ? 1.0 : -1.0, far = length(uCam - p), wide = max(t, far * uPixel / max(abs(cn) / length(view), 0.3));
        o = r.n * sn * hw + r.b * up * (hd - 0.5 * t);
        n = r.n * sn; h = 0.5 * wide; pat = PLAIN;
        fFace.w *= t / wide;
      } else drawn = false;
    } else if (r.shape == BARS) {
      if (q == 0 || q == 5) {
        float sd = q == 0 ? -sb : sb;
        o = r.b * sd * hd; n = r.b * sb; across = r.n; h = hw; pat = EDGES;
        inner = q == 0 ? 1.0 : 0.0;
      } else {
        o = r.n * sn * r.w * (float(q - 1) / 3.0 - 0.5);
        n = r.n * sn;
        inner = q == 4 ? 0.0 : 0.6;
      }
    }
    if (pat == NONE) drawn = false;
    vFace.y = v * h;
    o += across * v * h;
    fNormal.xyz = n;
  }
  fAxis.w = inner;
  fFace.x = h;
  fKind.x = pat;
  p += o;
  if (!drawn) { hide(); return; }
#endif
  vWorld = p;
  if (max(r.p0.y, r.p1.y) + 0.5 * r.d < uClipY || fFace.w <= 0.002) { hide(); return; }
  gl_Position = toClip(p);
}
