import { existsSync, readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { Sphere, Triangle, Vector3 } from 'three'
import { describe, expect, test, vi } from 'vitest'
import { programmeAt } from '../src/city/bridgeLights'
import { openingMoment } from '../src/city/evening'
import { trainAt, trains, WAYS } from '../src/city/rail'
import { readRailWays } from '../src/city/railWays'
import { loadStages, recordedStage, usualStage } from '../src/city/stage'
import { fromLocal, localHour } from '../src/core/time'
import { Traffic, type Boat, type RiverIndex } from '../src/sim/river'
import { Casting } from '../src/view/casting'
import { BRIDGES, Film, FILM_SECONDS, filmPose, lensFor, RAIL_CROSSING, SETTLED } from '../src/view/film'
import { decodeBridges } from '../src/workers/bridges.decode'
import { decodeMeshes } from '../src/workers/meshes.decode'
import { World, type Context, type Followable, type System } from '../src/world/World'

// Whole nights and every triangle of the city: a busy machine needs its time for them.
vi.setConfig({ testTimeout: 180000 })

const RAILS = new URL('../public/data/rail/ways.bin', import.meta.url)
const GAUGE = new URL('../public/data/water/stage.bin', import.meta.url)
const RAD = Math.PI / 180
const WIDE = 16 / 9
const PHONE = 390 / 844
/** River heights on the gauge: the record low, a usual December, the record high. */
const STAGES = [-3.67, 3.31, 14.84]
const wrap = (a: number) => a - 360 * Math.round(a / 360)

/** East, north, height, bearing, tilt and lens at a second of the film; angles in degrees. */
const at = (t: number, aspect = WIDE, water = 3.31) => {
  const p = filmPose((((t % FILM_SECONDS) + FILM_SECONDS) % FILM_SECONDS) / FILM_SECONDS, aspect, water)
  return [p.east, p.north, p.up, p.yaw / RAD, p.pitch / RAD, p.fov]
}
/** What changes between two views, bearings the short way round. */
const change = (a: number[], b: number[]) => a.map((x, i) => (i === 3 ? wrap(b[i]! - x) : b[i]! - x))

describe('the take', () => {
  test('has no cut: speed and acceleration never jump, not even where it starts again', () => {
    const h = 1 / 30
    for (const aspect of [WIDE, PHONE]) {
      const views = Array.from({ length: FILM_SECONDS * 30 + 4 }, (_, i) => at(i * h, aspect))
      const speed = views.slice(1).map((v, i) => change(views[i]!, v).map((x) => x / h))
      const force = speed.slice(1).map((v, i) => v.map((x, k) => (x - speed[i]![k]!) / h))
      const jerk = force.slice(1).map((v, i) => v.map((x, k) => (x - force[i]![k]!) / h))
      const most = (rows: number[][], from: number, to: number) => Math.max(...rows.map((r) => Math.hypot(...r.slice(from, to))))
      // A helicopter could fly it: at most 75 m/s, half a g, and a head that turns slowly.
      expect(most(speed, 0, 3)).toBeLessThan(75)
      expect(most(force, 0, 3)).toBeLessThan(5.5)
      expect(most(jerk, 0, 3)).toBeLessThan(4)
      expect(most(speed, 3, 5)).toBeLessThan(8)
      expect(most(force, 3, 5)).toBeLessThan(3)
      expect(most(jerk, 3, 5)).toBeLessThan(3)
      expect(most(speed, 5, 6)).toBeLessThan(4)
      expect(most(force, 5, 6)).toBeLessThan(2)
    }
  })

  test('ends exactly where it began', () => {
    for (const aspect of [WIDE, PHONE])
      for (const water of STAGES) {
        const first = filmPose(0, aspect, water)
        const last = filmPose(1, aspect, water)
        const [e, n, u, yaw, pitch, fov] = change(
          [first.east, first.north, first.up, first.yaw / RAD, first.pitch / RAD, first.fov],
          [last.east, last.north, last.up, last.yaw / RAD, last.pitch / RAD, last.fov],
        )
        expect(Math.hypot(e!, n!, u!)).toBeLessThan(1e-6)
        expect(Math.hypot(yaw!, pitch!, fov!)).toBeLessThan(1e-6)
      }
  })

  test('opens and closes 3 m above the river, whatever its stage, and is never below that', () => {
    for (const water of STAGES) {
      for (const t of [0, 4]) expect(Math.abs(at(t, WIDE, water)[2]! - water - 3)).toBeLessThan(0.15)
      for (let t = 0; t < FILM_SECONDS; t += 0.1) expect(at(t, WIDE, water)[2]! - water).toBeGreaterThan(2.9)
    }
  })
})

describe('the way', () => {
  /**
   * Outlines and tops of what stands beside it, metres east and north, from footprints, lidar and the drawn buildings.
   * The path was laid with a finer check, against every roof, tree and bridge member; this one is for whoever moves a key.
   */
  const BUILDINGS = [
    ['Waterford Plaza', 72.9, '306 -458, 290 -449, 288 -421, 310 -385, 328 -394, 328 -407, 323 -429'],
    ['The Orpheum', 53.1, '439 -558, 355 -535, 367 -496, 458 -525'],
    ['The block at Main and Beale', 50.3, '486 -454, 390 -423, 374 -477, 468 -508'],
    ['FedExForum', 61, '868 -678, 906 -688, 935 -716, 945 -755, 935 -793, 906 -822, 868 -832, 829 -822, 801 -793, 791 -755, 801 -716, 829 -688'],
    ['Raymond James Tower', 129.9, '648 209, 629 215, 613 248, 619 269, 662 255'],
    ['One Commerce Square', 148.7, '659 -157, 627 -146, 641 -105, 673 -116'],
    ['First Tennessee', 125.3, '848 -104, 812 -89, 824 -54, 864 -68'],
    ['Sterick Building', 129.4, '939 -59, 896 -45, 910 -3, 954 -17'],
    ['The Pyramid', 102.9, '782 1129, 648 1173, 692 1305, 825 1262'],
  ] as const
  /** Metres from a point to an outline, 0 inside it. */
  const beside = (e: number, n: number, outline: number[][]) => {
    let inside = false
    let least = Infinity
    outline.forEach((corner, i) => {
      const [x1, y1] = corner as [number, number]
      const [x0, y0] = outline.at(i - 1) as [number, number]
      const [dx, dy] = [x1 - x0, y1 - y0]
      const k = Math.min(1, Math.max(0, ((e - x0) * dx + (n - y0) * dy) / (dx * dx + dy * dy)))
      least = Math.min(least, Math.hypot(e - x0 - k * dx, n - y0 - k * dy))
      if (y0 > n !== y1 > n && e < x0 + ((n - y0) / dy) * dx) inside = !inside
    })
    return inside ? 0 : least
  }

  test('keeps 12 m from the buildings beside it', () => {
    const path = Array.from({ length: FILM_SECONDS * 10 }, (_, i) => at(i / 10) as [number, number, number])
    for (const [name, top, corners] of BUILDINGS) {
      const outline = corners.split(', ').map((c) => c.split(' ').map(Number))
      const gaps = path.map(([e, n, u]) => Math.hypot(beside(e, n, outline), Math.max(0, u - top)))
      const least = Math.min(...gaps)
      expect(least, `${name} at ${gaps.indexOf(least) / 10} s`).toBeGreaterThan(12)
    }
  })

  test('goes under the Hernando de Soto Bridge between its piers, and back over its approach', () => {
    const [SOUTH, NORTH, UNDERSIDE, ROAD] = [883, 913, 35.9, 41]
    let under = 0
    let over = 0
    for (const water of STAGES)
      for (let t = 0; t < FILM_SECONDS; t += 0.05) {
        const [e, n, u] = at(t, WIDE, water) as [number, number, number]
        if (n < SOUTH - 12 || n > NORTH + 12 || e < -1500 || e > 900) continue
        const beside = Math.max(0, SOUTH - n, n - NORTH)
        if (u < ROAD) {
          under++
          expect(Math.hypot(UNDERSIDE - u, beside), `under at ${t.toFixed(1)} s, water ${water}`).toBeGreaterThan(12)
          expect(u).toBeLessThan(UNDERSIDE)
          for (const pier of [-426.1, -151.8, 122.5]) expect(Math.abs(e - pier)).toBeGreaterThan(40)
        } else {
          over++
          expect(u - ROAD).toBeGreaterThan(40)
          // East of the arches, whose crowns stand 94 m high.
          expect(e).toBeGreaterThan(122.5 + 12)
        }
      }
    expect(under).toBeGreaterThan(50)
    expect(over).toBeGreaterThan(50)
  })

  test('stays off the three old bridges', () => {
    for (let t = 0; t < FILM_SECONDS; t += 0.1) {
      const [e, n] = at(t) as [number, number]
      // Across the bridges, metres downstream of the line the three share.
      const u = -0.7228 * (e + 1160) + 0.6911 * (n + 2090)
      const v = 0.6911 * (e + 1160) + 0.7228 * (n + 2090)
      if (u > -200 && u < 1100) expect(Math.abs(v + 28)).toBeGreaterThan(150)
    }
  })
})

/** The modelled buildings and bridges near the film, as the page draws them. */
const MODELS = new URL('../public/data/models/', import.meta.url)
interface Solid {
  name: string
  index: ArrayLike<number>
  /** Corners, `stride` numbers each; in the world they are `origin` plus `scale` times these. */
  corners: ArrayLike<number>
  stride: number
  scale: number
  origin: readonly number[]
  ball: Sphere
}

function* solids(): Generator<Solid> {
  const json = (file: string): unknown => JSON.parse(readFileSync(new URL(file, MODELS), 'utf8'))
  const unpack = (file: string): ArrayBuffer => new Uint8Array(gunzipSync(readFileSync(new URL(file, MODELS)))).buffer
  for (const area of json('areas.json') as string[]) {
    const { meshes } = json(`${area}.area.json`) as { meshes: { name: string; at: [number, number, number] }[] }
    // The airport and the like are miles away.
    if (!meshes.some(({ at: [e, , n] }) => Math.hypot(e, n) < 4000)) continue
    const files = [`${area}.bin`, `${area}.fine.bin`].filter((f) => existsSync(new URL(f, MODELS)))
    const data = files.flatMap((f) => decodeMeshes(unpack(f)))
    for (const { name, at: place } of meshes) {
      const m = data.find((d) => d.name === name)!
      const move = [place[0], place[1], -place[2]]
      const [x, y, z, radius] = m.sphere
      yield {
        name,
        index: m.index,
        corners: m.position,
        stride: 4,
        scale: m.scale,
        origin: m.origin.map((o, i) => o + move[i]!),
        ball: new Sphere(new Vector3(x, y, z).add(new Vector3(...move)), radius),
      }
    }
  }
  const { head, table, solids: plates } = decodeBridges(unpack('bridges.bin'))
  const whole = { scale: 1, origin: [0, 0, 0] }
  for (const s of plates) {
    const [x, y, z, radius] = s.sphere
    yield { ...whole, name: `bridge, ${s.name}`, index: s.index, corners: s.position, stride: 3, ball: new Sphere(new Vector3(x, y, z), radius) }
  }
  // Bars are lines from one end to the other: triangles without a third side. Each end is four numbers, the third four are something else.
  const index = Uint32Array.from({ length: head.bars * 3 }, (_, i) => Math.floor(i / 3) * 3 + (i % 3 ? 1 : 0))
  yield { ...whole, name: 'bridge, bars', index, corners: new Float32Array(table.buffer), stride: 4, ball: new Sphere(new Vector3(), 5000) }
}

/** A place the camera passes, with the second of the film and the height of the river at which it does. */
interface Place extends Vector3 {
  at: number
  water: number
}

/** The film as points in the world, ten a second, sorted into cells of 16 m as they are asked for. */
class Way {
  readonly points: readonly Place[]
  private cells = new Map<number, readonly Place[]>()

  constructor(waters: readonly number[]) {
    this.points = Array.from({ length: FILM_SECONDS * 10 }, (_, i) => {
      const all = waters.map((water) => {
        const p = filmPose(i / 10 / FILM_SECONDS, WIDE, water)
        return Object.assign(new Vector3(p.east, p.up, -p.north), { at: i / 10, water })
      })
      // Over the city the river makes no difference.
      return all.filter((p, k) => !k || !p.equals(all[k - 1]!))
    }).flat()
  }

  /** Every point that can be within 12 m of a triangle of up to SMALL metres with a corner here. */
  near(x: number, y: number, z: number): readonly Place[] {
    const [i, j, k] = [Math.floor(x / 16), Math.floor(y / 16), Math.floor(z / 16)]
    const key = (i + 2048) * 2 ** 24 + (j + 2048) * 2 ** 12 + k + 2048
    let near = this.cells.get(key)
    if (!near) {
      const middle = new Vector3(i + 0.5, j + 0.5, k + 0.5).multiplyScalar(16)
      this.cells.set(key, (near = this.points.filter((p) => p.distanceTo(middle) < 12 + SMALL + 14)))
    }
    return near
  }
}
const SMALL = 24

describe.skipIf(!existsSync(new URL('areas.json', MODELS)))('what is modelled beside it', () => {
  test('stays 12 m away, every wall, sign and beam', () => {
    const way = new Way([3.31, 14.84, -3.67])
    const t = new Triangle()
    const spot = new Vector3()
    for (const { name, index, corners, stride, scale, origin, ball } of solids()) {
      if (!way.points.some((p) => ball.distanceToPoint(p) < 12)) continue
      const [x, y, z] = origin as [number, number, number]
      const corner = (i: number, out: Vector3) => out.set(x + scale * corners[i * stride]!, y + scale * corners[i * stride + 1]!, z + scale * corners[i * stride + 2]!)
      let least = Infinity
      let where = ''
      // Millions of triangles: most are ruled out by the cell of one corner.
      for (let i = 0; i < index.length; i += 3) {
        const a = corner(index[i]!, t.a)
        const near = way.near(a.x, a.y, a.z)
        const size = Math.max(a.distanceTo(corner(index[i + 1]!, t.b)), a.distanceTo(corner(index[i + 2]!, t.c)))
        if (!near.length && size < SMALL) continue
        for (const p of size < SMALL ? near : way.points) {
          if (p.distanceTo(a) > size + 12) continue
          const gap = t.closestPointToPoint(p, spot).distanceTo(p)
          if (gap >= least) continue
          least = gap
          where = `${name}, ${spot.x.toFixed(0)} east, ${(-spot.z).toFixed(0)} north, ${spot.y.toFixed(0)} up, at ${p.at} s, water ${p.water}`
        }
      }
      expect(least, where).toBeGreaterThan(12)
    }
  })
})

/** The recorded days of the river, as the page plays them. */
const RIVER = new URL('../public/data/river/', import.meta.url)
const riverDays = (): Traffic => {
  const traffic = new Traffic(JSON.parse(readFileSync(new URL('index.json', RIVER), 'utf8')) as RiverIndex)
  for (const { file } of traffic.index.days) traffic.put(JSON.parse(gunzipSync(readFileSync(new URL(file, RIVER))).toString()))
  return traffic
}

describe.skipIf(!existsSync(new URL('index.json', RIVER)))('the boats', () => {
  const traffic = existsSync(new URL('index.json', RIVER)) ? riverDays() : null!
  const FT = 0.3048
  const known = new Map<number, number>()
  /** The opening moment, worked out once for each date. */
  const opening = (ms: number): number => {
    const hour = Math.floor(ms / 3600000)
    if (!known.has(hour)) known.set(hour, openingMoment(ms))
    return known.get(hour)!
  }

  /** A boat with her barges as a box: metres from an eye that far above the water, and the middle of the boat. */
  const box = ({ at: f, raw }: Boat, e: number, n: number, up: number) => {
    const { length, width, antenna } = traffic.index.models[raw.model]!
    const [sin, cos] = [Math.sin(f.h), Math.cos(f.h)]
    const mid = (length / 2 - antenna) * raw.scale
    const [x, y] = [f.e - sin * mid, f.n - cos * mid]
    const along = (e - x) * sin + (n - y) * cos
    const across = Math.abs((e - x) * cos - (n - y) * sin)
    const long = (length * raw.scale) / 2
    const out = (ahead: number, half: number, top: number) => Math.hypot(Math.max(0, along - ahead, -long - along), Math.max(0, across - half), Math.max(0, up - top))
    const tow = raw.tow ? out(long + raw.tow.rows * 60, raw.tow.abreast * 5.4, 4) : Infinity
    return { x, y, away: Math.min(out(long, (width * raw.scale) / 2, 17), tow) }
  }

  test('a tow is on her way under the bridge in the first picture, on every kind of screen', () => {
    // The lowest water on record sends boats through the other span.
    for (const day of traffic.index.days.filter((d) => !d.closed && d.stage > -5)) {
      const film = new Film(fromLocal(2027, 1, 20))
      const choice = traffic.choose(film.timeAt(0), false, opening, () => day.stage)
      const boat = traffic.boats(choice, day.stage, day.opening!.vessel)![0]!
      for (const aspect of [WIDE, PHONE]) {
        const [e, n, , bearing, , fov] = at(0, aspect, day.stage * FT)
        const { x, y } = box(boat, e!, n!, 3)
        const half = Math.atan(Math.tan((fov! / 2) * RAD) * aspect) / RAD
        expect(Math.abs(wrap(Math.atan2(x - e!, y - n!) / RAD - bearing!)), `${day.day} ${boat.raw.name}`).toBeLessThan(half * 0.75)
        expect(boat.at.n + boat.raw.tow!.rows * 60).toBeGreaterThan(884)
      }
    }
  })

  test('the camera keeps clear of every boat there was', () => {
    for (const day of traffic.index.days.filter((d) => !d.closed)) {
      const film = new Film(fromLocal(2027, 1, 20))
      let least = Infinity
      let where = ''
      for (let t = 0; t < FILM_SECONDS; t += 0.2) {
        const [e, n, u] = at(t, WIDE, day.stage * FT)
        const up = u! - day.stage * FT
        // Above the masts, over the city, or in a time lapse in which boats are streaks.
        if (up > 45 || e! > 150 || film.rateAt(t / FILM_SECONDS) > 2000) continue
        const choice = traffic.choose(film.timeAt(t / FILM_SECONDS), false, opening, () => day.stage)
        for (const boat of traffic.boats(choice, day.stage)!) {
          const { away } = box(boat, e!, n!, up)
          if (away < least) [least, where] = [away, `${boat.raw.name} at ${t.toFixed(1)} s, ${day.day}`]
        }
      }
      expect(least, where).toBeGreaterThan(12)
    }
  })

  test('the shot of the old bridges is taken when the water there is open', () => {
    const world = new World({ city: { levers: { riverClosed: false } } } as Context)
    const vessels = { name: 'vessels', traffic, stage: 0 }
    world.add(vessels as System)
    /** Metres from the camera to the nearest boat around the moment of the shot. */
    const nearest = (film: Film, stage: number): number => {
      let least = Infinity
      for (let t = BRIDGES - 6; t <= BRIDGES + 6; t += 1) {
        const [e, n, u] = at(t, WIDE, stage * FT)
        for (const boat of traffic.boats(traffic.choose(film.timeAt(t / FILM_SECONDS), false, openingMoment, usualStage), stage)!)
          least = Math.min(least, box(boat, e!, n!, u! - stage * FT).away)
      }
      return least
    }
    let blocked = 0
    for (const month of [1, 6, 9])
      for (const stage of [-10, 0, 12, 40]) {
        vessels.stage = stage
        const evening = new Film(fromLocal(2026, month, 20)).bridges
        // The planned moment, and the next one at which a boat would come by just then.
        let busy = 60000
        const film = new Film(fromLocal(2026, month, 20))
        for (; busy < 5400000; busy += 90000) {
          film.bridges = evening + busy
          if (nearest(film, stage) < 15) break
        }
        for (const planned of busy < 5400000 ? [evening, evening + busy] : [evening]) {
          film.cast = false
          film.bridges = planned
          const before = nearest(film, stage)
          const casting = new Casting(world, film)
          for (let i = 0; i < 200 && !film.cast; i++) casting.look()
          expect(nearest(film, stage), `month ${month}, ${(planned - evening) / 1000} s late, stage ${stage}`).toBeGreaterThan(25)
          if (before < 15) {
            blocked++
            expect(film.bridges).not.toBe(planned)
          }
        }
      }
    // Boats do come by, or this would prove nothing.
    expect(blocked).toBeGreaterThan(0)
  })
})

describe('the frame', () => {
  test('a tall screen never looks through a keyhole', () => {
    for (const aspect of [390 / 844, 360 / 800, 412 / 915, 3 / 4, 1])
      for (let t = 0; t < FILM_SECONDS; t += 0.5) {
        const fov = at(t, aspect)[5]!
        expect((Math.atan(Math.tan((fov / 2) * RAD) * aspect) / RAD) * 2, `${aspect.toFixed(2)} at ${t} s`).toBeGreaterThan(29.9)
        expect(fov).toBeLessThanOrEqual(78)
      }
  })

  test('the lens widens steadily as the screen gets taller, and not at all on a wide one', () => {
    for (const fov of [23, 31, 42, 50]) {
      expect(lensFor(fov, WIDE)).toBe(fov)
      expect(lensFor(fov, 21 / 9)).toBe(fov)
      let last = fov
      for (let aspect = WIDE; aspect > 0.4; aspect -= 0.02) {
        const f = lensFor(fov, aspect)
        expect(f).toBeGreaterThanOrEqual(last)
        expect(f - last).toBeLessThan(2.5)
        last = f
      }
    }
  })
})

describe('the night', () => {
  const HOUR = 3600000
  /** Long and short nights, and the two on which the clocks change. */
  const DATES = [
    [2026, 12, 24],
    [2026, 6, 21],
    [2026, 3, 7],
    [2026, 3, 8],
    [2026, 10, 31],
    [2026, 11, 1],
    [1937, 2, 10],
  ] as const

  test('runs forward from blue hour to first light and on to the next evening, on any date', () => {
    for (const [y, m, d] of DATES) {
      const film = new Film(fromLocal(y, m, d))
      expect(film.timeAt(0)).toBe(openingMoment(fromLocal(y, m, d)))
      expect(film.timeAt(1)).toBeCloseTo(openingMoment(film.timeAt(0) + 24 * HOUR), 0)
      let least = Infinity
      for (let t = 0.1; t <= FILM_SECONDS; t += 0.1) least = Math.min(least, film.timeAt(t / FILM_SECONDS) - film.timeAt((t - 0.1) / FILM_SECONDS))
      expect(least).toBeGreaterThan(99)
      // Beale Street well after dark.
      expect(film.timeAt(112 / FILM_SECONDS) - film.timeAt(0)).toBeGreaterThanOrEqual(HOUR)
      expect(localHour(film.timeAt(112 / FILM_SECONDS))).toBeGreaterThan(22.4)
      expect(localHour(film.timeAt(112 / FILM_SECONDS))).toBeLessThan(22.6)
      expect(localHour(film.timeAt(207 / FILM_SECONDS))).toBeGreaterThan(4)
      expect(localHour(film.timeAt(207 / FILM_SECONDS))).toBeLessThan(7.5)
    }
  })

  test('has a light show on both bridges when it looks at them, and one quiet colour when the stars come out', () => {
    for (const [y, m, d] of DATES.filter(([year]) => year > 2019)) {
      const film = new Film(fromLocal(y, m, d))
      const lights = (bridge: 'm' | 'harahan', t: number) => programmeAt(bridge, film.timeAt(t / FILM_SECONDS)).kind
      for (let t = 130; t <= 150; t++) expect(lights('m', t), `${m}/${d}, ${t} s`).toBe('show')
      for (let t = 153; t <= 184; t++) expect(lights('harahan', t), `${m}/${d}, ${t} s`).toBe('show')
      expect(lights('harahan', 190)).toBe('still')
      expect(lights('m', 0)).not.toBe('dark')
    }
  })

  test('changes pace gradually and tells the pace it really has', () => {
    for (const [y, m, d] of DATES) {
      const film = new Film(fromLocal(y, m, d))
      const h = 0.02
      let last = film.rateAt(0)
      let lie = 0
      let jolt = 0
      for (let t = h; t < FILM_SECONDS; t += h) {
        const rate = film.rateAt(t / FILM_SECONDS)
        const real = (film.timeAt((t + h / 2) / FILM_SECONDS) - film.timeAt((t - h / 2) / FILM_SECONDS)) / 1000 / h
        lie = Math.max(lie, Math.abs(real - rate) / (0.03 + rate * 0.002))
        jolt = Math.max(jolt, Math.abs(Math.log(rate / last)))
        last = rate
      }
      expect(lie).toBeLessThan(1)
      // No more than a quarter faster or slower within a tenth of a second.
      expect(jolt).toBeLessThan(0.05)
      expect(film.rateAt(0)).toBeCloseTo(film.rateAt(1), 1)
    }
  })

  test('goes at the pace of life where things move close by', () => {
    const film = new Film(fromLocal(2026, 12, 24))
    for (const [from, to] of [
      [0, 27],
      [98, 181],
      [206, 209],
    ] as const)
      for (let t = from; t <= to; t++) expect(film.rateAt(t / FILM_SECONDS), `${t} s`).toBeLessThan(2.2)
  })

  test('waits for a train on the old bridges when one is due', () => {
    let due = fromLocal(2026, 12, 24, 22, 37)
    /** Over the river from the Tennessee side at 11 m/s, in the middle at `due`. */
    const crossing = (o: Partial<Followable>): Followable => ({
      id: 'freight',
      channel: 'rail',
      title: 'Freight train',
      detail: '',
      basis: 'simulated',
      length: 1800,
      pose: (ms) => {
        const s = ((ms - due) / 1000) * 11
        return Math.abs(s) > 3000 ? null : { x: RAIL_CROSSING.east - 0.72 * s, y: 35, z: -RAIL_CROSSING.north - 0.69 * s, heading: Math.atan2(-0.72, 0.69), speed: 11 }
      },
      ...o,
    })
    const seek = (things: Followable[]) => {
      const world = new World({} as Context)
      world.add({ name: 'rail', followables: () => things })
      const film = new Film(fromLocal(2026, 12, 24))
      const casting = new Casting(world, film)
      for (let i = 0; i < 400 && !film.cast; i++) casting.look()
      expect(film.cast).toBe(true)
      return film
    }
    const planned = new Film(fromLocal(2026, 12, 24))
    const film = seek([crossing({ id: 'tram', length: 30 }), crossing({})])
    // Its engine is on the way to the middle of the river, with its lamp ahead.
    expect(film.bridges).toBeGreaterThan(due - 45000)
    expect(film.bridges).toBeLessThan(due - 10000)
    // What has been shown by then stays as it was, and time still runs forward everywhere.
    for (let t = 0; t <= SETTLED + 2; t += 2) expect(Math.abs(film.timeAt(t / FILM_SECONDS) - planned.timeAt(t / FILM_SECONDS))).toBeLessThan(1)
    for (let t = 0; t < FILM_SECONDS; t++) expect(film.timeAt((t + 1) / FILM_SECONDS)).toBeGreaterThan(film.timeAt(t / FILM_SECONDS))
    // Everything from Beale Street on comes later with it, at its own pace, and the lights still play.
    for (let t = 98; t <= 181; t++) expect(film.rateAt(t / FILM_SECONDS)).toBeLessThan(2.2)
    due = fromLocal(2026, 12, 24, 22, 39, 20)
    const late = seek([crossing({})])
    expect(late.bridges - film.bridges).toBeGreaterThan(100000)
    for (const t of [130, 150, 184]) expect(programmeAt('m', late.timeAt(t / FILM_SECONDS)).kind, `${t} s`).toBe('show')
    const none = [[], [crossing({ id: 'tram', length: 30 })], [crossing({ channel: 'river' })], [crossing({ pose: () => null })]]
    for (const things of none) expect(seek(things).bridges).toBe(planned.bridges)
    // Trouble with the trains does not stop the film.
    const broken = crossing({
      pose: () => {
        throw new Error('no such train')
      },
    })
    expect(seek([broken]).bridges).toBe(planned.bridges)
  })

  test.skipIf(!existsSync(RAILS))('has the lit front of a train in the picture for eight seconds and more, by the real timetable', () => {
    const ways = readRailWays(new Uint8Array(gunzipSync(readFileSync(RAILS))).buffer)
    const pose = (id: string, ms: number) => {
      const t = trainAt(id, ms)
      if (!t || t.head < 5) return null
      const p = ways.place(WAYS[t.way]!, t.head)
      const q = ways.place(WAYS[t.way]!, t.head - 5)
      return { x: p.east, y: p.up, z: -p.north, heading: Math.atan2(p.east - q.east, p.north - q.north), speed: t.speed }
    }
    const world = new World({} as Context)
    const followables = (ms: number) =>
      trains(ms).map(({ id, length }): Followable => ({ id, channel: 'rail', title: '', detail: '', basis: 'simulated', length, pose: (now) => pose(id, now) }))
    world.add({ name: 'trains', followables })
    for (let day = 0; day < 365; day += 15) {
      const film = new Film(fromLocal(2026, 12, 24 + day))
      const casting = new Casting(world, film)
      while (!film.cast) casting.look()
      for (const aspect of [WIDE, PHONE]) {
        let seconds = 0
        for (let t = 160; t <= 186; t++) {
          const [e, n, , bearing, , fov] = at(t, aspect) as [number, number, number, number, number, number]
          const half = Math.atan(Math.tan((fov / 2) * RAD) * aspect) / RAD
          const ms = film.timeAt(t / FILM_SECONDS)
          const seen = trains(ms).some(({ id, length }) => {
            const p = length > 250 && pose(id, ms)
            if (!p || p.y < 30 || Math.hypot(p.x - RAIL_CROSSING.east, p.z + RAIL_CROSSING.north) > 540) return false
            const from = Math.atan2(p.x - e, -p.z - n) / RAD
            return Math.abs(wrap(from - bearing)) < half && Math.abs(wrap(from + 180 - p.heading / RAD)) < 82
          })
          if (seen) seconds++
        }
        expect(seconds, `${new Date(film.bridges).toISOString()}, ${aspect.toFixed(2)}`).toBeGreaterThanOrEqual(8)
      }
    }
  })
})

// Comes last: from here on the record of the gauge is loaded.
describe('the river that carries the camera', () => {
  test.skipIf(!existsSync(GAUGE))('never steps, not even where the record of the gauge has a gap or ends', () => {
    const raw = gunzipSync(readFileSync(GAUGE))
    loadStages(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer)
    const minute = 60000
    let edges = 0
    let known = false
    for (let ms = Date.UTC(1884, 11, 25, 14); ms < Date.UTC(2027, 1, 1); ms += 24 * 60 * minute) {
      const now = recordedStage(ms) !== null
      if (now !== known) {
        edges++
        // A gap begins and ends at the hour the gauge is read.
        for (const at of [ms - 24 * 60 * minute, ms]) expect(Math.abs(usualStage(at + minute) - usualStage(at - minute)), new Date(at).toISOString()).toBeLessThan(0.02)
      }
      known = now
    }
    expect(known).toBe(false)
    expect(edges).toBeGreaterThan(1)
    // A week after the last reading the usual level counts again.
    let last = Date.UTC(2026, 11, 1, 14)
    while (recordedStage(last) !== null) last += 24 * 60 * minute
    expect(usualStage(last + 7 * 24 * 60 * minute)).toBeCloseTo(usualStage(last + (7 + 365 * 4 + 1) * 24 * 60 * minute), 1)
  })
})
