// Streets, walks and everything painted on them. See src/workers/roads.decode.ts for the corners.
#include <mad_vertex>
in vec4 aCorner; // east, height, north in steps, and the kind
in vec4 aDir;  // surfaces: normal; paint: direction across the line
in vec2 aUv;   // metres along; lanes or metres across
in vec4 aTone;
uniform vec3 uCam;
uniform float uPixel;
uniform float uLift; // flat strips for the distance lie a little deeper than the detailed ones
out vec3 vWorld;
out vec3 vNormal;
out vec2 vUv;
out vec4 vTone;
flat out int vKind;
void main() {
  vec3 w = (modelMatrix * vec4(aCorner.xyz, 1.0)).xyz * vec3(1.0, 1.0, -1.0);
  vKind = int(aCorner.w + 0.5);
  vUv = vec2(aUv.x * 0.02, (aUv.y - 32768.0) * 0.002);
  vTone = aTone;
  if (vKind >= 32) {
    // A line thinner than a pixel is drawn a pixel wide and paler, so it never breaks up into dots.
    vec2 across = normalize(vec2(aDir.x, -aDir.z) + 1e-6);
    vec3 view = w - uCam;
    float d = length(view);
    float along = dot(view.xz, across) / max(d, 0.01);
    float px = d * uPixel / sqrt(max(1.0 - along * along, 0.0009));
    float grow = min(0.75 * px, 6.0) * sign(vUv.y);
    w.xz += across * grow;
    vUv.y += grow;
    vNormal = vec3(0.0, 1.0, 0.0);
  } else {
    vNormal = vec3(aDir.x, aDir.y, -aDir.z);
  }
  w.y += uLift;
  vWorld = w;
  gl_Position = toClip(w);
  // Paint wins over the stone it lies on, also where two triangles bend differently: its depth is that of a point on the
  // same line of sight a centimetre above the street, and at a distance less than a pixel. So do gutters and kerbs over the
  // edges of asphalt and walk, though not over the paint. Ties lie on their own bed.
  float wins = vKind == 9 || vKind == 10 ? 0.6 : vKind >= 32 && vKind != 72 ? 1.0 : 0.0;
  if (wins > 0.0) {
    vec3 view = w - uCam;
    float d = max(length(view), 0.01);
    float rise = wins * (0.012 + 0.0006 * d);
    vec4 q = toClip(w - view / d * min(rise / max(-view.y / d, 0.01), 0.4 * d));
    gl_Position.z = q.z * clamp(gl_Position.w / q.w, 0.5, 2.0);
  }
}
