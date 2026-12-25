/** Makes sounds away from the main thread, one at a time, the most urgent first. */
import { cook, type Dish, type Orders } from './recipes'

export interface BakeRequest {
  id: number
  name: Dish
  order: Orders[Dish]
  rate: number
  /** Lower is sooner. */
  priority: number
}

export interface BakeReply {
  id: number
  rate: number
  channels: Float32Array[]
  error?: string
}

const waiting: BakeRequest[] = []
let busy = false

function next(): void {
  if (!waiting.length) {
    busy = false
    return
  }
  let best = 0
  for (let i = 1; i < waiting.length; i++) if (waiting[i]!.priority < waiting[best]!.priority) best = i
  const { id, name, order, rate } = waiting.splice(best, 1)[0]!
  try {
    const clip = cook(name, order as never, rate)
    const reply: BakeReply = { id, rate: clip.rate, channels: clip.channels }
    self.postMessage(reply, { transfer: clip.channels.map((c) => c.buffer) })
  } catch (e) {
    const reply: BakeReply = { id, rate, channels: [], error: String(e) }
    self.postMessage(reply)
  }
  // Give newly arrived orders a chance to jump the queue.
  setTimeout(next, 0)
}

self.onmessage = (e: MessageEvent<BakeRequest>) => {
  waiting.push(e.data)
  if (busy) return
  busy = true
  setTimeout(next, 0)
}
