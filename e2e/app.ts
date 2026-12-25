/** Opening the app for a test, and looking at its state from outside. */
import type { Browser, BrowserContextOptions, Page } from '@playwright/test'

/** The river alone at the lightest setting and a fifth of the resolution: every control works, frames are cheap. */
export const PARAMS = '?only=river&q=low&scale=0.2'

export interface Snapshot {
  ms: number
  rate: number
  playing: boolean
  scenario: string
  solo: string | null
  muted: string[]
  levers: Record<string, unknown>
  pose: Record<string, number>
}

interface Mad {
  ready(): boolean
  world: { followables(ms: number): object[] }
  clock: { ms: number; rate: number; playing: boolean }
  city: { solo: string | null; muted: Set<string>; levers: Record<string, unknown> }
  session: { scenario: { id: string } }
  rig: { pose: Record<string, number>; mode: string }
  engine: { renderer: { forceContextLoss(): void } }
  app: { ui: { idle: { hold(reason: string, on: boolean): void } } }
}

export class Visit {
  readonly problems: string[] = []

  private constructor(readonly page: Page) {
    page.on('pageerror', (e) => this.problems.push(String(e.stack ?? e)))
    page.on('console', (m) => {
      if (m.type() === 'error') this.problems.push(m.text())
    })
  }

  /** Reduced motion skips the film, so that a test starts from a camera that stands still. */
  static async open(browser: Browser, options: BrowserContextOptions, hash = ''): Promise<Visit> {
    const context = await browser.newContext({ ...options, reducedMotion: 'reduce' })
    const v = new Visit(await context.newPage())
    await v.page.goto(`./${PARAMS}${hash}`)
    await v.arrive()
    return v
  }

  /** Waits until the city can be used. */
  async arrive(): Promise<void> {
    await this.page.waitForFunction(() => (window as unknown as { mad?: Mad }).mad?.ready() && !document.querySelector('#ui.loading'), null, { timeout: 60_000 })
    await this.stay(true)
  }

  /** Takes the graphics card away, as sleep or a crashed driver does. */
  lose(): Promise<void> {
    return this.page.evaluate(() => (window as unknown as { mad: Mad }).mad.engine.renderer.forceContextLoss())
  }

  /** Rafts to ride with, because the river alone has no boats. They drift far below the city, where there is nothing to find on the way. */
  async launchRafts(count: number): Promise<void> {
    await this.page.evaluate((n) => {
      const raft = (_: unknown, i: number) => ({
        id: `raft-${i + 1}`,
        channel: 'river',
        title: `Raft ${i + 1}`,
        detail: 'Drifting down the river',
        basis: 'simulated',
        length: 12,
        pose: (ms: number) => ({ x: -2600 - i * 40, y: 3, z: 7000 + ((ms / 1000) % 600), heading: Math.PI, speed: 2 }),
      })
      const { world } = (window as unknown as { mad: Mad }).mad
      world.followables = () => Array.from({ length: n }, raft)
    }, count)
  }

  close(): Promise<void> {
    return this.page.context().close()
  }

  state(): Promise<Snapshot> {
    return this.page.evaluate(() => {
      const { clock, city, session, rig } = (window as unknown as { mad: Mad }).mad
      return {
        ms: clock.ms,
        rate: clock.rate,
        playing: clock.playing,
        scenario: session.scenario.id,
        solo: city.solo,
        muted: [...city.muted],
        levers: { ...city.levers },
        pose: { ...rig.pose },
      }
    })
  }

  /** Keeps the controls on screen. A test on a busy machine takes longer between two clicks than any visitor. */
  async stay(on: boolean): Promise<void> {
    await this.page.evaluate((hold) => (window as unknown as { mad: Mad }).mad.app.ui.idle.hold('test', hold), on)
  }
}
