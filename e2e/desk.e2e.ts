import { expect, test } from '@playwright/test'
import { PARAMS, Visit } from './app'

test.describe.configure({ mode: 'serial' })
let v: Visit

test.beforeAll(async ({ browser }) => {
  v = await Visit.open(browser, { viewport: { width: 1280, height: 720 } })
})
test.afterAll(() => v.close())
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
  await page.getByRole('button', { name: /Back to real time/u }).click()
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
  // Whoever opens a panel goes on inside it.
  expect(await desk.evaluate((d) => d.contains(document.activeElement))).toBe(true)
  await desk.getByRole('button', { name: 'Solo River' }).click()
  expect((await v.state()).solo).toBe('river')
  await expect(page.getByText('River alone')).toBeVisible()
  await page.getByRole('button', { name: 'Full mix' }).click()
  expect((await v.state()).solo).toBeNull()
  const fader = desk.getByRole('slider').first()
  const level = await fader.getAttribute('aria-valuenow')
  await fader.press('ArrowDown')
  await expect(fader).not.toHaveAttribute('aria-valuenow', level!)
  await page.keyboard.press('Escape')
  await expect(desk).toBeHidden()
  await expect(key).toBeFocused()
})

test('the speed leads to all speeds at real time, and back to real time otherwise', async () => {
  const { page } = v
  await page.getByRole('button', { name: /Choose another speed/u }).click()
  const panel = page.getByRole('dialog', { name: 'Date and time' })
  await panel.getByRole('radio', { name: '10 min' }).last().click()
  expect((await v.state()).rate).toBe(600)
  await expect(page.locator('.transport').getByText('10 min/s')).toBeVisible()
  await page.getByRole('button', { name: /Back to real time/u }).click()
  expect((await v.state()).rate).toBe(1)
  await expect(panel.getByRole('radio', { name: 'Real time' })).toBeChecked()
  await page.keyboard.press('Escape')
  await expect(panel).toBeHidden()
})

test('right now asks the services only when it is pressed, and shows what they say', async () => {
  const { page } = v
  const asked: string[] = []
  const now = Date.now()
  const at = (hours: number) => new Date(now + hours * 3600000).toISOString()
  const answers: Record<string, unknown> = {
    'https://api.water.noaa.gov/nwps/v1/gauges/MEMT1': { status: { observed: { primary: 21.37, primaryUnit: 'ft', secondary: 700, secondaryUnit: 'kcfs', validTime: at(-0.4) } } },
    'https://api.water.noaa.gov/nwps/v1/gauges/MEMT1/stageflow/forecast': { primaryUnits: 'ft', data: [{ validTime: at(24), primary: 22 }] },
    'https://api.weather.gov/stations/KMEM/observations?limit=8': {
      features: [{ properties: { timestamp: at(-0.2), textDescription: 'Light Rain', presentWeather: [], cloudLayers: [{ amount: 'OVC' }], windDirection: { value: 200 }, windSpeed: { value: 18 }, temperature: { value: 9 }, visibility: { value: 9000 } } }],
    },
  }
  let silent = true
  await page.route(/noaa\.gov|weather\.gov|usgs\.gov/u, (route) => {
    asked.push(route.request().url())
    const json = answers[route.request().url()]
    return silent || !json ? route.abort() : route.fulfill({ json, headers: { 'access-control-allow-origin': '*' } })
  })
  await page.keyboard.press('v')
  const card = page.getByRole('dialog', { name: 'Scenarios' }).getByRole('button', { name: /^Right now/u })
  await expect(card).toBeVisible()
  expect(asked).toEqual([])
  const before = await v.state()
  await card.click()
  await expect(card).toContainText('No answer')
  expect(await v.state()).toMatchObject({ scenario: 'tonight', levers: before.levers })
  // The browser writes failed requests to its console by itself.
  v.problems.length = 0

  silent = false
  await card.click()
  await expect(card).toContainText('The river stood at 21.4')
  expect(await v.state()).toMatchObject({ scenario: 'now', rate: 1, levers: { stage: 21.37, weather: 'rain', windFrom: 200, windSpeed: 5 } })
  await expect(page.locator('.slate')).toContainText('Right now')
  await expect(page.locator('.slate')).toContainText('Live')
  await page.unroute(/noaa\.gov|weather\.gov|usgs\.gov/u)
  await page.getByRole('button', { name: 'Back to tonight' }).click()
  expect((await v.state()).levers['stage']).toBeNull()
  await page.keyboard.press('Escape')
})

test('a scenario sets the date and the levers, and one key undoes it', async () => {
  const { page } = v
  const evening = await v.state()
  await page.keyboard.press('v')
  await page
    .getByRole('dialog', { name: 'Scenarios' })
    .getByRole('button', { name: /The crack/u })
    .click()
  const s = await v.state()
  expect(s).toMatchObject({ scenario: 'crack', levers: { i40: false, riverClosed: true } })
  await page.getByRole('button', { name: 'Back to tonight' }).click()
  const back = await v.state()
  expect(back).toMatchObject({ scenario: 'tonight', levers: { i40: true, riverClosed: false } })
  // The evening went on for as long as it took to open the scenario.
  expect(Math.abs(back.ms - evening.ms)).toBeLessThan(60000)
  await page.keyboard.press('Escape')
})

test('any day since 1885 can be opened, with its recorded river', async () => {
  const { page } = v
  await page.keyboard.press('t')
  const panel = page.getByRole('dialog', { name: 'Date and time' })
  await panel.getByLabel('Date', { exact: true }).fill('1937-02-10')
  await panel.getByLabel('Date', { exact: true }).press('Tab')
  await expect(panel.getByText(/48\.70 ft recorded February 10, 1937/u)).toBeVisible()
  await page.getByRole('button', { name: 'Back to tonight' }).click()
  await page.keyboard.press('Escape')
})

test('a link opens the same moment, view and mix', async ({ browser }) => {
  const { page } = v
  await page.keyboard.press('v')
  await page.getByRole('button', { name: /High water/u }).click()
  await page.keyboard.press('Escape')
  await page.keyboard.press('1')
  await page.keyboard.press('k')
  await page.getByRole('button', { name: 'Keep this moment' }).click()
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

test('whatever moves can be ridden with, from behind and from beside it', async () => {
  const { page } = v
  await v.launchRafts(8)
  await page.keyboard.press('p')
  const list = page.getByRole('dialog', { name: 'Places' })
  await list.getByRole('tab', { name: 'Follow' }).click()
  await expect(list.getByRole('button', { name: /^Raft/u })).toHaveCount(5)
  await list.getByRole('button', { name: '3 more, River' }).press('Enter')
  await expect(list.getByRole('button', { name: /^Raft 6/u })).toBeFocused()
  await list.getByRole('button', { name: /^Raft 1/u }).click()
  const caption = page.getByRole('region', { name: 'Caption' })
  await expect(caption.getByText('4 miles an hour')).toBeVisible()
  await caption.getByRole('button', { name: 'Sit beside it' }).click()
  await caption.getByRole('button', { name: 'Go behind it' }).click()
  await caption.getByRole('button', { name: 'Stop following' }).click()
  await expect(caption).toBeHidden()
  await v.launchRafts(0)
  // The panel opens again where it was left.
  await list.getByRole('tab', { name: 'Visit' }).click()
  await page.keyboard.press('Escape')
})

test('the file on Colossus opens from the list of places and moves the date', async () => {
  const { page } = v
  await page.keyboard.press('p')
  await page.getByRole('button', { name: 'The file on Colossus 1' }).click()
  const file = page.getByRole('dialog', { name: 'Colossus' })
  await expect(file.getByRole('heading', { name: 'Where people disagree' })).toBeVisible()
  // The test before this one left the city in 2011, where nothing had happened yet.
  await expect(file.getByRole('button', { name: 'Event before' })).toBeDisabled()
  const { ms } = await v.state()
  await file.getByRole('button', { name: 'Event after' }).click()
  expect((await v.state()).ms).toBeGreaterThan(ms)
  await file.getByText('How it was built').click()
  await expect(file.getByText(/122 days/u).first()).toBeVisible()
  await page.getByRole('button', { name: 'Back to tonight' }).click()
  await page.keyboard.press('Escape')
})

test('staying close to something true finds it, and the list keeps it', async () => {
  const { page } = v
  await page.evaluate(() => (window as unknown as { mad: { rig: { set(p: object): void } } }).mad.rig.set({ east: -250, north: -390, up: 40, yaw: 0, pitch: -0.2, fov: 46 }))
  const caption = page.getByRole('region', { name: 'Caption' })
  await expect(caption.getByRole('heading', { name: 'One piece of Spam' })).toBeVisible({ timeout: 60_000 })
  await caption.getByRole('button', { name: /found/u }).click()
  const list = page.getByRole('dialog', { name: 'Places' })
  await expect(list.getByRole('heading', { name: 'One piece of Spam' })).toBeVisible()
  await expect(list.getByRole('link', { name: /Game & Fish/u })).toBeVisible()
  await expect(caption).toBeHidden()
  await page.keyboard.press('Escape')
  await expect(list).toBeHidden()
})

test('the About sheet opens and closes by key', async () => {
  const { page } = v
  await page.keyboard.press('Shift+?')
  const about = page.getByRole('dialog', { name: 'About this city' })
  await expect(about).toBeVisible()
  await expect(about.getByText(/OpenStreetMap/u).first()).toBeVisible()
  // Another picture quality loads the page again, so an arrow only leads to it and does not press it.
  await about.getByRole('radio', { name: 'Light' }).focus()
  await page.keyboard.press('ArrowRight')
  await expect(about.getByRole('radio', { name: 'Medium' })).toBeFocused()
  await expect(about.getByRole('radio', { name: 'Medium' })).not.toBeChecked()
  await page.keyboard.press('Escape')
  await expect(about).toBeHidden()
})

test('single keys can be switched off, for the desk and for the camera', async () => {
  const { page } = v
  await page.getByRole('button', { name: 'About this city' }).click()
  const about = page.getByRole('dialog', { name: 'About this city' })
  const keys = about.getByRole('switch', { name: /Single keys/u })
  await keys.click()
  await expect(keys).not.toBeChecked()
  await page.keyboard.press('Escape')
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
  const { pose } = await v.state()
  await page.keyboard.press('b')
  await page.keyboard.press('1')
  await page.keyboard.press('w', { delay: 200 })
  await expect(page.getByRole('dialog', { name: 'Desk' })).toBeHidden()
  const s = await v.state()
  expect(s.solo).toBeNull()
  expect(s.pose).toEqual(pose)
  await page.getByRole('button', { name: 'About this city' }).click()
  await keys.click()
  await expect(keys).toBeChecked()
  await page.keyboard.press('Escape')
  await page.keyboard.press('b')
  await expect(page.getByRole('dialog', { name: 'Desk' })).toBeVisible()
  await page.keyboard.press('Escape')
})

test('the picture can be had alone, and a panel brings the desk back', async () => {
  const { page } = v
  const key = page.getByRole('button', { name: 'Desk', exact: true })
  await page.keyboard.press('h')
  await expect(key).toBeHidden()
  await page.keyboard.press('b')
  await expect(page.getByRole('dialog', { name: 'Desk' })).toBeVisible()
  await expect(key).toBeVisible()
  await page.keyboard.press('Escape')
})

test('the controls step aside and come back', async () => {
  const ui = v.page.locator('#ui')
  await v.page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
  await v.stay(false)
  await expect(ui).toHaveClass(/asleep/u, { timeout: 15_000 })
  await expect(v.page.getByRole('button', { name: 'Desk', exact: true })).toBeHidden()
  await v.page.mouse.move(400, 300)
  await v.page.mouse.move(430, 320)
  await expect(ui).not.toHaveClass(/asleep/u)
})

test('a lost picture says so and comes back to the same moment', async () => {
  const { page } = v
  const a = await v.state()
  await v.lose()
  const message = page.getByRole('alertdialog', { name: 'The graphics hardware stopped answering' })
  await expect(message).toBeVisible()
  await message.getByRole('button', { name: 'Load again' }).click()
  await expect(message).toBeHidden()
  await v.arrive()
  const b = await v.state()
  expect(b).toMatchObject({ scenario: a.scenario, playing: a.playing, rate: a.rate })
  expect(Math.abs(b.ms - a.ms)).toBeLessThan(60_000)
  for (const k of ['east', 'north', 'up', 'yaw', 'pitch', 'fov']) expect(b.pose[k]).toBeCloseTo(a.pose[k]!, 1)
})

test('the first visit opens with the name, the film and one line on what to do', async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 1280, height: 720 } })
  const page = await context.newPage()
  const [credit, caption] = [page.locator('.slate.credit'), page.getByRole('region', { name: 'Caption' })]
  await page.goto(`./${PARAMS}`)
  await expect(credit.getByRole('heading', { name: 'Memphis After Dark' })).toBeVisible({ timeout: 30_000 })
  await expect(page.getByRole('button', { name: 'Film', exact: true })).toHaveAttribute('aria-pressed', 'true', { timeout: 60_000 })
  await expect(caption).toContainText('Drag or scroll to take the camera.', { timeout: 60_000 })
  await expect(credit).toHaveCount(0, { timeout: 60_000 })
  await expect(page.getByRole('button', { name: 'Turn on the sound' })).toBeVisible()
  // Whoever takes the camera has it, and the film can be taken up again.
  await page.mouse.move(640, 300)
  await page.mouse.down()
  await page.mouse.move(560, 310, { steps: 4 })
  await page.mouse.up()
  await expect(page.getByRole('button', { name: 'Resume film' })).toBeVisible()
  // Nobody has to be told twice.
  await page.reload()
  await expect(credit).toHaveCount(1, { timeout: 60_000 })
  await expect(credit).toHaveCount(0, { timeout: 60_000 })
  await expect(caption).toBeHidden()
  await context.close()
})

test('without WebGL 2 the page says what helps', async ({ browser }) => {
  const page = await browser.newPage()
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null
  })
  await page.goto('./')
  await expect(page.getByRole('alertdialog', { name: 'This browser cannot draw the city' })).toContainText('hardware acceleration')
  await expect(page.getByRole('button', { name: 'Try again' })).toBeFocused()
  await page.close()
})
