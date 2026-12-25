// The surface of the streets in an area as the browser draws it, for paving.py:
//   node streets.mts <folder of roads/near> <east0> <north0> <east1> <north1> <out>
// Writes three corners a triangle, each east, height and north in metres as float32.
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { registerHooks } from 'node:module'
import { gunzipSync } from 'node:zlib'

// The sources of the page name each other without ".ts", as its bundler likes it. Node wants the whole name.
registerHooks({ resolve: (name, context, next) => next(/^\.\.?\//.test(name) && !/\.m?ts$/.test(name) ? `${name}.ts` : name, context) })
const { decodeStreets, meshStreets } = await import('../../../src/workers/roads.decode.ts')

const [folder = '', e0, n0, e1, n1, out = ''] = process.argv.slice(2)
const [west, south, east, north] = [Number(e0), Number(n0), Number(e1), Number(n1)]
// The squares of pipeline/roads: 640 m wide, counted from the south-west corner of the map
const SIZE = 640
const square = (v: number): number => Math.floor((v + 40960) / SIZE)
const corners: number[] = []
for (let x = square(west); x <= square(east); x++) {
  for (let y = square(south); y <= square(north); y++) {
    const file = `${folder}/${x}_${y}.bin`
    if (!existsSync(file)) continue
    const raw = readFileSync(file)
    const plain = raw[0] === 0x1f ? gunzipSync(raw) : raw
    const m = meshStreets(decodeStreets(new Uint8Array(plain).buffer), { set: 'near' })
    const at = (i: number): [number, number, number] => {
      const k = m.index[i]! * 4
      return [m.east + m.position[k]! * m.step, m.base + m.position[k + 1]! * m.stepH, m.north + m.position[k + 2]! * m.step]
    }
    for (let i = 0; i < m.paint; i += 3) {
      const [a, b, c] = [at(i), at(i + 1), at(i + 2)]
      if (Math.min(a[0], b[0], c[0]) > east || Math.max(a[0], b[0], c[0]) < west || Math.min(a[2], b[2], c[2]) > north || Math.max(a[2], b[2], c[2]) < south) continue
      corners.push(...a, ...b, ...c)
    }
  }
}
writeFileSync(out, new Uint8Array(new Float32Array(corners).buffer))
