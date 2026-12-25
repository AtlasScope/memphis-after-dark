/** Works out where everybody is, off the main thread, half a minute at a time. */
import { decodePeople, type PeopleData } from './people.decode'
import { trimmed, type PeopleWindow } from './people.window'
import { parade } from './people.parade'

export interface Wish {
  index: number
}
export type PeopleAsk = { kind: 'start'; base: string } | { kind: 'want'; stamp: number; windows: Wish[]; got: number }
export type PeopleSays = { kind: 'figures'; data: PeopleData } | { kind: 'window'; stamp: number; window: PeopleWindow } | { kind: 'failed'; why: string }

const post = (m: PeopleSays, parts: ArrayBufferView[] = []): void => self.postMessage(m, { transfer: parts.map((v) => v.buffer as ArrayBuffer) })

async function unpacked(url: string): Promise<ArrayBuffer> {
  for (let attempt = 0; ; attempt++) {
    try {
      const r = await fetch(url)
      if (!r.ok || !r.body) throw new Error(`${r.status} ${url}`)
      return await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    } catch (e) {
      if (attempt === 2) throw e
      await new Promise((ok) => setTimeout(ok, 500 * (attempt + 1)))
    }
  }
}

let data: Pick<PeopleData, 'pieces' | 'far' | 'clips'> | null = null
let wish: Extract<PeopleAsk, { kind: 'want' }> | null = null

function work(): void {
  if (!data || !wish) return
  for (const { index } of wish.windows) {
    const window = trimmed(parade(index, data))
    post({ kind: 'window', stamp: wish.stamp, window }, [window.points, window.acts, window.span, window.look, window.parts, window.far, window.who])
  }
}

async function start(base: string): Promise<void> {
  const [figures, motion] = await Promise.all([unpacked(base + 'models/people.bin'), unpacked(base + 'people/motion.bin')])
  const all = decodePeople(figures, motion)
  data = { pieces: all.pieces, far: all.far, clips: all.clips }
  post({ kind: 'figures', data: all }, [all.corners, all.bones, all.faces])
  work()
}

self.onmessage = (event: MessageEvent<PeopleAsk>) => {
  const m = event.data
  if (m.kind === 'start') start(m.base).catch((e: unknown) => post({ kind: 'failed', why: String(e) }))
  else {
    wish = m
    work()
  }
}
