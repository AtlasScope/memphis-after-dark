/**
 * Renders stills from the running app for visual review.
 * node tools/shoot.mjs <shots.json> <outDir> [--w 1280 --h 720 --dpr 1 --q high --url http://127.0.0.1:5173/ --page]
 * --page takes the whole page with its interface (add --params "&ui=1"); without it the picture comes straight from the canvas.
 * shots.json: [{ "name": "...", "time": ISO, "view": { "p": [x,y,z], "t": [x,y,z], "fov": 42 }, "eval": "optional js" }]
 */
import { createRequire } from 'node:module'
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs'
const require = createRequire(import.meta.url)
const { chromium } = require('@playwright/test')
const args = process.argv.slice(2)
const opt = (n, d) => { const i = args.indexOf('--' + n); return i >= 0 ? args[i + 1] : d }
const shots = JSON.parse(readFileSync(args[0], 'utf8'))
const out = args[1]
mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const page = await browser.newPage({ viewport: { width: +opt('w', 1280), height: +opt('h', 720) }, deviceScaleFactor: +opt('dpr', 1) })
const problems = []
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') problems.push(m.text().slice(0, 1800)) })
page.on('pageerror', (e) => problems.push('pageerror ' + String(e).slice(0, 1200)))
page.on('crash', () => {
  console.log('The page crashed, most likely for want of memory')
  process.exit(1)
})
const base = opt('url', 'http://127.0.0.1:5173/')
const t0 = Date.now()
await page.goto(`${base}?hold=1&q=${opt('q', 'high')}${opt('params', '')}`, { waitUntil: 'load' })
await page.waitForFunction(() => window.mad?.ready(), null, { timeout: +opt('timeout', 420000) }).catch(async (e) => {
  console.log('The page never got ready:', String(e).split('\n')[0], problems.slice(0, 5).join('\n'))
  await browser.close()
  process.exit(1)
})
console.log('ready', Date.now() - t0, 'ms')
const whole = args.includes('--page')
for (const s of shots) {
  const a = Date.now()
  const info = await page
    .evaluate(
      async ({ s, whole }) => {
        const m = window.mad
        const { stage, clock } = m.app
        if (s.time) m.time(s.time)
        if (s.view) m.view(s.view)
        if (s.eval) await eval(`(async()=>{${s.eval}})()`)
        // Everything the view needs has to be here before the one expensive drawing; on a busy machine that takes a while.
        const t0 = performance.now()
        for (let i = 0; performance.now() - t0 < 240000; i++) {
          stage.update(clock.ms, 0, 1, true)
          m.engine.scene.updateMatrixWorld()
          m.world.beforePass(m.engine.camera, 'main', m.G.uPixel.value)
          if (i > 1 && m.world.settled()) break
          await new Promise((ok) => setTimeout(ok, 60))
        }
        const waited = Math.round(performance.now() - t0)
        await m.still()
        let png = null
        if (!whole) {
          // The drawing buffer is valid until this task ends.
          const canvas = m.engine.renderer.domElement
          const copy = new OffscreenCanvas(canvas.width, canvas.height)
          copy.getContext('2d').drawImage(canvas, 0, 0)
          const bytes = new Uint8Array(await (await copy.convertToBlob({ type: 'image/png' })).arrayBuffer())
          let text = ''
          for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768))
          png = btoa(text)
        }
        const late = m.world.settled() ? undefined : m.world.systems.filter((x) => x.settled && !x.settled()).map((x) => x.name)
        return { png, ...m.gl(), waited, late }
      },
      { s, whole },
    )
    .catch((e) => ({ error: String(e).slice(0, 600) }))
  const { png, ...rest } = info
  if (png) writeFileSync(`${out}/${s.name}.png`, Buffer.from(png, 'base64'))
  else if (!info.error) await page.screenshot({ path: `${out}/${s.name}.png`, timeout: 300000 })
  console.log(s.name, Date.now() - a, 'ms', JSON.stringify(rest))
}
if (problems.length) console.log('PROBLEMS\n' + [...new Set(problems)].slice(0, 12).join('\n---\n'))
await browser.close()
