import { expect, test } from '@playwright/test'
import { Visit } from './app'

test.describe.configure({ mode: 'serial' })
let v: Visit

test.beforeAll(async ({ browser }) => {
  v = await Visit.open(browser, { viewport: { width: 1280, height: 720 } })
})
test.afterAll(() => v.close())
test.beforeEach(() => v.wake())
test.afterEach(() => expect(v.problems).toEqual([]))

test('opens on tonight with the clock running', async () => {
  const s = await v.state()
  expect(s).toMatchObject({ scenario: 'tonight', rate: 1, playing: true, solo: null })
  await expect(v.page.getByRole('button', { name: 'Pause' })).toBeVisible()
  await expect(v.page.getByRole('slider', { name: /Time/u })).toBeVisible()
  const nameless = await v.page.evaluate(
    () => [...document.querySelectorAll('button, a, input, [role=slider], [role=switch]')].filter((e) => !(e.getAttribute('aria-label') ?? e.textContent)?.trim()).length,
  )
  expect(nameless).toBe(0)
})

test('plays, pauses and changes speed from the keyboard', async () => {
  const { page } = v
  await page.keyboard.press('Space')
  const a = await v.state()
  expect(a.playing).toBe(false)
  await page.waitForTimeout(300)
  expect((await v.state()).ms).toBe(a.ms)
  await page.keyboard.press('Space')
  await page.keyboard.press('l')
  expect((await v.state()).rate).toBe(10)
  await page.keyboard.press('j')
  await page.keyboard.press('j')
  expect((await v.state()).rate).toBe(-60)
  const before = (await v.state()).ms
  await expect.poll(async () => (await v.state()).ms).toBeLessThan(before)
  await v.click(page.getByRole('button', { name: /Back to real time/u }))
  expect((await v.state()).rate).toBe(1)
  await page.keyboard.press('k')
  expect((await v.state()).playing).toBe(false)
})

test('the tape winds forth and back to the same second', async () => {
  const { page } = v
  const tape = page.getByRole('slider', { name: /Time/u })
  const box = (await tape.boundingBox())!
  const start = (await v.state()).ms
  const y = box.y + box.height - 10
  const drag = async (from: number, to: number) => {
    await page.mouse.move(from, y)
    await page.mouse.down()
    await page.mouse.move((from + to) / 2, y, { steps: 3 })
    await page.mouse.move(to, y, { steps: 3 })
    // A pause before letting go: nothing is thrown.
    await page.waitForTimeout(250)
    await page.mouse.up()
  }
  const head = () => page.evaluate(() => parseFloat(getComputedStyle(document.querySelector('.tape')!).getPropertyValue('--x')))
  const x = await head()
  await drag(x, x + 300)
  await expect.poll(async () => (await v.state()).ms).toBeGreaterThan(start + 4 * 3600000)
  await expect.poll(head).toBeCloseTo(x + 300, 0)
  await drag(await head(), x)
  await expect.poll(async () => Math.abs((await v.state()).ms - start)).toBeLessThan(120000)
  await tape.focus()
  const at = (await v.state()).ms
  for (const key of ['ArrowRight', 'ArrowRight', 'PageUp']) await page.keyboard.press(key)
  expect((await v.state()).ms).toBe(at + 70 * 60000)
  await expect(tape).toHaveAttribute('aria-valuetext', /\d+:\d\d [ap]m, \w+day, \w+ \d+, \d{4}/u)
  for (const key of ['PageDown', 'ArrowLeft', 'ArrowLeft']) await page.keyboard.press(key)
  expect((await v.state()).ms).toBe(at)
})

test('the desk opens by key, solos a channel and gives the focus back', async () => {
  const { page } = v
  const key = page.getByRole('button', { name: 'Desk', exact: true })
  await key.focus()
  await page.keyboard.press('Enter')
  const desk = page.getByRole('dialog', { name: 'Desk' })
  await expect(desk).toBeVisible()
  await v.click(desk.getByRole('button', { name: 'River alone' }))
  expect((await v.state()).solo).toBe('river')
  await expect(page.getByText('River alone')).toBeVisible()
  await v.click(page.getByRole('button', { name: 'Full mix' }))
  expect((await v.state()).solo).toBeNull()
  const fader = desk.getByRole('slider').first()
  const level = await fader.getAttribute('aria-valuenow')
  await fader.press('ArrowDown')
  await expect(fader).not.toHaveAttribute('aria-valuenow', level!)
  await page.keyboard.press('Escape')
  await expect(desk).toBeHidden()
  await expect(key).toBeFocused()
})

test('a scenario sets the date and the levers, and one key undoes it', async () => {
  const { page } = v
  const evening = await v.state()
  await page.keyboard.press('v')
  await v.click(page.getByRole('dialog', { name: 'Scenarios' }).getByRole('button', { name: /The crack/u }))
  const s = await v.state()
  expect(s).toMatchObject({ scenario: 'crack', levers: { i40: false, riverClosed: true } })
  await v.click(page.getByRole('button', { name: 'Back to tonight' }))
  expect(await v.state()).toMatchObject({ scenario: 'tonight', ms: evening.ms, levers: { i40: true, riverClosed: false } })
  await page.keyboard.press('Escape')
})

test('any day since 1885 can be opened, with its recorded river', async () => {
  const { page } = v
  await page.keyboard.press('t')
  const panel = page.getByRole('dialog', { name: 'Date and time' })
  await panel.getByLabel('Date', { exact: true }).fill('1937-02-10')
  await panel.getByLabel('Date', { exact: true }).press('Tab')
  await expect(panel.getByText(/48\.\d\d ft recorded February 10, 1937/u)).toBeVisible()
  await v.click(page.getByRole('button', { name: 'Back to tonight' }))
  await page.keyboard.press('Escape')
})

test('a link opens the same moment, view and mix', async ({ browser }) => {
  const { page } = v
  await page.keyboard.press('v')
  await v.click(page.getByRole('button', { name: /High water/u }))
  await page.keyboard.press('Escape')
  await page.keyboard.press('1')
  await page.keyboard.press('k')
  await v.click(page.getByRole('button', { name: 'Keep this moment' }))
  const link = await page.getByLabel(/link/iu).first().inputValue()
  const a = await v.state()
  const w = await Visit.open(browser, { viewport: { width: 1280, height: 720 } }, new URL(link).hash)
  const b = await w.state()
  expect(b).toMatchObject({ scenario: 'high-water', solo: 'river', playing: false, levers: a.levers })
  expect(Math.abs(b.ms - a.ms)).toBeLessThan(1000)
  for (const k of ['east', 'north', 'up', 'yaw', 'pitch', 'fov']) expect(b.pose[k]).toBeCloseTo(a.pose[k]!, 1)
  expect(w.problems).toEqual([])
  await w.close()
  await page.keyboard.press('Escape')
  await page.keyboard.press('0')
})

test('the About sheet opens and closes by key', async () => {
  const { page } = v
  await page.keyboard.press('Shift+?')
  const about = page.getByRole('dialog', { name: 'About this city' })
  await expect(about).toBeVisible()
  await expect(about.getByText('OpenStreetMap')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(about).toBeHidden()
})

test('the controls step aside and come back', async () => {
  const ui = v.page.locator('#ui')
  await v.page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
  await expect(ui).toHaveClass(/asleep/u, { timeout: 15_000 })
  await expect(v.page.getByRole('button', { name: 'Desk', exact: true })).toBeHidden()
  await v.page.mouse.move(400, 300)
  await v.page.mouse.move(430, 320)
  await expect(ui).not.toHaveClass(/asleep/u)
})
