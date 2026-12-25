/** The river gauge: a painted staff like the ones bolted to bridge piers, with the river standing against it. */
import { RECORD_HIGH, RECORD_LOW } from '../city/levers'
import { RIVER_MARKS, riverEffect, type RiverMark } from '../city/scenarios'
import { h, s, setText } from './dom'
import { feet, figure } from './format'
import type { Host } from './host'
import { Slider } from './Slider'
import { spread } from './controls'

/** In gauge units: a pixel, or more where the page is set in larger type. */
const HEIGHT = 320
const SPAN = RECORD_HIGH - RECORD_LOW
const y = (ft: number) => HEIGHT * (1 - (ft - RECORD_LOW) / SPAN)
const units = (n: number) => `calc(${n.toFixed(1)} * var(--gauge-unit))`

export class Gauge {
  readonly root: HTMLElement
  private slider: Slider
  private value = h('b')
  private basis = h('span', { class: 'quiet' })
  private effect = h('p', { class: 'gauge-effect' })
  private back = h('button', { class: 'link', onclick: () => this.host.session.setLever('stage', undefined) }, 'Back to the level of the day')

  constructor(private host: Host) {
    this.slider = new Slider({
      label: 'River stage at Memphis',
      min: RECORD_LOW,
      max: RECORD_HIGH,
      step: 0.5,
      page: 5,
      value: 0,
      vertical: true,
      class: 'gauge-staff',
      text: (v) => `${feet(v)}. ${riverEffect(v) ?? ''}`,
      snap: (v) => RIVER_MARKS.find((m) => m.date && Math.abs(m.ft - v) < 0.35)?.ft ?? v,
      onInput: (v) => host.session.setLever('stage', v),
      reset: () => host.session.setLever('stage', undefined),
    })
    this.slider.root.style.height = units(HEIGHT)
    const ticks: Node[] = []
    for (let ft = -10; ft <= 48; ft += 2) ticks.push(h('i', { class: ft % 10 === 0 ? 'ten' : '', style: `top:${units(y(ft))}` }, ft % 10 === 0 ? h('b', {}, figure(ft)) : null))
    this.slider.root.append(
      h('div', { class: 'gauge-paint', 'aria-hidden': 'true' }, ...ticks),
      h('i', { class: 'gauge-water', 'aria-hidden': 'true' }),
      h('i', { class: 'gauge-line', 'aria-hidden': 'true' }),
    )
    const dated = RIVER_MARKS.filter((m): m is RiverMark & { date: readonly [number, number, number] } => !!m.date)
    // The room one mark takes: a line of text, or a fingertip.
    const room = matchMedia('(pointer: coarse)').matches ? 44 : 24
    const at = spread(
      dated.map((m) => y(m.ft)),
      room,
      9,
      HEIGHT - 9,
    )
    const leads = dated.map((m, i) => `M0 ${y(m.ft).toFixed(1)}h1.5L8 ${at[i]!.toFixed(1)}h2`).join('')
    const marks = h(
      'div',
      { class: 'gauge-marks', style: `height:${units(HEIGHT)};--room:${units(room)}` },
      s('svg', { class: 'gauge-leads', viewBox: `0 0 10 ${HEIGHT}`, preserveAspectRatio: 'none', 'aria-hidden': 'true' }, s('path', { d: leads })),
      ...dated.map((m, i) =>
        h(
          'button',
          {
            class: 'gauge-mark',
            style: `top:${units(at[i]!)}`,
            onclick: () => host.session.setLever('stage', m.ft),
          },
          h('b', {}, figure(m.ft, 2), h('span', { class: 'sr' }, ' ft, ')),
          h('span', {}, m.label.replace(/^(Crest|Low) of \d+$/u, '$1'), ' ', h('small', {}, String(m.date[0]))),
        ),
      ),
    )
    this.root = h('div', { class: 'gauge' }, this.slider.root, h('div', { class: 'gauge-side' }, h('p', { class: 'gauge-value' }, this.value, this.basis), marks))
    this.root.append(this.effect, this.back)
  }

  refresh(): void {
    const { session } = this.host
    const note = session.stageNote()
    if (!this.slider.held) this.slider.show(note.ft)
    // Read off a gauge to the hundredth, or only set by hand.
    setText(this.value, feet(note.ft, note.basis === 'simulated' ? 1 : 2))
    setText(this.basis, note.text)
    setText(this.effect, riverEffect(note.ft) ?? (note.ft < 0 ? 'Below zero on the gauge: sandbars come out along both banks.' : 'Inside its banks.'))
    this.back.hidden = session.byHand.stage === undefined
  }
}
