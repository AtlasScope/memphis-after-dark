/** A small pool of workers that decompress, decode and mesh streamed files. */
export class WorkerPool {
  private workers: { w: Worker; busy: number }[] = []
  private waiting = new Map<number, { ok: (v: unknown) => void; fail: (e: Error) => void; w: number }>()
  private next = 1

  constructor(size = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 4) - 1))) {
    for (let i = 0; i < size; i++) {
      const w = new Worker(new URL('./world.worker.ts', import.meta.url), { type: 'module' })
      w.onmessage = (e: MessageEvent<{ id: number; result?: unknown; error?: string }>) => {
        const job = this.waiting.get(e.data.id)
        if (!job) return
        this.waiting.delete(e.data.id)
        this.workers[job.w]!.busy--
        if (e.data.error) job.fail(new Error(e.data.error))
        else job.ok(e.data.result)
      }
      this.workers.push({ w, busy: 0 })
    }
  }

  get pending(): number {
    return this.waiting.size
  }

  run<T>(kind: string, data: ArrayBuffer, options?: unknown): Promise<T> {
    let best = 0
    for (let i = 1; i < this.workers.length; i++) if (this.workers[i]!.busy < this.workers[best]!.busy) best = i
    const id = this.next++
    this.workers[best]!.busy++
    return new Promise<T>((ok, fail) => {
      this.waiting.set(id, { ok: ok as (v: unknown) => void, fail, w: best })
      this.workers[best]!.w.postMessage({ id, kind, data, options }, [data])
    })
  }
}
