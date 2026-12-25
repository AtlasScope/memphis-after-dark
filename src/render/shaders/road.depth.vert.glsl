// Decks and piers as the sun sees them; the corners are those of road.vert.glsl.
in vec4 aCorner;
void main() {
  vec3 w = (modelMatrix * vec4(aCorner.xyz, 1.0)).xyz * vec3(1.0, 1.0, -1.0);
  gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
}
