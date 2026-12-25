/**
 * One visit: the time, the open scenario, what was changed by hand, and where the camera was sent. The interface
 * reads this and calls its methods; nothing in here knows about buttons.
 */
import { clamp } from '../core/math'
import { hash01 } from '../core/random'
import { fromLocal, localParts } from '../core/time'
import { occasions, type Moment } from '../city/calendar'
import type { City } from '../city/City'
import type { Clock } from '../city/clock'
import { openingMoment } from '../city/evening'
import { packLevers, unpackLevers, type Levers } from '../city/levers'
import { leversAt, notedStage, SCENARIOS, scenarioById, type Scenario } from '../city/scenarios'
import { clouded, readings, skyMoments } from '../city/space'
import { recordedStage } from '../city/stage'
import { CHANNELS, type Basis, type ChannelId, type Happening, type Reading, type ViewSpec } from '../city/types'
import { figure } from '../ui/format'
import { lensFor } from '../view/film'
import type { CameraRig, LiveRig, TravelOptions } from '../view/types'
import type { Heavens } from '../world/Heavens'
import type { Weather } from '../world/Weather'
import type { Followable, World } from '../world/World'
import { tapeDay } from '../ui/tapeModel'
import { liveStage, rightNow, type Live } from './live'
import { FIRST_MOMENT, LAST_MOMENT, wideLens, type LinkState } from './share'
import { guard } from './guard'
import { marksFor, type Mark } from './moments'

/** The river level on the desk and what it rests on. */
export interface StageNote {
  ft: number
  basis: Basis
  /** "recorded 10 February 1937" */
  text: string
}

/** What the desk needs of the camera: who has the clock, and which way to look when standing. */
export type DeskRig = CameraRig & Pick<LiveRig, 'freeClock' | 'conducting' | 'stand' | 'beside' | 'sit'>

export const TONIGHT = SCENARIOS[0]!

/** Federal Express flew out of Memphis for the first time on this night. The river of older dates has no freighters to wait for. */
const FIRST_NIGHT = fromLocal(1973, 4, 17)

export class Session {
  scenario: Scenario = TONIGHT
  /** Levers the visitor moved. They win over the scenario until they are put back. */
  byHand: Partial<Levers> = {}
  /** What the public services answered when the visitor last asked them. */
  private live: Live | null = null
  /** True while a hand holds the tape: the clock stands still under it. */
  held = false
  /** Where "back to tonight" leads. */
  private home: { ms: number; rate: number }
  /** The noon before the evening the visit opened on. */
  private readonly today: number
  private listeners: (() => void)[] = []

  constructor(
    readonly clock: Clock,
    readonly city: City,
    readonly world: World,
    readonly rig: DeskRig,
    /** The visitor's own time, for "today". */
    readonly now: number,
    /** Cut instead of fly. */
    readonly calm: () => boolean,
  ) {
    this.home = { ms: openingMoment(now), rate: 1 }
    this.today = tapeDay(this.home.ms).from
  }

  onChange(f: () => void): () => void {
    this.listeners.push(f)
    return () => {
      this.listeners = this.listeners.filter((g) => g !== f)
    }
  }

  tell(): void {
    for (const f of this.listeners) f()
  }

  /** Speed to come back to. What the film does to the clock from one second to the next is its own affair. */
  private get pace(): number {
    return this.rig.conducting ? 1 : this.clock.rate
  }

  /** Before the desk leaves the evening it opened on: this is where "back to tonight" will lead. */
  private noteHome(): void {
    if (!this.away) this.home = { ms: this.clock.ms, rate: this.pace }
  }

  /** A hand is on the tape: the clock stands still under it, and a running film leaves it alone. */
  hold(): void {
    this.held = true
    this.rig.freeClock()
  }

  /** Advances the clock and lets dated levers follow it. */
  tick(dt: number): number {
    const { clock } = this
    if (!this.held) clock.tick(dt)
    if (clock.ms < FIRST_MOMENT || clock.ms > LAST_MOMENT) {
      clock.seek(clamp(clock.ms, FIRST_MOMENT, LAST_MOMENT))
      clock.pause()
    }
    this.applyLevers()
    return clock.ms
  }

  /** Levers as they should stand at a moment. */
  leversFor(ms: number): Levers {
    return { ...leversAt(this.scenario, ms), ...this.byHand }
  }

  private applyLevers(): void {
    const want = this.leversFor(this.clock.ms)
    const have = this.city.levers
    const change: Partial<Levers> = {}
    let differs = false
    for (const k of Object.keys(want) as (keyof Levers)[])
      if (want[k] !== have[k]) {
        Object.assign(change, { [k]: want[k] })
        differs = true
      }
    if (!differs) return
    this.city.set(change)
    this.tell()
  }

  /** Whether the tape lies on another evening than today's. */
  get elsewhere(): boolean {
    return tapeDay(this.clock.ms).from !== this.today
  }

  /** Whether the desk shows anything other than an ordinary tonight. */
  get away(): boolean {
    return this.scenario !== TONIGHT || Object.keys(this.byHand).length > 0 || this.elsewhere
  }

  /** Puts a scenario on the desk: one of the list by its name, or one made on the spot. */
  open(what: string | Scenario, o: { travel?: boolean } = {}): void {
    const s = typeof what === 'string' ? scenarioById(what) : what
    if (!s) return
    this.noteHome()
    this.scenario = s
    this.byHand = {}
    this.clock.seek(s.at(this.now))
    this.clock.run(s.rate)
    this.applyLevers()
    if (o.travel !== false) void this.travel(s.view)
    this.tell()
  }

  /** The river and the weather as the public services gave them just now. False when nobody answered: then nothing changes. */
  openLive(live: Live): boolean {
    const s = rightNow(live, TONIGHT.view)
    if (!s) return false
    this.live = live
    this.open(s)
    return true
  }

  /** Undoes every change to time, levers and scenario. The camera stays where it is. */
  backToTonight(): void {
    this.scenario = TONIGHT
    this.byHand = {}
    this.clock.seek(this.home.ms)
    this.clock.run(this.home.rate)
    this.applyLevers()
    this.tell()
  }

  /** Moves a lever by hand; null puts it back to what the date and the scenario say. */
  setLever<K extends keyof Levers>(key: K, value: Levers[K] | undefined): void {
    this.noteHome()
    const next = { ...this.byHand }
    if (value === undefined || value === leversAt(this.scenario, this.clock.ms)[key]) delete next[key]
    else next[key] = value
    this.byHand = next
    this.applyLevers()
    this.tell()
  }

  /** Jumps to a moment on any date; "back to tonight" remembers where the evening stood. */
  goTo(ms: number): void {
    this.noteHome()
    this.clock.seek(clamp(ms, FIRST_MOMENT, LAST_MOMENT))
    this.applyLevers()
    this.tell()
  }

  travel(view: ViewSpec, o?: TravelOptions): Promise<boolean> {
    return this.rig.travel(view, this.calm() ? { ...o, cut: true } : o)
  }

  marks(ms: number): Mark[] {
    const day = tapeDay(ms)
    return marksFor(
      day.from,
      day.to,
      this.scenario.moments?.(this.now),
      [...guard('calendar', () => occasions(day.from, day.to), []), ...guard('night flights', () => this.banks(day.from, day.to), [])],
      guard('evening sky', () => skyMoments(day.from, day.to), []),
    )
  }

  /** When the freighters of the hub come and go, as the sky itself has it for this evening. */
  private banks(from: number, to: number): Moment[] {
    const out: Moment[] = []
    if (from < FIRST_NIGHT) return out
    for (const h of this.city.channels.get('runway')?.happenings?.(from, to) ?? [])
      if (h.id.startsWith('runway-inbound-')) out.push({ ms: h.ms, label: 'FedEx starts to land', basis: h.basis, place: 'fedex-hub' })
      else if (h.id.startsWith('runway-outbound-')) out.push({ ms: h.ms, label: 'FedEx starts to take off', basis: h.basis, place: 'fedex-hub' })
    return out
  }

  /** The river stage now, and whether it was measured, set by hand or is merely usual. */
  stageNote(ms = this.clock.ms): StageNote {
    const levers = this.leversFor(ms)
    const noted = notedStage(ms)
    const told = this.scenario.kind === 'live' && this.live && this.byHand.stage === undefined ? liveStage(this.live, ms) : null
    if (told) return { ft: told.ft, basis: 'live', text: told.text }
    if (levers.stage !== null) {
      if (noted && Math.abs(noted.ft - levers.stage) < 0.005) return { ft: noted.ft, basis: 'observed', text: 'recorded' }
      return { ft: levers.stage, basis: 'simulated', text: 'set by hand' }
    }
    // On the day of a crest its own figure counts; the daily table was read at eight in the morning.
    if (noted) return { ft: noted.ft, basis: 'observed', text: 'recorded' }
    const recorded = recordedStage(ms)
    if (recorded !== null) return { ft: recorded, basis: 'observed', text: 'recorded' }
    return { ft: this.city.stageFt(ms), basis: 'simulated', text: 'usual for the season' }
  }

  private get heavens(): Heavens | undefined {
    return this.world.get<Heavens>('heavens')
  }

  /** Whether the satellites are lifted out of the glow of the city; null while there is no sky to ask. */
  get satellites(): boolean | null {
    return this.heavens?.satellitesShown ?? null
  }

  /** Closed clouds hide them even then. */
  get skyClosed(): boolean {
    return clouded({ outage: 0, cover: this.world.get<Weather>('weather')?.air?.cover ?? 0 })
  }

  showSatellites(on: boolean): void {
    this.heavens?.showSatellites(on)
    this.tell()
  }

  /** The numbers of the sky above the city. They cost about a millisecond, so not for every frame. */
  skyReadings(): Reading[] {
    const { heavens, world, city, clock } = this
    if (!heavens) return []
    return guard('sky readings', () => readings(clock.ms, heavens.fleet, { outage: city.levers.outage, cover: world.get<Weather>('weather')?.air?.cover ?? 0 }), [])
  }

  /** What one of the six systems measures right now. */
  readings(id: ChannelId): Reading[] {
    const list = guard(`${id} readings`, () => this.city.channels.get(id)?.readings(this.clock.ms) ?? [], [])
    return id === 'river' ? this.signed(list) : list
  }

  /** The river only sees that its level was set. Whether by a hand, by a recorded crest or by a public service is known here. */
  private signed(list: Reading[]): Reading[] {
    const [stage, ...rest] = list
    if (!stage || this.city.levers.stage === null || this.byHand.stage !== undefined) return list
    const { ft, basis, text } = this.stageNote()
    const word = basis !== 'live' ? text : text.startsWith('read') ? 'live' : 'forecast'
    const note = `${stage.note ?? ''} ${text.charAt(0).toUpperCase()}${text.slice(1)}${basis === 'observed' ? ' that day' : ''}.`.trim()
    return [{ ...stage, value: `${figure(ft, 1)} ft, ${word}`, basis, note }, ...rest]
  }

  /** How busy one of the six systems is right now, 0 to 1. */
  activity(id: ChannelId): number {
    return clamp(guard(`${id} activity`, () => this.city.channels.get(id)?.activity(this.clock.ms) ?? 0, 0) || 0)
  }

  happenings(from: number, to: number): Happening[] {
    return guard('happenings', () => this.city.happenings(from, to), [])
  }

  followables(): Followable[] {
    return guard('followables', () => this.world.followables(this.clock.ms), [])
  }

  private get aspect(): number {
    return this.world.ctx.engine.camera.aspect
  }

  /** What a link to this moment has to carry. */
  state(): LinkState {
    const { clock, city, rig } = this
    // What the services said was true for a moment only. A link carries it as levers beside an ordinary evening.
    const listed = scenarioById(this.scenario.id)
    const base = leversAt(listed, clock.ms)
    const out: LinkState = {
      pose: { ...rig.pose, fov: wideLens(rig.pose.fov, this.aspect) },
      ms: clock.ms,
      rate: this.pace,
      playing: clock.playing,
      levers: packLevers(this.leversFor(clock.ms), base),
      muted: CHANNELS.filter((id) => city.muted.has(id)),
    }
    if (listed && listed !== TONIGHT) out.scenario = listed.id
    if (city.solo) out.solo = city.solo
    if (rig.following) out.follow = rig.following.id
    if (this.satellites) out.satellites = true
    return out
  }

  /** Opens a shared moment. Anything the link leaves out keeps its usual value. */
  restore(s: LinkState): void {
    this.scenario = scenarioById(s.scenario) ?? TONIGHT
    this.clock.seek(s.ms ?? this.scenario.at(this.now))
    const base = leversAt(this.scenario, this.clock.ms)
    const shared = unpackLevers(s.levers ?? '', base)
    this.byHand = {}
    for (const k of Object.keys(base) as (keyof Levers)[]) if (shared[k] !== base[k]) Object.assign(this.byHand, { [k]: shared[k] })
    this.clock.run(s.rate ?? 1)
    if (s.playing === false) this.clock.pause()
    this.applyLevers()
    this.city.setSolo(s.solo ?? null)
    for (const id of CHANNELS) this.city.setMuted(id, s.muted?.includes(id) ?? false)
    if (s.pose) this.rig.set({ ...s.pose, fov: lensFor(s.pose.fov, this.aspect) })
    this.showSatellites(s.satellites ?? false)
  }

  /** Picks up the thing a link was riding with, once its system has loaded. */
  resumeFollow(id: string | undefined): void {
    if (!id) return
    const f = this.followables().find((x) => x.id === id)
    if (f) this.rig.follow(f)
  }
}

/** One of the followable things to suggest first, a different one every few minutes. */
export function suggestion<T>(list: readonly T[], ms: number): T | undefined {
  return list[Math.floor(hash01(Math.floor(ms / 300000), 71) * list.length)]
}

/** Whether two moments share a calendar day in Memphis. */
export function sameDay(a: number, b: number): boolean {
  const p = localParts(a)
  const q = localParts(b)
  return p.year === q.year && p.month === q.month && p.day === q.day
}
