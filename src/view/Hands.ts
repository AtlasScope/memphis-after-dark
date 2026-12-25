/** Turns mouse, touch, trackpad and keyboard into camera wishes, once per frame. Knows the page, not the city. */

/** CSS pixels from the top left corner of the picture. */
export interface Point {
  x: number
  y: number
}

export interface Wishes {
  /** Something was done that should put the camera in the visitor's hands. */
  acted: boolean
  /** One pointer dragging: where it was at the last frame and where it is now. */
  drag: { from: Point; to: Point; fresh: boolean; orbit: boolean; touch: boolean } | null
  /**
   * Two fingers: how far they spread (ratio), turned (radians) and slid up together (pixels), and how their middle
   * moved apart from that.
   */
  pinch: { from: Point; to: Point; fresh: boolean; spread: number; twist: number; lift: number } | null
  /** Wheel or trackpad pinch: natural logarithm of the wanted change of distance, negative is closer. */
  wheel: { at: Point; amount: number } | null
  /** A double click or double tap. */
  double: Point | null
  /** Seconds a single finger has rested on the picture without moving. */
  hold: number
  /** Keys held: each -1, 0 or 1. */
  keys: { right: number; ahead: number; rise: number; turn: number; fast: boolean; any: boolean }
}

export type Kind = 'mouse' | 'touch' | 'pen'
type Gesture = MouseEvent & { scale: number }

interface Finger extends Point {
  /** Eased position: takes the steps out of slow frames and coarse sensors. */
  sx: number
  sy: number
  x0: number
  y0: number
  /** When it went down: seconds of drawing, and milliseconds by the clock of the events. */
  since: number
  down: number
  kind: Kind
  orbit: boolean
  dragging: boolean
  /** It came down where a tap has just been: lifted again it makes a double tap, and sliding it zooms. */
  again: boolean
  sliding: boolean
  /** It has done something else already and is no tap any more. */
  used: boolean
  /** The camera has heard of its drag. */
  told: boolean
}

const MOVES: Readonly<Record<string, readonly ['right' | 'ahead' | 'rise' | 'turn', 1 | -1]>> = {
  KeyW: ['ahead', 1],
  ArrowUp: ['ahead', 1],
  KeyS: ['ahead', -1],
  ArrowDown: ['ahead', -1],
  KeyD: ['right', 1],
  ArrowRight: ['right', 1],
  KeyA: ['right', -1],
  ArrowLeft: ['right', -1],
  KeyR: ['rise', 1],
  PageUp: ['rise', 1],
  KeyF: ['rise', -1],
  PageDown: ['rise', -1],
  KeyE: ['turn', 1],
  KeyQ: ['turn', -1],
}

/** Pixels a pointer may wander and still count as a click. */
const SLOP = { mouse: 3, pen: 5, touch: 9 } as const
/**
 * Milliseconds a click may last, and that may pass between two that count as one double click. The events tell: they
 * know when they happened, even while the page is slow to draw.
 */
const TAP = 400
const DOUBLE = 400
/** Per second: how fast the eased position follows the real one. */
const EASE = 45
/** Natural logarithm of distance per pixel of wheel travel: a notch of a common mouse comes a fifth closer. */
const WHEEL = 0.0021
const PINCH = 0.011
/** The same per pixel that one finger slides after a double tap, and for a tap of two fingers: twice as far away. */
const SLIDE = 0.008
const BACK = 0.69

/** Places where letters and arrows already mean something. */
const TYPING =
  'input, textarea, select, [contenteditable=""], [contenteditable=true], [role=slider], [role=spinbutton], [role=listbox], [role=menu], [role=radiogroup], [role=tablist], dialog'

/** Two fingers: their middle, how far apart they are, the angle of the line between them and the height of each. */
interface Pair extends Point {
  reach: number
  angle: number
  a: number
  b: number
  /** How far both have slid down the screen together: that tilts the view and does not move it. */
  slid: number
}

/**
 * A small movement that has to be meant: nothing happens until it passes `least`. What it held back until then is
 * made up for along the way, so that the city ends up under the fingers again.
 */
class Threshold {
  private sum = 0
  private owed = 0
  private open = false
  constructor(private least: number) {}

  reset(): void {
    this.sum = this.owed = 0
    this.open = false
  }

  pass(change: number): number {
    if (this.open) {
      if (change * this.owed <= 0) return change
      const paid = Math.sign(change) * Math.min(Math.abs(this.owed), Math.abs(change) * 0.5)
      this.owed -= paid
      return change + paid
    }
    this.sum += change
    if (Math.abs(this.sum) < this.least) return 0
    this.open = true
    this.owed = Math.sign(this.sum) * this.least
    return this.sum - this.owed
  }
}

export class Hands {
  onTap: (at: Point, kind: Kind) => void = () => {}
  onHover: (at: Point | null, kind: Kind) => void = () => {}
  private fingers = new Map<number, Finger>()
  private pair: Pair | null = null
  /** A drag so quick that it was over before the next frame. */
  private flung: Finger | null = null
  private pairing = { spread: new Threshold(0.05), twist: new Threshold(0.07), lift: new Threshold(8) }
  private gesture = 1
  private fresh = false
  private keys = new Set<string>()
  private shift = false
  private wheel = 0
  private wheelAt: Point = { x: 0, y: 0 }
  private lastTap: (Point & { at: number }) | null = null
  private double: Point | null = null
  private acted = false
  private hover: { at: Point | null; kind: Kind } | null = null
  private hoverAge = 1
  private now = 0
  private off: (() => void)[] = []
  private box = { left: 0, top: 0, width: 1, height: 1 }

  constructor(readonly dom: HTMLElement) {
    const page: EventTarget = dom.ownerDocument?.defaultView ?? globalThis
    const on = (target: EventTarget, type: string, f: (e: never) => void, o: AddEventListenerOptions = { passive: false }) => {
      target.addEventListener(type, f as unknown as EventListener, o)
      this.off.push(() => target.removeEventListener(type, f as unknown as EventListener, o))
    }
    if (dom.style) dom.style.touchAction = 'none'
    on(dom, 'pointerdown', (e: PointerEvent) => this.down(e))
    on(dom, 'pointermove', (e: PointerEvent) => this.move(e))
    on(dom, 'pointerup', (e: PointerEvent) => this.up(e, true))
    on(dom, 'pointercancel', (e: PointerEvent) => this.up(e, false))
    on(dom, 'lostpointercapture', (e: PointerEvent) => this.up(e, false))
    on(dom, 'pointerleave', (e: PointerEvent) => e.pointerType !== 'touch' && (this.hover = { at: null, kind: e.pointerType as Kind }))
    on(dom, 'wheel', (e: WheelEvent) => this.roll(e))
    // Browsers would scroll, zoom the page or open a menu.
    for (const type of ['contextmenu', 'touchmove', 'gestureend']) on(dom, type, (e: Event) => e.preventDefault())
    on(dom, 'gesturestart', (e: Gesture) => this.spread(e, true))
    on(dom, 'gesturechange', (e: Gesture) => this.spread(e, false))
    on(page, 'keydown', (e: KeyboardEvent) => this.press(e))
    on(page, 'keyup', (e: KeyboardEvent) => this.lift(e))
    on(page, 'blur', () => this.letGo())
  }

  /** The picture on the page, CSS pixels. */
  get frame(): Readonly<{ left: number; top: number; width: number; height: number }> {
    return this.box
  }

  dispose(): void {
    for (const f of this.off) f()
    this.off = []
    this.letGo()
  }

  /** What the hands want for the coming frame. */
  read(dt: number): Wishes {
    this.now += dt
    this.measure()
    const fade = 1 - Math.exp(-EASE * dt)
    const all = [...this.fingers.values()]
    if (!all.length && this.flung) all.push(this.flung)
    this.flung = null
    const before = new Map<Finger, Point>()
    for (const f of all) {
      before.set(f, { x: f.sx, y: f.sy })
      f.sx += (f.x - f.sx) * fade
      f.sy += (f.y - f.sy) * fade
    }
    const out: Wishes = { acted: this.acted, drag: null, pinch: null, wheel: null, double: this.double, hold: 0, keys: this.held() }
    const f = all[0]
    if (all.length >= 2) out.pinch = this.pinch(all[0]!, all[1]!)
    else if (f?.dragging) {
      out.drag = { from: before.get(f)!, to: { x: f.sx, y: f.sy }, fresh: this.fresh, orbit: f.orbit, touch: f.kind === 'touch' }
      f.told = true
    } else if (f?.sliding) {
      this.wheelAt = { x: f.x0, y: f.y0 }
      this.wheel -= (f.sy - before.get(f)!.y) * SLIDE
    } else if (f && f.kind !== 'mouse') out.hold = this.now - f.since
    if (this.wheel) out.wheel = { at: { ...this.wheelAt }, amount: this.wheel }
    out.acted ||= out.keys.any
    this.fresh = false
    this.acted = false
    this.wheel = 0
    this.double = null
    this.hoverAge += dt
    if (this.hover && this.hoverAge >= 0.05) {
      this.onHover(this.hover.at, this.hover.kind)
      this.hover = null
      this.hoverAge = 0
    }
    return out
  }

  /** Drops everything held, as when the window loses the keyboard. */
  letGo(): void {
    this.keys.clear()
    this.shift = false
    this.fingers.clear()
    this.pair = null
    this.flung = null
  }

  private measure(): void {
    const r = this.dom.getBoundingClientRect()
    this.box = { left: r.left, top: r.top, width: Math.max(1, r.width), height: Math.max(1, r.height) }
  }

  private at(e: MouseEvent): Point {
    return { x: e.clientX - this.box.left, y: e.clientY - this.box.top }
  }

  private down(e: PointerEvent): void {
    this.measure()
    const kind = e.pointerType as Kind
    if (this.fingers.size >= 2 || (kind === 'mouse' && this.fingers.size)) return
    const p = this.at(e)
    const last = this.lastTap
    this.fingers.set(e.pointerId, {
      ...p,
      sx: p.x,
      sy: p.y,
      x0: p.x,
      y0: p.y,
      since: this.now,
      down: e.timeStamp,
      kind,
      orbit: e.button > 0 || e.ctrlKey || e.shiftKey || e.metaKey,
      dragging: false,
      again: !this.fingers.size && !!last && e.timeStamp - last.at < DOUBLE && Math.hypot(p.x - last.x, p.y - last.y) < SLOP[kind] * 4,
      sliding: false,
      used: false,
      told: false,
    })
    this.flung = null
    this.hover = kind === 'touch' ? null : { at: null, kind }
    try {
      this.dom.setPointerCapture?.(e.pointerId)
    } catch {
      // The pointer is already gone; its cancel event follows.
    }
    if (this.fingers.size === 2) this.restart()
  }

  private move(e: PointerEvent): void {
    const f = this.fingers.get(e.pointerId)
    const p = this.at(e)
    if (!f) {
      if (e.pointerType !== 'touch') this.hover = { at: p, kind: e.pointerType as Kind }
      return
    }
    if (f.kind === 'mouse' && e.buttons === 0) {
      // Let go where the page could not see it.
      this.up(e, false)
      return
    }
    f.x = p.x
    f.y = p.y
    if (this.fingers.size > 1 || f.dragging || f.sliding || Math.hypot(p.x - f.x0, p.y - f.y0) <= SLOP[f.kind]) return
    if (f.again && f.kind !== 'mouse' && !f.used) {
      f.sliding = f.used = this.acted = true
      f.sx = f.x
      f.sy = f.y
      this.lastTap = null
    } else this.grab(f)
  }

  /** From here on the finger holds the picture. It starts where it is now, not where it went down. */
  private grab(f: Finger): void {
    f.dragging = true
    f.used = true
    f.sx = f.x
    f.sy = f.y
    this.fresh = true
    this.acted = true
  }

  /** Two fingers are down: measure everything from here. */
  private restart(): void {
    this.pair = null
    for (const t of Object.values(this.pairing)) t.reset()
    for (const f of this.fingers.values()) {
      f.dragging = f.sliding = f.again = false
      f.sx = f.x
      f.sy = f.y
    }
    this.acted = true
  }

  private up(e: PointerEvent, clean: boolean): void {
    const f = this.fingers.get(e.pointerId)
    if (!f) return
    this.fingers.delete(e.pointerId)
    const rest = this.fingers.values().next().value
    if (rest) {
      this.part(f, rest, clean ? e.timeStamp : Infinity)
      return
    }
    if (f.dragging && !f.told && clean) this.flung = f
    if (!clean || f.used || e.timeStamp - f.down > TAP || f.orbit) return
    const at = { x: f.x, y: f.y }
    if (f.again) {
      this.lastTap = null
      this.double = at
      this.acted = true
      return
    }
    this.lastTap = { ...at, at: e.timeStamp }
    this.onTap(at, f.kind)
  }

  /** One of two fingers has left. The two seldom leave at once: the other one takes hold again when it moves on. */
  private part(gone: Finger, rest: Finger, when: number): void {
    const still = (f: Finger) => !f.used && when - f.down < TAP && Math.hypot(f.x - f.x0, f.y - f.y0) < SLOP[f.kind]
    if (still(gone) && still(rest)) {
      // A tap of both: away from what lies between them.
      this.wheelAt = { x: (gone.x + rest.x) / 2, y: (gone.y + rest.y) / 2 }
      this.turnWheel(BACK)
    }
    this.pair = null
    rest.used = true
    rest.x0 = rest.x
    rest.y0 = rest.y
    rest.since = this.now
  }

  private pinch(a: Finger, b: Finger): Wishes['pinch'] {
    const dx = b.sx - a.sx
    const dy = b.sy - a.sy
    const next: Pair = { x: (a.sx + b.sx) / 2, y: (a.sy + b.sy) / 2, reach: Math.max(20, Math.hypot(dx, dy)), angle: Math.atan2(dy, dx), a: a.sy, b: b.sy, slid: 0 }
    const last = this.pair ?? next
    const fresh = !this.pair
    this.pair = next
    const twist = next.angle - last.angle
    // Both fingers going the same way up or down; what only one of them does is part of a pinch or a twist.
    const da = next.a - last.a
    const db = next.b - last.b
    const both = da * db > 0 ? Math.sign(da) * Math.min(Math.abs(da), Math.abs(db)) : 0
    next.slid = last.slid + both
    const { pairing } = this
    return {
      from: { x: last.x, y: last.y - last.slid },
      to: { x: next.x, y: next.y - next.slid },
      fresh,
      spread: Math.exp(pairing.spread.pass(Math.log(next.reach / last.reach))),
      twist: pairing.twist.pass(twist - Math.PI * 2 * Math.round(twist / (Math.PI * 2))),
      lift: -pairing.lift.pass(both),
    }
  }

  private roll(e: WheelEvent): void {
    e.preventDefault()
    this.measure()
    this.wheelAt = this.at(e)
    const unit = e.deltaMode === 1 ? 30 : e.deltaMode === 2 ? 400 : 1
    // A trackpad pinch arrives as a wheel with Ctrl, in much smaller steps than those of a wheel while Ctrl is down.
    const pinched = e.ctrlKey && !(e.deltaMode || (Math.abs(e.deltaY) >= 50 && Number.isInteger(e.deltaY)))
    this.turnWheel(e.deltaY * unit * (pinched ? PINCH : WHEEL))
  }

  private turnWheel(amount: number): void {
    this.wheel += Math.max(-0.7, Math.min(0.7, amount))
    if (amount) this.acted = true
  }

  /** Safari reports a trackpad pinch as a gesture of its own. On a touch screen the fingers have told already. */
  private spread(e: Gesture, start: boolean): void {
    e.preventDefault()
    const last = start ? e.scale : this.gesture
    this.gesture = e.scale
    if (this.fingers.size || start) return
    this.measure()
    this.wheelAt = this.at(e)
    this.turnWheel(-Math.log(e.scale / last))
  }

  private press(e: KeyboardEvent): void {
    this.shift = e.shiftKey
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || !MOVES[e.code]) return
    const target = e.target as Element | null
    if (target?.closest?.(TYPING)) return
    this.keys.add(e.code)
    e.preventDefault()
  }

  private lift(e: KeyboardEvent): void {
    this.shift = e.shiftKey
    this.keys.delete(e.code)
    // While Cmd is down, macOS never tells of the other keys going up.
    if (e.key === 'Meta') this.keys.clear()
  }

  private held(): Wishes['keys'] {
    const out = { right: 0, ahead: 0, rise: 0, turn: 0, fast: this.shift, any: this.keys.size > 0 }
    for (const code of this.keys) {
      const [axis, way] = MOVES[code]!
      out[axis] = Math.max(-1, Math.min(1, out[axis] + way))
    }
    return out
  }
}
