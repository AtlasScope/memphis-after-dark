/** What to say about an aircraft. Private and public-service aircraft only get their kind, air ambulances their brand. */
import { formatTime } from '../../core/time'
import type { Followable } from '../World'
import type { Basis } from '../../city/types'
import { LANDS, LEAVES, type Flight } from './night'
import { archiveSeconds, evening, sceneTime, type NightInfo } from './nights'
import { shapeOf } from './shapes'
import type { Craft, Traffic } from './traffic'

const feet = (m: number) => Math.round((m * 3.28084) / 100) * 100
const mph = (v: number) => Math.round((v * 2.23694) / 5) * 5
const AIRPORT = 34

export function title(f: Flight): string {
  if (f.medical !== null) return 'Air ambulance helicopter'
  if (!f.op) return f.type.name
  return `${f.operator.replace(/ \(.*\)$/, '')} ${f.type.name}`
}

function trip(f: Flight): string {
  if (f.medical !== null) return f.medical ? `${f.medical}.` : ''
  if (!f.op) return ''
  const name = f.call ? `${f.call}` : ''
  if (f.kind === LANDS) return f.place ? `${name} from ${f.place}.` : `${name}, landing here.`
  if (f.kind === LEAVES) return f.place ? `${name} to ${f.place}.` : `${name}, leaving.`
  return `${name}, passing by.`
}

const RAMP: Record<string, string> = {
  R: 'On a stand away from the gates.',
  M: 'On the ramp of the maintenance hangars.',
  U: 'On the south cargo ramp.',
  G: "On the Air National Guard's ramp.",
  A: 'On the ramp for private aircraft.',
  S: 'On the ramp for private aircraft.',
}

/** Where it is parked, in words that fit the kind of place. Only the hub's stands are told by their number. */
function place(name = ''): string {
  if (name.startsWith('B')) return `At gate B${Number(name.slice(2))}.`
  return name.includes('-') ? `On stand ${name}.` : (RAMP[name[0] ?? ''] ?? 'Parked.')
}

function doing(c: Craft): string {
  const f = c.flight
  switch (c.phase) {
    case 'stand':
      return f.medical !== null ? 'On its pad.' : place(c.visit?.stand.name)
    case 'push':
      return 'Pushed back from its stand.'
    case 'taxi':
      return `Taxiing at ${Math.round(c.speed * 2.23694)} miles an hour.`
    case 'runway':
      return f.kind === LANDS ? `Slowing down on runway ${f.runway}.` : `Taking off from runway ${f.runway}.`
    case 'air': {
      const up = feet(Math.max(0, c.z - AIRPORT))
      const way = c.climb > 2.5 ? 'climbing' : c.climb < -2.5 ? 'descending' : 'level'
      return `${up.toLocaleString('en-US')} feet up, ${way}, ${mph(c.speed)} miles an hour.`
    }
  }
}

export interface Told {
  title: string
  detail: string
  basis: Basis
}

export function describe(c: Craft, night: NightInfo): Told {
  const f = c.flight
  const simulated = c.phase === 'taxi' || c.phase === 'push' || (c.phase === 'stand' && f.medical === null)
  // Single medical flights are not tied to a date.
  const source = f.medical !== null ? '' : simulated ? 'Way and stand are simulated between its recorded landing and take-off.' : `Recorded on ${evening(night)}.`
  return { title: title(f), detail: [trip(f), doing(c), source].filter(Boolean).join(' '), basis: simulated ? 'simulated' : 'observed' }
}

/** Which aircraft are worth offering first: those landing or leaving here, nearest to the event. */
export function rank(f: Flight, t: number): number {
  const mine = f.kind === LANDS || f.kind === LEAVES ? 2 : 0
  const near = f.event ? 1 / (1 + Math.abs(f.event - t) / 300) : 0
  return mine + near + (f.op ? 1 : 0)
}

/** An aircraft that can be ridden along with, from the edge of the map to its stand and out again. */
export function followable(f: Flight, traffic: Traffic, night: NightInfo): Followable {
  const own: Craft = { flight: f } as Craft
  const out = { x: 0, y: 0, z: 0, heading: 0, speed: 0 }
  // Only scheduled traffic is tied to the minute; for everyone else that would point to one owner or patient.
  const when = !f.op || !f.event ? '' : f.kind === LANDS ? `Lands on ${f.runway} at ${formatTime(sceneTime(Date.UTC(2026, 11, 22, 6), f.event))}.` : `Took off from ${f.runway} at ${formatTime(sceneTime(Date.UTC(2026, 11, 22, 6), f.event))}.`
  return {
    // Phones load fewer flights, so the name comes from the clock and not from the list, except for private ones.
    id: f.op ? `air-${night.date}-${f.kind}${f.runway}-${Math.round(f.event || f.t0)}` : `air-${f.medical !== null ? 'medical' : 'private'}-${night.flow}-${f.index}`,
    channel: 'runway',
    title: title(f),
    detail: [trip(f), when, f.medical !== null ? '' : `Recorded on ${evening(night)}.`].filter(Boolean).join(' '),
    basis: 'observed',
    length: shapeOf(f.type.model).length * f.type.scale,
    pose: (ms) => {
      const c = traffic.one(f, archiveSeconds(ms), own)
      if (!c) return null
      out.x = c.x
      out.y = c.z + 3
      out.z = -c.y
      out.heading = c.heading
      out.speed = c.speed
      return out
    },
  }
}
