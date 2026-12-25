/**
 * Films the running app, frame by frame. A stepped clock takes the place of the page's own, so the film runs smoothly however
 * slowly this machine draws, and what it shows is the real page with its real controls. A dot marks the pointer.
 *
 * node tools/record.mjs <story.mjs> <out.mp4> [--w 1280 --h 720 --dpr 1 --q medium --fps 30 --touch --frames <dir> --url http://127.0.0.1:5173/]
 *
 * A story is a module: export default async (film) => { await film.open(); await film.run(8); await film.drag([640, 360], [820, 330], 3) }
 */
import { createRequire } from 'node:module'
import { spawnSync } from 'node:child_process'
import { existsSync, mkdirSync, readdirSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
const require = createRequire(import.meta.url)
const { chromium } = require('@playwright/test')

const args = process.argv.slice(2)
const opt = (n, d) => {
  const i = args.indexOf('--' + n)
  return i >= 0 ? args[i + 1] : d
}
const [story, out] = args
const [w, h, fps] = [+opt('w', 1280), +opt('h', 720), +opt('fps', 30)]
const touch = args.includes('--touch')
const folder = resolve(opt('frames', out + '.frames'))
mkdirSync(folder, { recursive: true })
const TICK = Math.round(1000 / fps)

const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const context = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: +opt('dpr', 1), hasTouch: touch, isMobile: touch })
const page = await context.newPage()
const problems = new Set()
page.on('pageerror', (e) => problems.add('pageerror ' + String(e).slice(0, 600)))
page.on('console', (m) => {
  if (m.type() === 'error') problems.add(m.text().slice(0, 600))
})
page.on('crash', () => {
  console.log('The page crashed, most likely for want of memory')
  process.exit(1)
})

let count = 0
let pointer = null
const smooth = (t) => t * t * (3 - 2 * t)

const film = {
  page,
  /** Opens the app and stops its clock just before the first frame. */
  async open(address = '') {
    await page.clock.install({ time: new Date(opt('now', '2026-12-24T17:00:00-06:00')) })
    const url = new URL(address, opt('url', 'http://127.0.0.1:5173/'))
    if (!url.searchParams.has('q')) url.searchParams.set('q', opt('q', 'medium'))
    await page.goto(url.href, { waitUntil: 'load' })
    await page.waitForFunction(() => window.mad?.ready(), null, { timeout: 600000, polling: 100 })
    // The clock runs on while the order travels to the page, so it has to aim a little ahead.
    for (let ahead = 1000; ; ahead *= 3) {
      const at = await page.evaluate((a) => Date.now() + a, ahead)
      if (
        await page.clock.pauseAt(new Date(at)).then(
          () => true,
          (e) => ahead > 20000 && Promise.reject(e),
        )
      )
        break
    }
    // One picture for every tick, instead of the sixty a second of the test clock.
    await page.evaluate((tick) => {
      window.requestAnimationFrame = (f) => window.setTimeout(() => f(performance.now()), tick)
      window.cancelAnimationFrame = (id) => window.clearTimeout(id)
      const dot = document.createElement('div')
      dot.id = 'recorder-dot'
      dot.style.cssText =
        'position:fixed;z-index:9999;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;pointer-events:none;border:2px solid #fff;background:#fff5;box-shadow:0 0 6px #0008;display:none'
      document.body.append(dot)
    }, TICK)
  },
  /** One frame: a tick of the clock, time for data that is on its way, a picture. */
  async frame() {
    count++
    const path = `${folder}/${String(count).padStart(6, '0')}.jpg`
    await page.clock.runFor(TICK)
    for (let i = 0; i < 40 && !(await page.evaluate(() => window.mad.world.settled())); i++) await new Promise((ok) => setTimeout(ok, 50))
    await page.evaluate((p) => {
      const d = document.getElementById('recorder-dot')
      d.style.display = p ? 'block' : 'none'
      if (p) {
        d.style.left = p[0] + 'px'
        d.style.top = p[1] + 'px'
      }
    }, pointer)
    await page.screenshot({ path, type: 'jpeg', quality: 93, timeout: 600000 })
    if (count % fps === 0) console.log(`${count / fps} s`)
  },
  async run(seconds) {
    for (let i = 0; i < Math.round(seconds * fps); i++) await film.frame()
  },
  /** A drag with an easy start; `hold` seconds before letting go throw nothing. */
  async drag(from, to, seconds, hold = 0.2) {
    pointer = [...from]
    await page.mouse.move(...from)
    await film.run(0.3)
    await page.mouse.down()
    const n = Math.round(seconds * fps)
    for (let i = 1; i <= n; i++) {
      const k = smooth(i / n)
      pointer = [from[0] + (to[0] - from[0]) * k, from[1] + (to[1] - from[1]) * k]
      await page.mouse.move(...pointer)
      await film.frame()
    }
    await film.run(hold)
    await page.mouse.up()
    pointer = null
  },
  /** Presses what a visitor would press. */
  async press(locator) {
    const b = await locator.boundingBox()
    pointer = [b.x + b.width / 2, b.y + b.height / 2]
    await page.mouse.move(...pointer)
    await film.run(0.35)
    await page.mouse.down()
    await film.frame()
    await page.mouse.up()
    await film.run(0.25)
    pointer = null
  },
  state: () => page.evaluate(() => ({ ms: window.mad.clock.ms, rate: window.mad.clock.rate, pose: { ...window.mad.rig.pose } })),
  log: (...a) => console.log(...a),
}

try {
  await (await import(pathToFileURL(resolve(story)).href)).default(film)
} catch (e) {
  console.log('The story broke off:', String(e.stack ?? e).slice(0, 1500))
}
await browser.close()
if (problems.size) console.log('PROBLEMS\n' + [...problems].join('\n---\n'))
if (existsSync(folder) && readdirSync(folder).length) {
  const r = spawnSync(
    'ffmpeg',
    [
      '-y',
      '-loglevel',
      'error',
      '-framerate',
      String(fps),
      '-i',
      `${folder}/%06d.jpg`,
      '-c:v',
      'libx264',
      '-preset',
      'slow',
      '-crf',
      opt('crf', '21'),
      '-pix_fmt',
      'yuv420p',
      '-movflags',
      '+faststart',
      out,
    ],
    { stdio: 'inherit' },
  )
  console.log(r.status === 0 ? `${out}: ${count} frames, ${(count / fps).toFixed(1)} s` : 'ffmpeg failed')
}
