import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Loader } from '../src/world/loader'

const reply = (pieces: string[], open = false): Response =>
  new Response(
    new ReadableStream<Uint8Array>({
      start(c) {
        for (const p of pieces) c.enqueue(new TextEncoder().encode(p))
        if (!open) c.close()
      },
    }),
    { headers: { 'content-type': 'text/plain' } },
  )

/** Fails like the real thing when the request is given up. */
const never = (signal: AbortSignal): Promise<Response> => new Promise((_, no) => signal.addEventListener('abort', () => no(new DOMException('gone', 'AbortError'))))

describe('the loader', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.spyOn(console, 'warn').mockImplementation(() => {})
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('hands over the whole file with its type', async () => {
    vi.stubGlobal('fetch', async () => reply(['low ', 'water']))
    const loader = new Loader('/data/')
    let text = ''
    let type: string | null = ''
    loader.add('a', 1, async (r) => {
      type = r.headers.get('content-type')
      text = await r.text()
    })
    await vi.advanceTimersByTimeAsync(10)
    expect(text).toBe('low water')
    expect(type).toBe('text/plain')
    expect(loader.pending).toBe(0)
  })

  it('asks again when a connection dies without a word', async () => {
    let asked = 0
    vi.stubGlobal('fetch', (_: string, o: RequestInit) => (++asked === 1 ? never(o.signal!) : Promise.resolve(reply(['here']))))
    const loader = new Loader('/data/')
    let text = ''
    loader.add('a', 1, async (r) => void (text = await r.text()))
    await vi.advanceTimersByTimeAsync(39_000)
    expect(asked).toBe(1)
    await vi.advanceTimersByTimeAsync(2_000)
    expect(asked).toBe(2)
    expect(text).toBe('here')
    expect(loader.failures).toBe(0)
  })

  it('leaves slow work on a complete file alone', async () => {
    let asked = 0
    vi.stubGlobal('fetch', async () => (asked++, reply(['all of it'])))
    const loader = new Loader('/data/')
    let done = false
    loader.add('a', 1, async (r) => {
      await r.text()
      await new Promise((ok) => setTimeout(ok, 300_000))
      done = true
    })
    await vi.advanceTimersByTimeAsync(301_000)
    expect(asked).toBe(1)
    expect(done).toBe(true)
  })

  it('gives up after three attempts and frees its place', async () => {
    let asked = 0
    vi.stubGlobal('fetch', (_: string, o: RequestInit) => (asked++, never(o.signal!)))
    const loader = new Loader('/data/', 1)
    loader.add('a', 1, async () => {})
    await vi.advanceTimersByTimeAsync(400_000)
    expect(asked).toBe(3)
    expect(loader.failures).toBe(1)
    expect(loader.pending).toBe(0)
  })

  it('stops at once when nobody wants the file any more', async () => {
    let asked = 0
    vi.stubGlobal('fetch', (_: string, o: RequestInit) => (asked++, never(o.signal!)))
    const loader = new Loader('/data/')
    const job = loader.add('a', 1, async () => {})
    await vi.advanceTimersByTimeAsync(10)
    loader.cancel(job)
    await vi.advanceTimersByTimeAsync(10)
    expect(asked).toBe(1)
    expect(loader.failures).toBe(0)
    expect(loader.pending).toBe(0)
  })
})
