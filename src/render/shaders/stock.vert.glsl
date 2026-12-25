#include <mad_vertex>
#include <mad_common>
#ifndef GL_ANGLE_multi_draw
#define gl_DrawID _gl_DrawID
uniform int _gl_DrawID;
#endif
precision highp usampler2D;
// Four texels for each copy: place and heading; pitch, roll, metres run, doors or lamps; row of paint, list of lettering,
// number, seed; fade, light, its own words, colours of its boxes.
uniform highp sampler2D batchingTexture;
uniform highp usampler2D batchingIdTexture; // which copy each part of the call draws
in vec4 aPos;   // steps of 1/400 m around 32768, painted part and its flags
in vec4 aGlow;  // luminance code, program, occlusion, height of an axle in half centimetres or a number for the material
in vec2 aUv;    // steps of 1/32 m; on moving parts the place of the hinge and how far a leaf stands out when folded
#ifndef DEPTH_ONLY
uniform sampler2D tPaint;
uniform float uPixel, uNear;
in vec4 aNrm;
in vec4 aCol;   // sRGB colour, material / 255
out vec3 vWorld, vNormal;
out vec3 vModel, vModelN;   // in the car's own axes, metres
out vec2 vUv;
out vec3 vShine;            // luminance kcd/m2, openness, share of the pixel a thin part covers
flat out vec3 vColor, vLetter, vSecond, vThird;
flat out vec3 vEye;         // the camera in the car's own axes
flat out ivec4 vKind;       // material, part and flags, program, free number
flat out vec4 vLook;        // seed, list of lettering, number, words
flat out vec4 vLit;         // fade, light, doors or lamps, pattern
#endif
const int THIN = 32, TURN = 64;

void main() {
  int id = int(texelFetch(batchingIdTexture, ivec2(gl_DrawID & 63, gl_DrawID >> 6), 0).r);
  ivec2 at = ivec2((id & 63) * 4, id >> 6);
  vec4 place = texelFetch(batchingTexture, at, 0), pose = texelFetch(batchingTexture, at + ivec2(1, 0), 0);
  vec3 p = (aPos.xyz - 32768.0) / 400.0;
  int part = int(aPos.w + 0.5), slot = part & 15;
  vec2 spin = vec2(1.0, 0.0);
  if ((part & TURN) != 0) {
    float pivot = aUv.x / 32.0 - 32.0;
    if (aGlow.w > 0.5) {
      // Wheels: metres run over the radius. The front is at -z, so forward means the upper edge moves to -z.
      float r = aGlow.w / 200.0, a = -pose.z / r;
      spin = vec2(cos(a), sin(a));
      vec2 q = p.yz - vec2(r, pivot);
      p.yz = vec2(r, pivot) + vec2(q.x * spin.x - q.y * spin.y, q.x * spin.y + q.y * spin.x);
    } else {
      float how = aUv.y / 32.0;
      bool second = (int(texelFetch(batchingTexture, at + ivec2(3, 0), 0).z + 0.5) & 32768) != 0; // the other end leads
      if (how > 8.0) {
        // The backs of the seats are tipped over when a trolley goes the other way.
        if (second) p.z -= 0.50 + 0.44 * (p.y - 1.61);
      } else if (p.x * pose.w > 0.0 && (how > 0.0 || (pivot < 0.0) != second)) {
        // Leaves fold together against their post and stand out a little. The narrow ones in the slanted corners of a W2
        // swing inwards, and only at the end that leads.
        float open = abs(pose.w);
        p.z = mix(p.z, pivot + (p.z - pivot) * 0.15, open);
        p.x += sign(p.x) * how * open;
      }
    }
  }
  // Cars face -Z: roll about the length, pitch the nose up, then turn to the heading.
  float cp = cos(pose.x), sp = sin(pose.x), cr = cos(pose.y), sr = sin(pose.y), cy = cos(place.w), sy = sin(place.w);
  vec3 m = p;
  p.xy = vec2(p.x * cr + p.y * sr, -p.x * sr + p.y * cr);
  p.yz = vec2(p.y * cp - p.z * sp, p.y * sp + p.z * cp);
  p.xz = vec2(p.x * cy - p.z * sy, p.x * sy + p.z * cy);
  vec3 w = p + place.xyz;
#ifdef DEPTH_ONLY
  gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
#else
  vec4 look = texelFetch(batchingTexture, at + ivec2(2, 0), 0), lit = texelFetch(batchingTexture, at + ivec2(3, 0), 0);
  vec3 n = vec3(aNrm.x, 1.0 - abs(aNrm.x) - abs(aNrm.y), aNrm.y);
  float t = max(-n.y, 0.0);
  n.x += n.x >= 0.0 ? -t : t;
  n.z += n.z >= 0.0 ? -t : t;
  n = normalize(n);
  n.yz = vec2(n.y * spin.x - n.z * spin.y, n.y * spin.y + n.z * spin.x);
  vModelN = n;
  n.xy = vec2(n.x * cr + n.y * sr, -n.x * sr + n.y * cr);
  n.yz = vec2(n.y * cp - n.z * sp, n.y * sp + n.z * cp);
  n.xz = vec2(n.x * cy - n.z * sy, n.x * sy + n.z * cy);
  vShine = vec3(aGlow.x > 0.5 ? pow(10.0, (aGlow.x - 1.0) / 254.0 * 6.0 - 5.0) : 0.0, 1.0 - aGlow.z / 255.0, 1.0);
  if ((part & THIN) != 0) {
    // A rail thinner than a pixel is drawn a pixel wide and covers as much of it as it should. It is gone before the level changes.
    float d = distance(w, uCam), r = aUv.x / 1024.0, least = max(r, d * uPixel * 0.55);
    w += n * (least - r);
    vShine.z = r / least * (1.0 - smoothstep(0.62, 0.95, d / uNear));
  }
  int row = int(look.x + 0.5), boxes = int(lit.w + 0.5);
  if ((slot == 8 || slot == 9) && lit.w >= 0.0) {
    // A container has a row of its own.
    row = slot == 8 ? boxes & 255 : boxes >> 8;
    slot = 1;
  }
  vColor = slot > 0 ? texelFetch(tPaint, ivec2(slot, row), 0).rgb : aCol.rgb;
  vLetter = texelFetch(tPaint, ivec2(15, row), 0).rgb;
  vSecond = texelFetch(tPaint, ivec2(8, row), 0).rgb;
  vThird = texelFetch(tPaint, ivec2(9, row), 0).rgb;
  vec3 e = uCam - place.xyz;
  e.xz = vec2(e.x * cy + e.z * sy, -e.x * sy + e.z * cy);
  e.yz = vec2(e.y * cp + e.z * sp, -e.y * sp + e.z * cp);
  e.xy = vec2(e.x * cr - e.y * sr, e.x * sr + e.y * cr);
  vEye = e;
  vWorld = w;
  vNormal = n;
  vModel = m;
  vUv = aUv / 32.0;
  vKind = ivec4(int(aCol.a * 255.0 + 0.5), part, int(aGlow.y + 0.5), int(aGlow.w + 0.5));
  vLook = vec4(look.w, look.y, look.z, lit.z);
  vLit = vec4(lit.x, lit.y, pose.w, texelFetch(tPaint, ivec2(0, int(look.x + 0.5)), 0).r * 255.0);
  gl_Position = toClip(w);
#endif
}
