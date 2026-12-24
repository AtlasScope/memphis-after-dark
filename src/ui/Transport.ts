/** The strip along the bottom edge: play, clock, speed, the ways into the desk, and the tape. */
import { h, setAttr, setText } from './dom'
import type { PanelId } from './Dock'
import { clockFace, shiftSpeed, shortDate, speedLong, speedShort } from './format'
import type { Host } from './host'
import { icon, setIcon, type IconName } from './icons'
import type { CameraPose } from '../view/types'
import { Tape } from './Tape'

export interface TransportActions {
  open(id: PanelId, from: HTMLElement): void
  film(): void
  sound(): void
  about(): void
}

export class Transport {
  readonly root: HTMLElement
  readonly tape: Tape
  private play: HTMLButtonElement
  private playIcon = icon('pause')
  private time = h('b')
  private half = h('small')
  private date = h('span', { class: 'clock-date' })
  private speed: HTMLButtonElement
  private speedText = h('span')
  private film: HTMLButtonElement
  private sound: HTMLButtonElement
  private soundIcon = icon('soundOff')
  private ways = new Map<PanelId, HTMLButtonElement>()
  private slower: HTMLButtonElement
  private faster: HTMLButtonElement
  private thisYear: number
  /** Where the camera was when the film was paused. */
  private leftAt: CameraPose | null = null
  /** The film has the clock. */
  private led = false
  private reel = -1

  constructor(
    private host: Host,
    private act: TransportActions,
  ) {
    const { clock } = host.session
    this.thisYear = new Date(host.session.now).getFullYear()
    this.tape = new Tape(host)
    this.play = h('button', { class: 'key icon-key play', onclick: () => this.toggle() }, this.playIcon)
    const clockKey = h(
      'button',
      { class: 'clock', 'aria-haspopup': 'dialog', title: 'Date and time (T)', onclick: () => act.open('time', clockKey) },
      h('span', { class: 'clock-time' }, this.time, this.half),
      this.date,
    )
    this.ways.set('time', clockKey)
    this.slower = h(
      'button',
      { class: 'key icon-key', 'aria-label': 'Slower or backwards', title: 'Slower or backwards (J)', onclick: () => clock.run(shiftSpeed(clock.rate, -1)) },
      icon('back'),
    )
    this.faster = h('button', { class: 'key icon-key', 'aria-label': 'Faster', title: 'Faster (L)', onclick: () => clock.run(shiftSpeed(clock.rate, 1)) }, icon('forth'))
    this.speed = h('button', { class: 'key speed-name', title: 'Back to real time', onclick: () => clock.run(1) }, this.speedText)
    this.film = h('button', { class: 'key lamp film', 'aria-pressed': 'false', title: 'Film (O)', onclick: () => act.film() }, 'Film')
    this.sound = h('button', { class: 'key icon-key', 'aria-pressed': 'false', onclick: () => act.sound() }, this.soundIcon)
    const way = (id: PanelId, text: string, key: string, only?: string) => {
      const b = h(
        'button',
        { class: `key lamp ${only ?? ''}`, 'aria-haspopup': 'dialog', 'aria-expanded': 'false', title: key ? `${text} (${key})` : text, onclick: () => act.open(id, b) },
        text,
      )
      this.ways.set(id, b)
      return b
    }
    const glyph = (id: PanelId, name: IconName, text: string) => {
      const b = h(
        'button',
        { class: 'key icon-key wide-only', 'aria-label': text, 'aria-haspopup': 'dialog', 'aria-expanded': 'false', title: text, onclick: () => act.open(id, b) },
        icon(name),
      )
      this.ways.set(id, b)
      return b
    }
    this.sound.classList.add('wide-only')
    this.film.classList.add('wide-only')
    this.root = h(
      'footer',
      { class: 'transport' },
      h(
        'div',
        { class: 'transport-row' },
        h(
          'div',
          { class: 'transport-left', role: 'group', 'aria-label': 'Transport' },
          this.play,
          clockKey,
          h('div', { class: 'speed', role: 'group', 'aria-label': 'Speed' }, this.slower, this.speed, this.faster),
        ),
        h(
          'div',
          { class: 'transport-right', role: 'group', 'aria-label': 'Desk' },
          this.film,
          way('desk', 'Desk', 'B'),
          way('scenarios', 'Scenarios', 'V', 'wide-only'),
          way('places', 'Places', 'P'),
          h('i', { class: 'rule wide-only', 'aria-hidden': 'true' }),
          this.sound,
          glyph('share', 'share', 'Keep this moment'),
          h('button', { class: 'key icon-key wide-only', 'aria-label': 'About this city', title: 'About this city (?)', onclick: () => act.about() }, icon('about')),
          (() => {
            const b = h(
              'button',
              { class: 'key icon-key narrow-only', 'aria-label': 'More', 'aria-haspopup': 'dialog', 'aria-expanded': 'false', onclick: () => act.open('more', b) },
              icon('more'),
            )
            this.ways.set('more', b)
            return b
          })(),
        ),
      ),
      this.tape.root,
    )
  }

  /** Playing on from where the film was paused picks the film up again. */
  toggle(): void {
    const { clock, rig } = this.host.session
    if (clock.playing) this.pause()
    else if (this.leftAt && nearby(rig.pose, this.leftAt)) this.act.film()
    else clock.play()
  }

  /** Stops the clock, and the film with it. */
  pause(): void {
    const { clock, rig } = this.host.session
    this.leftAt = rig.mode === 'flight' ? { ...rig.pose } : null
    if (this.leftAt) rig.release()
    clock.pause()
  }

  way(id: PanelId): HTMLElement | undefined {
    return this.ways.get(id)
  }

  /** Which panel is open. */
  mark(open: PanelId | null): void {
    for (const [id, b] of this.ways) setAttr(b, 'aria-expanded', String(id === open))
  }

  /** Buttons, after a jump or a change of speed. */
  sync(): void {
    const { session, sound } = this.host
    const { clock, rig } = session
    setIcon(this.playIcon, clock.playing ? 'pause' : 'play')
    setAttr(this.play, 'aria-label', clock.playing ? 'Pause' : 'Play')
    setAttr(this.play, 'title', clock.playing ? 'Pause (Space)' : 'Play (Space)')
    this.led = !!rig.conducting
    setText(this.speedText, this.led ? 'Film time' : speedShort(clock.rate))
    setAttr(this.speed, 'aria-label', `Speed: ${this.led ? 'the film sets it' : speedLong(clock.rate)}. Back to real time`)
    this.speed.classList.toggle('plain', this.led || clock.rate === 1)
    this.slower.disabled = clock.rate <= -600
    this.faster.disabled = clock.rate >= 3600
    const filming = rig.mode === 'flight'
    setAttr(this.film, 'aria-pressed', String(filming))
    setText(this.film, !filming && rig.flight.resumable ? 'Resume film' : 'Film')
    setIcon(this.soundIcon, sound.on ? 'soundOn' : 'soundOff')
    setAttr(this.sound, 'aria-pressed', String(sound.on))
    setAttr(this.sound, 'aria-label', 'Sound')
    setAttr(this.sound, 'title', sound.on ? 'Sound is on (M)' : 'Sound is off (M)')
  }

  /** The running clock. */
  frame(dt: number, awake: boolean): void {
    this.tape.frame(dt, awake)
    if (!awake) return
    const { clock, rig } = this.host.session
    if (this.led !== !!rig.conducting) this.sync()
    const reel = Math.round(rig.flight.progress * 200) / 200
    if (reel !== this.reel) {
      this.reel = reel
      this.film.style.setProperty('--reel', `${reel * 100}%`)
    }
    const { ms } = clock
    const c = clockFace(ms)
    setText(this.time, c.time)
    setText(this.half, c.half)
    setText(this.date, shortDate(ms, this.thisYear))
  }
}

/** Whether the camera is still about where it was left: it glides on a little after the film lets go. */
function nearby(a: Readonly<CameraPose>, b: Readonly<CameraPose>): boolean {
  return Math.hypot(a.east - b.east, a.north - b.north, a.up - b.up) < 60 && Math.cos(a.yaw - b.yaw) > 0.93
}
