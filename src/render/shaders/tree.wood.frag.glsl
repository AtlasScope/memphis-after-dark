precision highp float;
out vec4 outColor;
#ifdef THIN
in vec4 vCol;
in vec2 vLine;
void main() {
  float x = abs(vLine.x), r = vLine.y;
  float a = clamp(min(x + 0.5, r) - max(x - 0.5, -r), 0.0, 1.0) * vCol.a;
  if (a < 0.004) discard;
  outColor = vec4(vCol.rgb, a);
}
#else
#include <mad_surface>
in vec3 vWorld;
in vec3 vSideways, vToward;
in vec4 vStem;
in float vOpen;
flat in vec4 vBase;
flat in float vTurn;
void main() {
  if (vBase.a < 0.996 && hash12(gl_FragCoord.xy) > vBase.a) discard;
  float s = clamp(vStem.x, -0.999, 0.999), c = sqrt(1.0 - s * s);
  vec3 side = normalize(vSideways), toward = normalize(vToward - side * dot(vToward, side));
  vec3 n = toward * c + side * s;
  float r = vStem.z, dist = length(uCam - vWorld);
  vec3 bark = vBase.rgb;
  // Furrows run up the trunk and wander; plates break them into lengths.
  float detail = (1.0 - smoothstep(14.0, 45.0, dist)) * smoothstep(0.02, 0.09, r);
  if (detail > 0.0) {
    float u = (vTurn + asin(s)) * max(r, 0.12), v = vStem.y;
    float drift = vnoise(vec2(u * 3.0, v * 1.1)) * 0.10;
    float a = vnoise(vec2((u + drift) * 24.0, v * 3.2)), b = vnoise(vec2((u + drift) * 24.0 + 0.55, v * 3.2));
    float e = vnoise(vec2(u * 70.0, v * 14.0));
    bark *= mix(1.0, mix(0.48, 1.22, smoothstep(0.22, 0.72, a)) * (0.82 + 0.36 * e), detail);
    n = normalize(n + side * (a - b) * 1.6 * detail * c);
  }
  // Moss and algae keep to the shaded north side near the ground.
  float moss = saturate(-n.z * 1.2 - 0.1) * (1.0 - smoothstep(0.2, 3.5, vStem.w)) * smoothstep(0.35, 0.75, vnoise(vec2(vStem.y * 4.0, s * 3.0) + vTurn)) * smoothstep(0.08, 0.2, r);
  bark = mix(bark, vec3(0.050, 0.066, 0.022), moss * 0.55);
  Surface f;
  f.albedo = mix(bark, vec3(0.78, 0.80, 0.84), uSnow * smoothstep(0.35, 0.8, n.y));
  f.normal = n;
  f.rough = mix(0.92, 0.6, uWet);
  f.metal = 0.0;
  f.emissive = vec3(0.0);
  f.ao = vOpen * mix(0.55, 1.0, smoothstep(0.0, 0.9, vStem.w));
  f.translucency = 0.0;
  f.height = vStem.w;
  outColor = vec4(shadeSurface(f, vWorld + n * r), 1.0);
}
#endif
