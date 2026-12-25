/** Which discoveries this visitor has made, and the quiet watch for the next one. */
import { recall, remember } from '../app/prefs'
import { DISCOVERIES, discoveryNear, nextOpen, type Discovery } from '../city/discoveries'
import type { Host } from './host'

const KEY = 'found'
/** The next thing is found by going somewhere: metres to move after the last one, more from high up. */
const STEP = 45
/** Never sooner than this after the last one, and after a long rest without moving at all. Milliseconds. */
const PAUSE = 20000
const REST = 90000

export class Finds {
  readonly found = new Set<string>()
  onFind: (d: Discovery) => void = () => {}
  /** There is something here, but only at another hour: `at` is the next time. */
  onWait: (d: Discovery, at: number) => void = () => {}
  latest: Discovery | null = null
  private near: { d: Discovery; since: number } | null = null
  private last: { east: number; north: number; up: number; now: number } | null = null
  private begun = false
  /** Told once per visit is enough. */
  private told = new Set<string>()

  constructor(private host: Host) {
    const known = new Set(DISCOVERIES.map((d) => d.id))
    for (const id of (recall(KEY) ?? '').split(' ')) if (known.has(id)) this.found.add(id)
  }

  /** What there is to find: some things wait until they have been modelled. */
  get offered(): readonly Discovery[] {
    return DISCOVERIES.filter((d) => this.found.has(d.id) || !this.missing(d))
  }

  private missing(d: Discovery): boolean {
    return !!d.modelled && !this.host.modelled(d.east, d.north)
  }

  /** Called about twice a second. Something counts as found after a moment nearby, not on a fly-past. */
  look(now: number): void {
    const { session } = this.host
    if (session.rig.mode === 'flight' || session.rig.mode === 'travel' || session.held) {
      this.near = null
      return
    }
    // Where the camera starts is not a find: somebody has to go somewhere first.
    if (!this.begun) {
      this.begun = true
      this.settle()
    }
    const { east, north, up } = session.rig.pose
    if (this.last) {
      const since = now - this.last.now
      const moved = Math.hypot(east - this.last.east, north - this.last.north, up - this.last.up)
      if (since < PAUSE || (since < REST && moved < Math.max(STEP, up - 20))) return
      this.last = null
    }
    const { ms } = session.clock
    const stage = session.city.stageFt(ms)
    const absent = new Set(DISCOVERIES.filter((d) => this.missing(d)).map((d) => d.id))
    const open = discoveryNear(east, north, up, ms, stage, { has: (id) => this.found.has(id) || absent.has(id) })
    const d = open ?? discoveryNear(east, north, up, ms, stage, { has: (id) => this.found.has(id) || absent.has(id) || this.told.has(id) }, false)
    if (!d) this.near = null
    else if (this.near?.d !== d) this.near = { d, since: now }
    else if (open && now - this.near.since > 1600) this.collect(d)
    else if (!open && now - this.near.since > 5000) this.tell(d, ms, stage)
  }

  collect(d: Discovery): void {
    this.settle()
    if (this.found.has(d.id)) return
    this.found.add(d.id)
    this.latest = d
    remember(KEY, [...this.found].join(' '))
    this.onFind(d)
  }

  private tell(d: Discovery, ms: number, stage: number): void {
    this.told.add(d.id)
    // Inside an event the calendar belongs to the event.
    if (!d.time || this.host.session.scenario.id !== 'tonight') return
    const at = nextOpen(d.when, ms, stage)
    if (at === null) return
    this.settle()
    this.onWait(d, at)
  }

  private settle(): void {
    const { east, north, up } = this.host.session.rig.pose
    this.near = null
    this.last = { east, north, up, now: performance.now() }
  }
}
