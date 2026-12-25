import { devices, expect, test, type Page } from '@playwright/test'
import { Visit } from './app'

test.describe.configure({ mode: 'serial' })
let v: Visit
const phone = { ...devices['Pixel 7'], deviceScaleFactor: 1 }

test.beforeAll(async ({ browser }) => {
  v = await Visit.open(browser, phone)
})
test.afterAll(() => v.close())
test.afterEach(() => expect(v.problems).toEqual([]))

/** One finger, from point to point, resting before it lifts. */
async function finger(page: Page, from: [number, number], to: [number, number]): Promise<void> {
  const cdp = await page.context().newCDPSession(page)
  const at = (x: number, y: number) => ({ touchPoints: [{ x, y }] })
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', ...at(...from) })
  for (let i = 1; i <= 6; i++)
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', ...at(from[0] + ((to[0] - from[0]) * i) / 6, from[1] + ((to[1] - from[1]) * i) / 6) })
  await page.waitForTimeout(250)
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] })
  await cdp.detach()
}

test('fits the screen with targets a thumb can hit', async () => {
  const { page } = v
  const { width, height } = page.viewportSize()!
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
  const boxes = await page
    .locator('.transport button:visible')
    .evaluateAll((list) => list.map((b) => ({ name: b.getAttribute('aria-label') ?? b.textContent, ...(b.getBoundingClientRect().toJSON() as DOMRect) })))
  expect(boxes.length).toBeGreaterThanOrEqual(5)
  for (const b of boxes) {
    expect(b.height, `${b.name} height`).toBeGreaterThanOrEqual(44)
    expect(b.left, `${b.name} left`).toBeGreaterThanOrEqual(0)
    expect(b.right, `${b.name} right`).toBeLessThanOrEqual(width)
    expect(b.bottom, `${b.name} bottom`).toBeLessThanOrEqual(height)
  }
})

test('the strip along the bottom fits every window, also with the longest date and speed on it', async () => {
  const { page } = v
  const size = page.viewportSize()!
  await page.evaluate(() => {
    const { session, clock } = (window as unknown as { mad: { session: { goTo(ms: number): void }; clock: { run(rate: number): void } } }).mad
    session.goTo(Date.UTC(1937, 8, 23, 4, 48))
    clock.run(-600)
  })
  for (const width of [320, 360, 375, 390, 430, 600, 768, 900, 940, 1024, 1180, 1440, 2560]) {
    await page.setViewportSize({ width, height: 800 })
    await expect
      .poll(
        () =>
          page.evaluate(() => {
            const row = document.querySelector('.transport-row')!
            const shown = [...row.querySelectorAll('button')].map((b) => b.getBoundingClientRect()).filter((r) => r.width)
            const last = Math.max(...shown.map((r) => r.right))
            const [left, right] = ['.transport-left', '.transport-right'].map((q) => document.querySelector(q)!.getBoundingClientRect())
            return row.scrollWidth <= row.clientWidth && last <= innerWidth && left!.right <= right!.left
          }),
        { message: `${width} pixels wide` },
      )
      .toBe(true)
  }
  await page.setViewportSize(size)
  await page.getByRole('button', { name: 'Back to tonight' }).tap()
})

test('the desk is a sheet that follows the finger', async () => {
  const { page } = v
  await page.getByRole('button', { name: 'Desk', exact: true }).tap()
  const desk = page.getByRole('dialog', { name: 'Desk' })
  await expect(desk).toBeVisible()
  const small = (await desk.boundingBox())!
  const { width } = page.viewportSize()!
  expect(small.width).toBeCloseTo(width, 0)
  await finger(page, [width / 2, small.y + 12], [width / 2, small.y - 220])
  await expect.poll(async () => (await desk.boundingBox())!.height).toBeGreaterThan(small.height + 60)
  await desk.getByRole('button', { name: /mute road|road.*mute/iu }).tap()
  expect((await v.state()).muted).toEqual(['road'])
  await desk.getByRole('button', { name: /mute road|road.*mute/iu }).tap()
  const tall = (await desk.boundingBox())!
  await finger(page, [width / 2, tall.y + 12], [width / 2, tall.y + tall.height - 30])
  await expect(desk).toBeHidden()
})

test('the tape follows a finger and comes back to the same minute', async () => {
  const { page } = v
  const box = (await page.getByRole('slider', { name: /Time/u }).boundingBox())!
  const head = () => page.evaluate(() => parseFloat(getComputedStyle(document.querySelector('.tape')!).getPropertyValue('--x')))
  const y = box.y + box.height - 12
  await page.getByRole('button', { name: 'Pause' }).tap()
  const start = (await v.state()).ms
  const x = await head()
  await finger(page, [x, y], [x + 150, y])
  await expect.poll(async () => (await v.state()).ms).toBeGreaterThan(start + 6 * 3600000)
  await expect.poll(head).toBeCloseTo(x + 150, 0)
  await finger(page, [await head(), y], [x, y])
  await expect.poll(async () => Math.abs((await v.state()).ms - start)).toBeLessThan(300000)
  await page.getByRole('button', { name: 'Play', exact: true }).tap()
})

test('a place takes the sheet away and leaves its caption', async () => {
  const { page } = v
  await page.getByRole('button', { name: 'Places' }).tap()
  await page
    .getByRole('button', { name: /Tom Lee Park/u })
    .first()
    .tap()
  await expect(page.getByRole('dialog', { name: 'Places' })).toBeHidden()
  await expect(page.getByRole('region', { name: 'Caption' }).getByText('Tom Lee Park')).toBeVisible()
})

test('everything else is under More', async () => {
  const { page } = v
  await page.getByRole('button', { name: 'More', exact: true }).tap()
  await page.getByRole('button', { name: 'About this city' }).tap()
  const about = page.getByRole('dialog', { name: 'About this city' })
  await expect(about).toBeVisible()
  await about.getByRole('button', { name: 'Close' }).tap()
  await expect(about).toBeHidden()
  await page.getByRole('button', { name: 'More', exact: true }).tap()
  await page.getByRole('button', { name: 'Scenarios and levers' }).tap()
  const panel = page.getByRole('dialog', { name: 'Scenarios' })
  await panel.getByRole('tab', { name: 'Levers' }).tap()
  await panel.getByRole('switch', { name: /Hernando de Soto Bridge/u }).tap()
  expect((await v.state()).levers['i40']).toBe(false)
  await expect(page.getByText('Levers changed')).toBeVisible()
  await page.getByRole('button', { name: 'Back to tonight' }).tap()
  expect((await v.state()).levers['i40']).toBe(true)
})
