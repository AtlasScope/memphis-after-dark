/** Movements that start and end without a jerk. All are solved exactly, so any frame rate gives the same path. */

/** A value pulled to a target as fast as it can go without swinging past it. */
export class Spring {
  constructor(
    public value = 0,
    public speed = 0,
  ) {}

  /** `rate` is per second: about 5 / rate seconds to arrive. */
  step(target: number, rate: number, dt: number): number {
    const gap = this.value - target
    const pull = this.speed + rate * gap
    const fade = Math.exp(-rate * dt)
    this.value = target + (gap + pull * dt) * fade
    this.speed = (this.speed - rate * pull * dt) * fade
    return this.value
  }

  set(value: number, speed = 0): void {
    this.value = value
    this.speed = speed
  }
}

/** A spring pulled along by another one: when the target leaps, not even the force on it does. */
export class Tow {
  private rope: Spring
  private load: Spring

  constructor(value = 0, speed = 0) {
    this.rope = new Spring(value, speed)
    this.load = new Spring(value, speed)
  }

  get value(): number {
    return this.load.value
  }

  get speed(): number {
    return this.load.speed
  }

  step(target: number, rate: number, dt: number): number {
    return this.load.step(this.rope.step(target, rate, dt), rate, dt)
  }

  set(value: number): void {
    this.rope.set(value)
    this.load.set(value)
  }

  /** Moves both ends at once, as a hand does that takes hold of the load. */
  shift(by: number): void {
    this.rope.value += by
    this.load.value += by
  }
}

/** A speed steered to a wanted speed, which may be zero: how a thing of some weight gathers way and coasts. */
export class Drive {
  speed = 0
  private pull = 0

  /** Returns the distance covered in `dt`. */
  step(want: number, rate: number, dt: number): number {
    const gap = this.speed - want
    const pull = this.pull + rate * gap
    const fade = Math.exp(-rate * dt)
    this.speed = want + (gap + pull * dt) * fade
    this.pull = (this.pull - rate * pull * dt) * fade
    return want * dt + (gap * (1 - fade)) / rate + (pull * (1 - fade * (1 + rate * dt))) / (rate * rate)
  }

  /** Takes over a speed that is already there. */
  set(speed: number): void {
    this.speed = speed
    this.pull = 0
  }
}

/** A step towards `to` that covers at most a share of what is left up to a limit: nothing runs into it at full speed. */
export function brake(from: number, to: number, low: number, high: number, rate: number, dt: number): number {
  const share = 1 - Math.exp(-rate * dt)
  return to > from ? Math.min(to, from + Math.max(0, high - from) * share) : Math.max(to, from - Math.max(0, from - low) * share)
}

/** Slow in, slow out, with no jump in speed or acceleration at either end. */
export function swing(t: number): number {
  const x = t < 0 ? 0 : t > 1 ? 1 : t
  return x * x * x * (10 + x * (6 * x - 15))
}
