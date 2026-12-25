/**
 * Counts the textures every shader program uses. Real graphics cards stop at 16 per fragment shader, software
 * rendering does not, so this has to be checked on purpose.
 * node tools/samplers.mjs [--url http://127.0.0.1:5173/] [--q high] [--params "&only=ground,river"]
 */
import { createRequire } from 'node:module'
const require = createRequire(import.meta.url)
const { chromium } = require('@playwright/test')
const args = process.argv.slice(2)
const opt = (n, d) => {
  const i = args.indexOf('--' + n)
  return i >= 0 ? args[i + 1] : d
}
const LIMIT = 16
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const page = await browser.newPage({ viewport: { width: 320, height: 180 } })
await page.goto(`${opt('url', 'http://127.0.0.1:5173/')}?hold=1&q=${opt('q', 'high')}${opt('params', '')}`, { waitUntil: 'load' })
await page.waitForFunction(() => window.mad?.ready(), null, { timeout: 600000 })
const rows = await page.evaluate(async () => {
  const m = window.mad
  await m.still()
  const gl = m.engine.renderer.getContext()
  const kinds = new Set([gl.SAMPLER_2D, gl.SAMPLER_3D, gl.SAMPLER_CUBE, gl.SAMPLER_2D_SHADOW, gl.SAMPLER_2D_ARRAY, gl.SAMPLER_2D_ARRAY_SHADOW, gl.INT_SAMPLER_2D, gl.UNSIGNED_INT_SAMPLER_2D])
  return m.engine.renderer.info.programs.map((p) => {
    const names = []
    for (let i = 0; i < gl.getProgramParameter(p.program, gl.ACTIVE_UNIFORMS); i++) {
      const u = gl.getActiveUniform(p.program, i)
      if (kinds.has(u.type)) for (let k = 0; k < u.size; k++) names.push(u.name)
    }
    return { name: p.name, id: p.id, names }
  })
})
await browser.close()
rows.sort((a, b) => b.names.length - a.names.length)
for (const r of rows.slice(0, 12)) console.log(String(r.names.length).padStart(3), r.name, r.id, r.names.join(' '))
const over = rows.filter((r) => r.names.length > LIMIT)
console.log(`${rows.length} programs, ${over.length} over the limit of ${LIMIT}`)
process.exit(over.length ? 1 : 0)
