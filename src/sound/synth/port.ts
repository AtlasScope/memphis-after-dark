/** Heavy industry: a refinery from its fence, the flame of a flare, an arc furnace, and grain or gravel that runs into a barge. */
import { Biquad, TAU, addTones, bands, between, betweenLog, breathe, gauss, levelled, loopSize, noiseLoop, rng, spread, wander, type Clip } from './core'

/** Burners under every heater, pumps, fans over the coolers, a little steam: none of it ever stops, and none of it stands out. */
export function refinery(rate: number): Clip {
  const n = loopSize(9, rate)
  const x = noiseLoop(n, rate, 271, bands([
    [31, -9],
    [63, -2],
    [125, 0],
    [250, -3],
    [500, -7],
    [1000, -11],
    [2000, -17],
    [4000, -25],
    [7500, -37],
  ]))
  // Motors turn a little slower than the grid; the vanes of their pumps give the higher notes.
  addTones(x, rate, 272, [
    [59.3, -19],
    [118.4, -21],
    [148.6, -20],
    [296.4, -20],
    [355.2, -24],
    [592, -28],
    [1184, -36],
    [2370, -41],
  ])
  x.forEach((c, i) => breathe(c, wander(n, rate, 273 + i, 0.1, 0.7), 1))
  return levelled(rate, x)
}

/** A flame at the end of a tall pipe. It tears itself to pieces all the time and draws in the air for the next one. */
export function flare(rate: number): Clip {
  const n = loopSize(9, rate)
  const x = noiseLoop(n, rate, 281, bands([
    [25, -10],
    [50, -3],
    [100, 0],
    [200, -1],
    [400, -4],
    [800, -8],
    [1600, -12],
    [3200, -15],
    [6300, -21],
    [8000, -27],
  ]))
  // It is one flame, so both sides flutter together.
  for (const c of x) breathe(breathe(c, wander(n, rate, 283, 2.2, 8), 2.4), wander(n, rate, 284, 0.15, 1), 1.5)
  return levelled(rate, x)
}

/**
 * The arc furnace of a steel mill through the walls of its hall. The current dies and strikes again 120 times a second under
 * each of three electrodes, a little late and never twice alike because the scrap below them moves: a hum torn to a roar.
 */
export function arc(rate: number): Clip {
  const n = loopSize(9, rate)
  const beats = Math.round((120 * n) / rate)
  const r = rng(291)
  const dry = new Float32Array(n)
  const crack = Biquad.band(rate, 1500, 0.5)
  // Three equal arcs would cancel their hum and leave a clean note at 360 hertz. Over scrap they are never equal.
  for (const [phase, share] of [1, 0.55, 0.3].entries()) {
    const slow = wander(n, rate, 292 + phase, 0.4, 3)
    const quick = wander(n, rate, 295 + phase, 6, 34)
    const late = Array.from({ length: beats }, () => 0.085 * gauss(r))
    const strike = (k: number): number => ((k + phase / 3 + late[k % beats]!) * n) / beats
    for (let k = 0; k < beats; k++) {
      const [from, to] = [strike(k), strike(k + 1)]
      // Now and then an arc goes out for a moment.
      const strength = share * (r() < 0.07 ? 0.15 : between(r, 0.6, 1.25))
      for (let i = Math.ceil(from); i < to; i++) {
        const j = ((i % n) + n) % n
        const u = (i - from) / (to - from)
        dry[j]! += strength * Math.exp(0.3 * slow[j]! + 0.34 * quick[j]!) * (Math.cos(Math.PI * u) + 0.9 * crack.step(gauss(r)) * Math.sin(Math.PI * u))
      }
    }
  }
  // The steel of the hall lets the low part out, and the echo inside goes round.
  const walls = [Biquad.low(rate, 480, 0.7), Biquad.high(rate, 70, 0.7)]
  for (const f of walls) f.runLoop(dry)
  const ways = Array.from({ length: 14 }, () => [betweenLog(r, 0.004, 0.32), between(r, -0.8, 0.8)] as const)
  const x = [new Float32Array(n), new Float32Array(n)]
  spread(x, dry, 0, 1, 0)
  for (const [late, pan] of ways) spread(x, dry, late * rate, 0.55 * Math.exp(-late / 0.16), pan)
  return levelled(rate, x)
}

/** Corn or gravel that runs down a spout and falls on what lies there already: a hiss of thousands, and a few that one could count. */
export function pour(rate: number): Clip {
  const n = loopSize(5.5, rate)
  const x = noiseLoop(n, rate, 301, bands([
    [80, -20],
    [160, -13],
    [315, -8],
    [630, -3],
    [1250, 0],
    [2500, 0],
    [5000, -4],
    [10000, -13],
  ]))
  const r = rng(302)
  let power = 0
  for (const v of x[0]) power += v * v
  const loud = Math.sqrt(power / n)
  for (let k = 0; k < 900; k++) {
    const hz = betweenLog(r, 900, 5200)
    const lasts = betweenLog(r, 0.0012, 0.005)
    const grain = new Float32Array(Math.round(lasts * 6 * rate))
    for (let i = 0; i < grain.length; i++) grain[i] = Math.sin((TAU * hz * i) / rate) * Math.exp(-i / (lasts * rate))
    spread(x, grain, r() * n, loud * betweenLog(r, 0.6, 4), between(r, -0.7, 0.7))
  }
  x.forEach((c, i) => breathe(c, wander(n, rate, 303 + i, 0.4, 5), 1.2))
  return levelled(rate, x)
}
