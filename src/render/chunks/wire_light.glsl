// Light on something round and too thin to show its sides: the average over the width that faces the camera.
#ifndef WIRE_LIGHT
#define WIRE_LIGHT

/** Share of a triangular pixel, two wide, that lies below u. */
float below(float u) { u = clamp(u, -1.0, 1.0); return 0.5 + u - 0.5 * u * abs(u); }
/** Exact cover of a strip `half` pixels either side of a line that runs x pixels from the middle of this pixel. */
float coverOf(float x, float halfWide) { return below(x + halfWide) - below(x - halfWide); }

/** Cover of a line `d` metres away and `r` thick to either side, where a pixel measures `px` metres. */
float thread(float d, float r, float px) { return coverOf(d / px, r / px); }
/** How much wider things thinner than a pixel are drawn. The eye blurs a line over about one minute of arc, a pixel is up
 *  to four times as coarse and would pale it as much more. This way wires and steel stand as plainly against the sky as
 *  they do for somebody who is there. */
float plainer() { return clamp(uPixel / 0.00033, 1.0, 3.2); }
/** Half the width in pixels at which something `wide` pixels to either side is drawn: never more than a whole pixel of it. */
float plain(float wide) { float w = wide * plainer(); return max(wide, w / sqrt(1.0 + 4.0 * w * w)); }

/**
 * Cover of one face of a lattice beam: two chords and the zigzag between them. at.x metres from the middle line, at.y
 * along the beam, r half its depth. From afar the pattern settles to the share of steel in it.
 */
float lacing(vec2 at, float r, float px) {
  float P = 2.3 * r, z = abs(fract(at.y / (2.0 * P)) - 0.5) * 2.0;
  float bar = thread((at.x - r * (1.0 - 2.0 * z)) * 0.755, 0.026, px), chord = thread(abs(at.x) - r + 0.045, 0.045, px);
  return min(bar + chord, 1.0);
}

/**
 * Exposed radiance of a cylinder along T seen from direction V.
 * shine: share mirrored by bare metal; spread: how far the glint reaches, radians; shade: share of the sun that arrives.
 */
vec3 cylinder(vec3 albedo, float shine, float spread, vec3 T, vec3 V, float shade) {
  float vt = clamp(dot(V, T), -1.0, 1.0);
  vec3 N = normalize(V - T * vt + vec3(0.0, 1e-4, 0.0));
  vec3 out3 = vec3(0.0);
  float lt = clamp(dot(uKeyDir, T), -1.0, 1.0);
  vec3 across = uKeyDir - T * lt;
  float lit = length(across);
  if (lit > 1e-3 && uKeyColor.g > 0.0) {
    vec3 E = uKeyColor * uCloudShadow * shade * uExposure;
    float c = clamp(dot(N, across / lit), -1.0, 1.0), phi = acos(c);
    out3 += albedo / PI * E * lit * ((PI - phi) * c + sin(phi)) * 0.25;
    // The glint: a mirror image of the sun drawn out along the wire, brightest where the wire halves the angle to it
    float a = asin(lt), b = asin(vt), h = 0.5 * (a + b), d = cos(0.5 * (a - b));
    out3 += E * lit * shine * exp(-h * h / (2.0 * spread * spread)) / (spread * 2.5066) * 0.25 * cos(0.5 * phi) / max(d * d, 0.05);
  }
  vec3 up = vec3(0.0, 1.0, 0.0);
  vec3 sky = skyIrradiance(N) * 0.4 + skyIrradiance(normalize(N + up)) * 0.3 + skyIrradiance(normalize(N - up)) * 0.3;
  out3 += albedo / PI * sky;
  out3 += envRadiance(reflect(-V, N), 0.62) * shine * 0.7;
  return out3;
}
#endif
