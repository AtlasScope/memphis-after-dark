#include <mad_vertex>
#ifndef GL_ANGLE_multi_draw
#define gl_DrawID _gl_DrawID
uniform int _gl_DrawID;
#endif
precision highp usampler2D;
// Seven texels for each copy: place and heading; pitch, roll, scale, bend of the wings; gear, flaps, spoilers, reversers;
// cargo door, angle of what turns, paint, seed; cabin, logo lamps, how blurred the propellers are, model; ground, fade;
// four floodlight masts around it, each packed into one number.
uniform highp sampler2D batchingTexture;
uniform highp usampler2D batchingIdTexture;
// One row for each model: sizes, fin, then three texels for each moving part (kind and driver, pivot, axis).
uniform highp sampler2D tJoints;
in vec4 aPos;   // steps of 1/400 m around 32768; painted part
in vec4 aNrm;   // z is set on the mirrored half
in vec4 aCol;   // sRGB, material / 255
in vec4 aGlow;  // luminance code, program or word, occlusion, moving part
#ifndef DEPTH_ONLY
in vec2 aUv;
out vec3 vWorld, vNormal, vModel;
out vec2 vUv;
out vec2 vShine;       // luminance kcd/m2, openness
flat out vec3 vColor;
flat out ivec4 vKind;  // material, painted part, word, moving part
flat out vec4 vLook;   // paint, seed, cabin, logo lamps
flat out vec4 vState;  // cargo door, blur, angle, ground height
flat out vec4 vTurn;   // cosine and sine of the heading, model, fade
flat out vec4 vMastE, vMastS; // east and south of the four masts
#endif

vec3 about(vec3 p, vec3 axis, float a) {
  float c = cos(a), s = sin(a);
  return p * c + cross(axis, p) * s + axis * dot(axis, p) * (1.0 - c);
}

void main() {
  int id = int(texelFetch(batchingIdTexture, ivec2(gl_DrawID & 63, gl_DrawID >> 6), 0).r);
  ivec2 at = ivec2((id & 31) * 7, id >> 5);
  vec4 place = texelFetch(batchingTexture, at, 0), pose = texelFetch(batchingTexture, at + ivec2(1, 0), 0);
  vec4 state = texelFetch(batchingTexture, at + ivec2(2, 0), 0), more = texelFetch(batchingTexture, at + ivec2(3, 0), 0);
  vec4 lit = texelFetch(batchingTexture, at + ivec2(4, 0), 0), last = texelFetch(batchingTexture, at + ivec2(5, 0), 0);
  int model = int(lit.w + 0.5), piece = int(aGlow.w + 0.5), mat = int(aCol.a * 255.0 + 0.5);
  float side = aNrm.z > 0.5 ? -1.0 : 1.0;
  vec3 p = (aPos.xyz - 32768.0) / 400.0;
  vec3 n = vec3(aNrm.x, 1.0 - abs(aNrm.x) - abs(aNrm.y), aNrm.y);
  float t = max(-n.y, 0.0);
  n.x += n.x >= 0.0 ? -t : t;
  n.z += n.z >= 0.0 ? -t : t;
  n = normalize(n);
  vec3 m = p;
  p.x *= side; n.x *= side;
  if (piece > 0) {
    vec4 how = texelFetch(tJoints, ivec2(3 + piece * 3, model), 0);
    if (how.w > 0.5) {
      vec3 pivot = texelFetch(tJoints, ivec2(4 + piece * 3, model), 0).xyz, axis = texelFetch(tJoints, ivec2(5 + piece * 3, model), 0).xyz;
      int kind = int(how.x + 0.5), driver = int(how.y + 0.5);
      float v = driver < 4 ? state[driver] : more[driver - 4];
      if (kind == 1) p += axis * v;
      else {
        float full = length(axis);
        vec3 k = axis / full;
        float a = kind == 2 ? v : kind == 3 ? full * (1.0 - v) : full * v;
        p = pivot + about(p - pivot, k, a);
        n = about(n, k, a);
        if (kind == 3 && v < 0.02) p = pivot; // folded away behind its doors
      }
    }
  }
  if (mat == 28 && lit.z > 0.6) p = vec3(0.0, p.y, 0.0); // blades too fast to see
  vec4 size = texelFetch(tJoints, ivec2(0, model), 0);
  float f = clamp((abs(p.x) - size.x) / (size.y - size.x), 0.0, 1.0);
  if (p.z < size.z) p.y += pose.w * f * f;
  p.x *= side; n.x *= side;
  p *= pose.z;
  float cp = cos(pose.x), sp = sin(pose.x), cr = cos(pose.y), sr = sin(pose.y), cy = cos(place.w), sy = sin(place.w);
  p.xy = vec2(p.x * cr + p.y * sr, -p.x * sr + p.y * cr);
  p.yz = vec2(p.y * cp - p.z * sp, p.y * sp + p.z * cp);
  p.xz = vec2(p.x * cy - p.z * sy, p.x * sy + p.z * cy);
  vec3 w = p + place.xyz;
#ifdef DEPTH_ONLY
  gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
#else
  n.xy = vec2(n.x * cr + n.y * sr, -n.x * sr + n.y * cr);
  n.yz = vec2(n.y * cp - n.z * sp, n.y * sp + n.z * cp);
  n.xz = vec2(n.x * cy - n.z * sy, n.x * sy + n.z * cy);
  vWorld = w;
  vNormal = n;
  vModel = m;
  vUv = aUv / 32.0;
  vShine = vec2(aGlow.x > 0.5 ? pow(10.0, (aGlow.x - 1.0) / 254.0 * 6.0 - 5.0) : 0.0, 1.0 - aGlow.z / 255.0);
  vColor = aCol.rgb;
  vKind = ivec4(mat, int(aPos.w + 0.5), int(aGlow.y + 0.5), piece);
  vLook = vec4(more.z, more.w, lit.x, lit.y);
  vState = vec4(more.x, lit.z, more.y, last.x);
  vTurn = vec4(cy, sy, lit.w, last.y);
  vec4 masts = texelFetch(batchingTexture, at + ivec2(6, 0), 0), high = floor(masts / 4096.0);
  vMastE = place.x + high / 10.0 - 204.8;
  vMastS = place.z + (masts - high * 4096.0) / 10.0 - 204.8;
  gl_Position = toClip(w);
#endif
}
