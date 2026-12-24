/** Opening the app for a test, and looking at its state from outside. */
import { expect, type Browser, type BrowserContextOptions, type Locator, type Page } from '@playwright/test'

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
  clock: { ms: number; rate: number; playing: boolean }
  city: { solo: string | null; muted: Set<string>; levers: Record<string, unknown> }
  session: { scenario: { id: string } }
  rig: { pose: Record<string, number>; mode: string }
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
    await v.page.waitForFunction(() => (window as unknown as { mad?: Mad }).mad?.ready() && !document.querySelector('#ui.loading'), null, { timeout: 60_000 })
    return v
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

  /** Brings the controls back in case they stepped aside. */
  async wake(): Promise<void> {
    await this.page.evaluate(() => window.dispatchEvent(new PointerEvent('pointerdown')))
    await expect(this.page.locator('#ui')).not.toHaveClass(/asleep/u)
  }

  /** Clicks a control the way a person would, who moves the mouse first and so brings the desk back. */
  async click(target: Locator): Promise<void> {
    await this.wake()
    await target.click()
  }

  /** The same with a finger. */
  async tap(target: Locator): Promise<void> {
    await this.wake()
    await target.tap()
  }
}
