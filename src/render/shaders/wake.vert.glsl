// Wakes seen from straight above, drawn into three squares of one texture: near, middle and far. A fourth square takes the
// light that boats throw on the water. Every strip is drawn once for each square.
in vec2 aPlace;  // east, north
in vec4 aStrip;  // metres astern of the source, metres to starboard, speed through the water, kind
in vec4 aBoat;   // half width of the source, engine, metres along the track of the water itself, fade
in float aLong;  // how far the hull reaches astern of the source
in float iTile;
uniform vec4 uTiles[4]; // east and north of the middle, half width, 1 when it is used
out vec4 vStrip, vBoat;
out vec2 vIn;
out float vLong, vTexel;
void main() {
  int k = int(iTile + 0.5);
  vec4 t = uTiles[k];
  bool lamp = aStrip.w > 7.5;
  vec2 p = (aPlace - t.xy) / t.z;
  vStrip = aStrip; vBoat = aBoat; vIn = p; vLong = aLong;
  vTexel = t.z * 2.0 / TILE_PIXELS;
  vec2 corner = vec2(k & 1, k >> 1);
  gl_Position = t.w < 0.5 || lamp != (k == 3) ? vec4(2.0, 2.0, 2.0, 1.0) : vec4((p * 0.5 + 0.5 + corner) - 1.0, 0.0, 1.0);
}
