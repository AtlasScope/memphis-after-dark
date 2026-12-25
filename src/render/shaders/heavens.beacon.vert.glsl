// The planets and the space station: few, bright, and set one by one. Steadier than the stars, because they are discs.
in vec4 aHead;  // direction in the scene; how far it twinkles
in vec4 aTail;  // where it was a moment ago; how wide the dot is at least
in vec4 aLight; // illuminance above the air, klx; share of the way from the tail that passes in one frame
in vec3 aMade;  // light added to make it visible

void main() {
  nowhere();
  vec3 d = aHead.xyz;
  if (d.y < 0.0 || aLight.g + aMade.g <= 0.0) return;
  vec3 air = vec3(0.11, 0.16, 0.27) + uHaze.x * 2500.0;
  vec3 light = aLight.rgb * pow(vec3(10.0), -0.4 * air / (d.y + 0.08));
  float mag = -2.5 * log(max(light.g, 1e-14) / 2.54e-9) / log(10.0);
  // Bright ones dazzle: the eye takes them for bigger than they are.
  float size = uEye.z * max(1.25 + clamp(0.5 - 0.15 * mag, 0.0, 1.2) + 0.5 * (1.0 - smoothstep(-4.5, -1.0, mag)), aTail.w);
  if (!streak(d, aTail.xyz, size, aLight.w, 6.0)) { nowhere(); return; }
  float shiver = 1.0 + aHead.w * (1.0 - smoothstep(0.0, 0.55, d.y)) * sin(uTime * (5.0 + 3.0 * hash11(float(gl_InstanceID) * 31.0)));
  float clear = through(d);
  vSeen = shine(light, size) * shiver * clear;
  vMade = aMade * clear * added();
}
