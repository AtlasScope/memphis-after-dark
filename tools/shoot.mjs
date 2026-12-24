/**
 * Renders stills from the running app for visual review.
 * node tools/shoot.mjs <shots.json> <outDir> [--w 1280 --h 720 --dpr 1 --q high --url http://127.0.0.1:5173/]
 * shots.json: [{ "name": "...", "time": ISO, "view": { "p": [x,y,z], "t": [x,y,z], "fov": 42 }, "eval": "optional js" }]
 */
import { createRequire } from 'node:module'
import { readFileSync, mkdirSync } from 'node:fs'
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
const base = opt('url', 'http://127.0.0.1:5173/')
const t0 = Date.now()
await page.goto(`${base}?hold=1&q=${opt('q', 'high')}${opt('params', '')}`, { waitUntil: 'load' })
await page.waitForFunction(() => window.mad?.ready(), null, { timeout: +opt('timeout', 420000) }).catch(async (e) => {
  console.log('The page never got ready:', String(e).split('\n')[0], problems.slice(0, 5).join('\n'))
  await browser.close()
  process.exit(1)
})
console.log('ready', Date.now() - t0, 'ms')
for (const s of shots) {
  const a = Date.now()
  const info = await page.evaluate(async (s) => {
    const m = window.mad
    if (s.time) m.time(s.time)
    if (s.view) m.view(s.view)
    if (s.eval) await eval(`(async()=>{${s.eval}})()`)
    // On a busy machine one pass may give up waiting before every tile has arrived.
    for (let i = 0; i < 12; i++) {
      await m.still()
      if (m.world.settled()) break
    }
    return { ...m.gl(), settled: m.world.settled() }
  }, s).catch((e) => ({ error: String(e).slice(0, 600) }))
  await page.screenshot({ path: `${out}/${s.name}.png`, timeout: 120000 })
  console.log(s.name, Date.now() - a, 'ms', JSON.stringify(info))
}
if (problems.length) console.log('PROBLEMS\n' + [...new Set(problems)].slice(0, 12).join('\n---\n'))
await browser.close()
