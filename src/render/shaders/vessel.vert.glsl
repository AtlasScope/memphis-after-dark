#include <mad_vertex>
#ifndef GL_ANGLE_multi_draw
#define gl_DrawID _gl_DrawID
uniform int _gl_DrawID;
#endif
precision highp usampler2D;
// Four texels for each copy: place and heading; pitch, roll, scale, spin; paint row, lettering, seed, height of the water;
// fade, light, lamp list, half length.
uniform highp sampler2D batchingTexture;
uniform highp usampler2D batchingIdTexture; // which copy each part of the call draws
in vec4 aPos;   // steps of 1/400 m around 32768, painted part
#ifndef DEPTH_ONLY
uniform sampler2D tPaint;
in vec4 aNrm;
in vec4 aCol;   // sRGB colour, or the measures of a board; material id / 255
in vec4 aGlow;  // luminance code, program, occlusion, number of the window
in vec2 aUv;
out vec3 vWorld, vNormal;
out vec3 vModel, vModelN;   // in the vessel's own axes, metres
out vec2 vUv;
out vec2 vShine;            // luminance kcd/m2, openness
flat out vec3 vColor, vBoard, vLetter;
flat out ivec4 vKind;       // material, flags of the part, program, window number
flat out vec4 vLook;        // seed, lettering, height of the water in the world, fade
flat out vec4 vLit;         // light, lamp list, half length, paint row
#endif
void main() {
  int id = int(texelFetch(batchingIdTexture, ivec2(gl_DrawID & 63, gl_DrawID >> 6), 0).r);
  ivec2 at = ivec2((id & 63) * 4, id >> 6);
  vec4 place = texelFetch(batchingTexture, at, 0), pose = texelFetch(batchingTexture, at + ivec2(1, 0), 0);
  vec3 p = (aPos.xyz - 32768.0) / 400.0;
  int part = int(aPos.w + 0.5);
  float slant = 0.0;
  if ((part & 16) != 0) {
    // A flag. The less wind there is, the lower it hangs (pitch); waves run along it to the free end (spin).
    float fly = -p.z, a = fly * 4.4 + p.y * 1.4 - pose.w, b = fly * 8.1 - p.y * 2.2 - pose.w * 1.7 + 1.0, size = 0.085 * min(fly, 1.1);
    p.x += size * (sin(a) + 0.38 * sin(b));
    slant = size * (4.4 * cos(a) + 3.1 * cos(b));
    p.yz = vec2(p.y - fly * sin(pose.x), -fly * cos(pose.x));
    pose = vec4(0.0, 0.0, pose.z, 0.0);
  }
  float cs = cos(pose.w), ss = sin(pose.w);
  p.yz = vec2(p.y * cs - p.z * ss, p.y * ss + p.z * cs);
  p *= pose.z;
  // Models face -Z: roll about the length, pitch the nose up, then turn to the heading.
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
  n = normalize(n + vec3(0.0, 0.0, n.x * slant));
  n.yz = vec2(n.y * cs - n.z * ss, n.y * ss + n.z * cs);
  vModelN = n;
  n.xy = vec2(n.x * cr + n.y * sr, -n.x * sr + n.y * cr);
  n.yz = vec2(n.y * cp - n.z * sp, n.y * sp + n.z * cp);
  n.xz = vec2(n.x * cy - n.z * sy, n.x * sy + n.z * cy);
  int slot = part & 15, row = int(look.x + 0.5);
  vBoard = aCol.rgb * 255.0;
  vColor = slot > 0 ? texelFetch(tPaint, ivec2(slot, row), 0).rgb : aCol.rgb;
  vLetter = texelFetch(tPaint, ivec2(15, row), 0).rgb;
  vWorld = w;
  vNormal = n;
  vModel = m;
  vUv = aUv / 32.0;
  vShine = vec2(aGlow.x > 0.5 ? pow(10.0, (aGlow.x - 1.0) / 254.0 * 6.0 - 5.0) : 0.0, 1.0 - aGlow.z / 255.0);
  vKind = ivec4(int(aCol.a * 255.0 + 0.5), part, int(aGlow.y + 0.5), int(aGlow.w + 0.5));
  vLook = vec4(look.z, look.y, place.y + look.w, lit.x);
  vLit = vec4(lit.y, lit.z, lit.w, look.x);
  gl_Position = toClip(w);
#endif
}
