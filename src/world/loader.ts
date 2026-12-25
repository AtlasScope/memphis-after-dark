/** Priority queue for everything the city streams in. */
import { ClampToEdgeWrapping, LinearFilter, LinearMipmapLinearFilter, NearestFilter, NoColorSpace, RedFormat, RepeatWrapping, Texture } from 'three'
export interface Job {
  url: string
  /** Lower runs first. */
  priority: number
  run: (r: Response) => Promise<void>
  signal: AbortController
}

/** How long a download may stand still before it is asked for again, milliseconds. */
const PATIENCE = 40_000

/** One attempt at a download. A connection that has died without a word would hold its place in the queue for good, so silence ends it. */
class Line {
  private end = new AbortController()
  private timer: ReturnType<typeof setTimeout> | undefined

  constructor(
    private job: AbortSignal,
    private patience: number,
  ) {
    if (job.aborted) this.end.abort()
    job.addEventListener('abort', this.stop)
    this.wait()
  }

  get signal(): AbortSignal {
    return this.end.signal
  }

  private stop = (): void => this.end.abort()

  private wait(): void {
    clearTimeout(this.timer)
    this.timer = setTimeout(this.stop, this.patience)
  }

  /** The same response, with every arriving piece counted as a sign of life. What follows the last piece is our own work and may take its time. */
  watch(r: Response): Response {
    if (!r.body) {
      clearTimeout(this.timer)
      return r
    }
    const heard = new TransformStream<Uint8Array, Uint8Array>({
      transform: (piece, out) => {
        this.wait()
        out.enqueue(piece)
      },
      flush: () => clearTimeout(this.timer),
    })
    return new Response(r.body.pipeThrough(heard), { status: r.status, headers: r.headers })
  }

  close(): void {
    clearTimeout(this.timer)
    this.job.removeEventListener('abort', this.stop)
  }
}

export class Loader {
  private queue: Job[] = []
  private active = 0
  private idle: (() => void)[] = []
  failures = 0
  bytes = 0

  constructor(
    readonly base: string,
    private maxActive = 10,
  ) {}

  get pending(): number {
    return this.queue.length + this.active
  }

  add(url: string, priority: number, run: (r: Response) => Promise<void>): Job {
    const job: Job = { url, priority, run, signal: new AbortController() }
    this.queue.push(job)
    queueMicrotask(() => this.pump())
    return job
  }

  cancel(job: Job): void {
    const i = this.queue.indexOf(job)
    if (i >= 0) this.queue.splice(i, 1)
    else job.signal.abort()
    this.settle()
  }

  private pump(): void {
    while (this.active < this.maxActive && this.queue.length) {
      let best = 0
      for (let i = 1; i < this.queue.length; i++) if (this.queue[i]!.priority < this.queue[best]!.priority) best = i
      const job = this.queue.splice(best, 1)[0]!
      this.active++
      void this.start(job)
    }
  }

  private async start(job: Job): Promise<void> {
    for (let attempt = 0; attempt < 3; attempt++) {
      const line = new Line(job.signal.signal, PATIENCE * 2 ** attempt)
      try {
        const r = await fetch(this.base + job.url, { signal: line.signal })
        if (!r.ok) throw new Error(`${r.status} ${job.url}`)
        this.bytes += Number(r.headers.get('content-length') ?? 0)
        await job.run(line.watch(r))
        break
      } catch (e) {
        if (job.signal.signal.aborted) break
        if (attempt === 2) {
          this.failures++
          console.warn('Could not load', job.url, e)
        } else await new Promise((ok) => setTimeout(ok, 400 * (attempt + 1)))
      } finally {
        line.close()
      }
    }
    this.active--
    this.pump()
    this.settle()
  }

  private settle(): void {
    if (this.pending === 0) for (const f of this.idle.splice(0)) f()
  }

  /** Resolves when nothing is queued or in flight. */
  whenIdle(): Promise<void> {
    return this.pending === 0 ? Promise.resolve() : new Promise((ok) => this.idle.push(ok))
  }
}

/**
 * Downloads something a whole part of the city stands on, such as its table of contents. A phone between two masts drops a
 * request now and then, and one dropped request must not leave that part out for the rest of the visit.
 */
async function insist<T>(url: string, read: (r: Response) => Promise<T>): Promise<T> {
  const never = new AbortController().signal
  for (let attempt = 0; ; attempt++) {
    const line = new Line(never, 10_000 * 2 ** attempt)
    try {
      const r = await fetch(url, { signal: line.signal })
      if (!r.ok) throw new Error(`${r.status} ${url}`)
      return await read(line.watch(r))
    } catch (e) {
      if (attempt === 3) throw e
      await new Promise((ok) => setTimeout(ok, 400 * (attempt + 1)))
    } finally {
      line.close()
    }
  }
}

export const readJson = <T>(url: string): Promise<T> => insist(url, (r) => r.json() as Promise<T>)

/** Reads a gzip-compressed payload. */
export async function gunzip(r: Response): Promise<ArrayBuffer> {
  if (!r.body) return r.arrayBuffer()
  return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
}

export interface LookupOptions {
  repeat?: boolean
  mipmaps?: boolean
  anisotropy?: number
  /** One channel of whole numbers: never blended. */
  codes?: boolean
}

/** Loads an image as plain numbers: no colour management, no premultiplied alpha, row 0 first. */
export async function loadLookup(url: string, o: LookupOptions = {}): Promise<Texture> {
  const bitmap = await createImageBitmap(await insist(url, (r) => r.blob()), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })
  const t = new Texture(bitmap)
  t.colorSpace = NoColorSpace
  if (o.codes) {
    t.format = RedFormat
    t.magFilter = t.minFilter = NearestFilter
    t.generateMipmaps = false
    t.needsUpdate = true
    return t
  }
  t.flipY = false
  t.wrapS = t.wrapT = o.repeat ? RepeatWrapping : ClampToEdgeWrapping
  t.magFilter = LinearFilter
  t.minFilter = o.mipmaps === false ? LinearFilter : LinearMipmapLinearFilter
  t.generateMipmaps = o.mipmaps !== false
  t.anisotropy = o.anisotropy ?? 1
  t.needsUpdate = true
  return t
}
