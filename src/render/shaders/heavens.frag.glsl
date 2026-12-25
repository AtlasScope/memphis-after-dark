in vec3 vP;
in vec3 vLen;
in vec3 vSeen;
in vec3 vMade;
out vec4 outColor;
void main() {
  vec2 q = vP.xy / vP.z, ends = vLen.xy / vP.z;
  vec2 past = max(max(vec2(-q.x), q.x - ends.yx), 0.0); // beyond either end of the blurred dot, and of the whole trail
  float r2 = q.y * q.y + past.x * past.x;
  // A sharp point, and the glare of the eye around it, which only the brightest are strong enough to show.
  float dot_ = exp(-1.6 * r2) + 0.03 * pow(1.0 + 0.6 * r2, -1.5);
  dot_ *= 1.0 - smoothstep(0.6, 1.0, sqrt(r2) / vLen.z);
  float left = 1.0 - clamp(vP.x / max(vLen.x, 1.0), 0.0, 1.0);
  float trail = exp(-3.2 * q.y * q.y - 1.6 * past.y * past.y) * left * left * smoothstep(2.0, 12.0, vLen.x);
  outColor = vec4(vSeen * dot_ + vMade * (exp(-1.6 * dot(q, q)) + 0.42 * trail), 1.0);
}
