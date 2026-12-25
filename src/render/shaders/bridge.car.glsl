// A car of the Mud Island tram: three stiff sections between four points of its beam, so that it bends where the beam does.
in vec4 iFore;  // nose of the car and its first joint, east and south
in vec4 iAft;   // second joint and tail
in float iHigh; // middle of the beam
void couple(inout vec3 p, inout vec3 n) {
  int k = int(p.z > -0.5 * SECTION) + int(p.z > 0.5 * SECTION);
  vec2 a = k == 0 ? iFore.xy : k == 1 ? iFore.zw : iAft.xy;
  vec2 b = k == 0 ? iFore.zw : k == 1 ? iAft.xy : iAft.zw;
  vec2 back = normalize(b - a), right = vec2(back.y, -back.x);
  vec2 q = 0.5 * (a + b) + back * (p.z - float(k - 1) * SECTION) + right * p.x;
  p = vec3(q.x, p.y + iHigh, q.y);
  n = vec3(right.x * n.x + back.x * n.z, n.y, right.y * n.x + back.y * n.z);
}
