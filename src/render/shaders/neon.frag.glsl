// Light of a tube as an eye or a camera set for the street sees it.
in vec2 vP;
flat in vec4 vTube;
flat in vec4 vGas;
in vec3 vDay;
uniform vec4 uGlass; // luminance of a tube, kcd/m2; exposure at which its colour burns out; the same for the hot core; glare
out vec4 outColor;
void main() {
  float r = vTube.x, len = vTube.y, px = vTube.z, light = vTube.w;
  float beside = vP.x - clamp(vP.x, 0.0, len);
  float d2 = beside * beside + vP.y * vP.y, d = sqrt(d2);
  float wide = max(r, 0.55 * px);
  float cover = saturate((wide - d) / px + 0.5) * min(r / wide, 1.0);
  // Glare of lens and eye around the line, summed up over its length so that one piece runs into the next.
  float glare = 0.0;
  if (vGas.w > 0.0 && d < vGas.w) {
    float soft = 1.5 * r * r + 0.25 * px * px, D = sqrt(vP.y * vP.y + soft);
    glare = len > 0.001 ? r * (atan((len - vP.x) / D) + atan(vP.x / D)) / (PI * D) : 1.5 * r * r / (d2 + soft);
    float edge = 1.0 - d2 / (vGas.w * vGas.w);
    glare *= uGlass.w * light * edge * edge;
  }
  if (cover + glare <= 0.003) discard;
  float t = min(d / wide, 1.0);
  float near = smoothstep(0.7, 2.2, r / px); // wide enough to show its own roundness
  float core = 1.0 - t * t;
  // The gas shines from its whole depth: brightest where one looks through the middle, all colour at the edge.
  float shape = mix(1.0, 0.16 + 0.84 * core * core, near);
  // A line thinner than a pixel still burns it out, but less so the less of it is covered: letters stay letters.
  float burnt = (1.0 - exp(-light * shape / uGlass.y)) * sqrt(cover);
  float hot = mix(0.35, smoothstep(0.2, 0.9, core), near) * smoothstep(1.0, 12.0, light);
  vec3 shine = mix(film(vGas.rgb, 2.5) * uGlass.y, (film(vGas.rgb, 14.0) * 0.85 + 0.15) * uGlass.z, hot);
  vec3 glass = vDay * mix(0.17, 0.1 + 0.12 * core, near) * cover;
  float a = max(cover, burnt);
  outColor = vec4(glass * (1.0 - burnt) + pure(shine) * burnt + pure(vGas.rgb) * glare * (1.0 - a), a);
}
