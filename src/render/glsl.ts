/** Registers the project's GLSL chunks with Three.js so shaders can `#include <mad_*>` them. */
import { ShaderChunk } from 'three'

const chunks = import.meta.glob<string>('./chunks/*.glsl', { query: '?raw', import: 'default', eager: true })
for (const [path, source] of Object.entries(chunks)) {
  const name = path.slice(path.lastIndexOf('/') + 1, -'.glsl'.length)
  ;(ShaderChunk as unknown as Record<string, string>)[name] = source
}
