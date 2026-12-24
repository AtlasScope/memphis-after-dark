/** Which discoveries this visitor has made, and the quiet watch for the next one. */
import { DISCOVERIES, discoveryNear, type Discovery } from '../city/discoveries'
import { recall, remember } from '../app/prefs'
import type { Host } from './host'

const KEY = 'found'

export class Finds {
  readonly found = new Set<string>()
  onFind: (d: Discovery) => void = () => {}
  private near: { d: Discovery; since: number } | null = null

  constructor(private host: Host) {
    const known = new Set(DISCOVERIES.map((d) => d.id))
    for (const id of (recall(KEY) ?? '').split(' ')) if (known.has(id)) this.found.add(id)
  }

  /** Called about twice a second. Something counts as found after a moment nearby, not on a fly-past. */
  look(now: number): void {
    const { session } = this.host
    if (session.rig.mode === 'flight' || session.rig.mode === 'travel' || session.held) {
      this.near = null
      return
    }
    const p = session.rig.pose
    const d = discoveryNear(p.east, p.north, p.up, session.clock.ms, session.city.stageFt(session.clock.ms), this.found)
    if (!d) this.near = null
    else if (this.near?.d !== d) this.near = { d, since: now }
    else if (now - this.near.since > 1600) this.collect(d)
  }

  collect(d: Discovery): void {
    this.near = null
    if (this.found.has(d.id)) return
    this.found.add(d.id)
    remember(KEY, [...this.found].join(' '))
    this.onFind(d)
  }
}
