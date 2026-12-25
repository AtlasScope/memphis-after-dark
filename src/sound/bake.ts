/** Orders sounds from the worker and keeps them as audio buffers until they have not been used for a while. */
import type { BakeReply, BakeRequest } from './bake.worker'
import type { Dish, Orders } from './recipes'

interface Entry {
  buffer: AudioBuffer | null
  bytes: number
  used: number
}

/** Finer than this no sound is made: the rest is above hearing and only costs time and memory. */
const FINEST = 48000

export class Bakery {
  private readonly shelf = new Map<string, Entry>()
  private readonly orders = new Map<number, { key: string; run: () => Promise<void> }>()
  private readonly waiting = new Map<string, ((b: AudioBuffer | null) => void)[]>()
  private worker: Worker | null = null
  private next = 1
  private clock = 0
  private bytes = 0

  constructor(
    private readonly ctx: BaseAudioContext,
    /** Memory kept for finished sounds, bytes. */
    private readonly larder = 48e6,
  ) {
    try {
      this.worker = new Worker(new URL('./bake.worker.ts', import.meta.url), { type: 'module' })
      this.worker.onmessage = (e: MessageEvent<BakeReply>) => this.receive(e.data)
      this.worker.onerror = () => this.withoutWorker()
    } catch {
      this.worker = null
    }
  }

  /** Orders still in the oven. */
  get pending(): number {
    return this.orders.size
  }

  /** The sound if it is ready; otherwise it is ordered and null comes back. */
  get<K extends Dish>(name: K, order: Orders[K], priority = 1): AudioBuffer | null {
    const key = name + JSON.stringify(order)
    const have = this.shelf.get(key)
    if (have) {
      have.used = ++this.clock
      return have.buffer
    }
    this.order(key, name, order, priority)
    return null
  }

  /** Resolves with the sound, or null if it could not be made. */
  want<K extends Dish>(name: K, order: Orders[K], priority = 1): Promise<AudioBuffer | null> {
    const ready = this.get(name, order, priority)
    if (ready) return Promise.resolve(ready)
    const key = name + JSON.stringify(order)
    return new Promise((ok) => {
      const list = this.waiting.get(key)
      if (list) list.push(ok)
      else this.waiting.set(key, [ok])
    })
  }

  close(): void {
    this.worker?.terminate()
    this.worker = null
    this.orders.clear()
    this.shelf.clear()
  }

  private order<K extends Dish>(key: string, name: K, order: Orders[K], priority: number): void {
    this.shelf.set(key, { buffer: null, bytes: 0, used: ++this.clock })
    const id = this.next++
    // The browser insists that the echo of a room comes at the pace of its own clock.
    const rate = name === 'room' ? this.ctx.sampleRate : Math.min(FINEST, this.ctx.sampleRate)
    // The worker brings its own copy of the recipes; the page fetches one only if it has to cook by itself.
    const run = async (): Promise<void> => {
      const { cook } = await import('./recipes')
      const clip = cook(name, order, rate)
      this.receive({ id, rate: clip.rate, channels: clip.channels })
    }
    this.orders.set(id, { key, run })
    if (this.worker) {
      const request: BakeRequest = { id, name, order, rate, priority }
      this.worker.postMessage(request)
    } else setTimeout(() => void run(), 0)
  }

  /** Browsers that refuse the worker get the same sounds, made in the gaps of the main thread. */
  private withoutWorker(): void {
    if (!this.worker) return
    this.worker.terminate()
    this.worker = null
    let wait = 0
    for (const o of this.orders.values()) setTimeout(() => void o.run(), (wait += 30))
  }

  private receive(reply: BakeReply): void {
    const o = this.orders.get(reply.id)
    if (!o) return
    this.orders.delete(reply.id)
    const entry = this.shelf.get(o.key)
    if (!entry) return
    if (reply.error || !reply.channels.length) console.warn('A sound could not be made', o.key.slice(0, 40), reply.error)
    else {
      const n = reply.channels[0]!.length
      const buffer = this.ctx.createBuffer(reply.channels.length, n, reply.rate)
      reply.channels.forEach((c, i) => buffer.copyToChannel(c as Float32Array<ArrayBuffer>, i))
      entry.buffer = buffer
      entry.bytes = n * reply.channels.length * 4
      this.bytes += entry.bytes
      this.clear()
    }
    for (const ok of this.waiting.get(o.key) ?? []) ok(entry.buffer)
    this.waiting.delete(o.key)
  }

  /** Lets go of what has not been asked for the longest. Sources that are still playing keep their buffers alive. */
  private clear(): void {
    if (this.bytes < this.larder) return
    const old = [...this.shelf].filter(([, e]) => e.buffer).sort((a, b) => a[1].used - b[1].used)
    for (const [key, e] of old) {
      if (this.bytes < this.larder * 0.75) break
      this.bytes -= e.bytes
      this.shelf.delete(key)
    }
  }
}
