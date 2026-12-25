// See firefly.vert.glsl. Lights are added to the picture (alpha 0), bodies cover what is behind them.
#include <mad_common>
in vec2 vP;
in vec3 vTint;
flat in vec4 vForm;
out vec4 color;

void main() {
  vec2 p = vP;
  int form = int(vForm.x + 0.5);
  if (form == 0) {
    // A small bright core in a soft glow, fading towards where it came from
    float d = length(vec2(max(abs(p.x) - vForm.y, 0.0), p.y)), new = vForm.y > 0.05 ? smoothstep(-1.3, 1.0, p.x / vForm.y) : 1.0;
    color = vec4(vTint * new * (0.85 * exp(-14.0 * d * d) + 0.1 * exp(-3.0 * d * d)) * (1.0 - smoothstep(0.75, 1.0, d)), 0.0);
  } else if (form == 1) {
    float r = dot(p, p), q = r + vForm.y * vForm.y;
    color = vec4(vTint * vForm.y / (q * sqrt(q)) * (1.0 - smoothstep(0.35, 1.0, sqrt(r) / vForm.z)), 0.0);
  } else if (form == 2) {
    // A thick head and chest in front, a thin tail
    float wide = p.x > 0.35 ? 1.0 : 0.42;
    if (abs(p.y) > wide) discard;
    color = vec4(vTint * (p.x > 0.35 ? 0.6 : 1.0), 1.0) * vForm.y;
  } else if (form == 3) {
    float x = abs(p.x), one = p.y + 0.42 + 0.16 * x, two = p.y - 0.12 - 0.22 * x, chord = 0.17 * sqrt(max(1.0 - x * x * x, 0.0)) * smoothstep(0.0, 0.25, x + 0.05);
    float a = max(1.0 - smoothstep(chord * 0.7, chord + 0.06, abs(one)), 1.0 - smoothstep(chord * 0.8, chord * 1.3 + 0.06, abs(two)));
    color = vec4(vTint, 1.0) * vForm.y * a * (1.0 + 1.4 * step(0.86, x) * step(abs(one), 0.09)); // a dark spot near the tip
  } else {
    // Orange with black veins, a black edge with two rows of white dots
    float u = p.x, v = p.y;
    float front = -0.16 - 0.72 * pow(u, 0.72), rear = 0.1 - 0.66 * u * u;
    float fore = min(v - front, rear - v), hind = 0.43 - length((p - vec2(0.36, 0.3)) * vec2(1.05, 0.78));
    float inside = max(fore, hind);
    if (inside < 0.0 || u > 0.985) discard;
    float edge = min(inside, (1.0 - u) * 0.9), px = max(fwidth(u), 1e-4);
    float angle = atan(v - 0.02, u + 0.02), veins = 1.0 - smoothstep(0.05, 0.05 + 6.0 * px, abs(fract(angle * 3.1) - 0.5) * (0.35 + u));
    vec3 c = mix(vec3(0.66, 0.235, 0.022), vec3(0.018, 0.013, 0.012), max(veins * 0.85, 1.0 - smoothstep(0.055, 0.075, edge)));
    float dots = smoothstep(0.55, 0.8, sin(angle * 38.0)) * smoothstep(0.012, 0.022, edge) * (1.0 - smoothstep(0.034, 0.046, edge)) * (1.0 - smoothstep(0.02, 0.06, px));
    c = mix(c, vec3(0.75), dots);
    color = vec4(vTint * c, 1.0) * vForm.y;
  }
}
