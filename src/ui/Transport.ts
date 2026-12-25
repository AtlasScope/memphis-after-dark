/** The strip along the bottom edge: play, clock, speed, the ways into the desk, and the tape. */
import { localParts } from '../core/time'
import { h, setAttr, setText } from './dom'
import type { PanelId } from './Dock'
import { clockFace, dayText, longDate, shiftSpeed, shortDate, speedLong, speedShort, timeText } from './format'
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
  private clockKey: HTMLButtonElement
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
  /** Seconds since the clock was last given its name. */
  private named = 0
  /** Too narrow for a weekday beside a year, and for a speed beside the clock. */
  private narrow = matchMedia('(max-width: 480px)')
  private slim = matchMedia('(max-width: 374px)')

  constructor(
    private host: Host,
    private act: TransportActions,
  ) {
    const { clock } = host.session
    this.thisYear = localParts(host.session.now).year
    this.tape = new Tape(host)
    this.play = h('button', { class: 'key icon-key play', onclick: () => this.toggle() }, this.playIcon)
    this.clockKey = h(
      'button',
      { class: 'clock', 'aria-haspopup': 'dialog', 'aria-expanded': 'false', title: 'Date and time (T)', onclick: () => act.open('time', this.clockKey) },
      h('span', { class: 'clock-time' }, this.time, this.half),
      this.date,
    )
    this.ways.set('time', this.clockKey)
    this.slower = h(
      'button',
      { class: 'key icon-key', 'aria-label': 'Slower or backwards', title: 'Slower or backwards (J)', onclick: () => clock.run(shiftSpeed(clock.rate, -1)) },
      icon('back'),
    )
    this.faster = h('button', { class: 'key icon-key', 'aria-label': 'Faster', title: 'Faster (L)', onclick: () => clock.run(shiftSpeed(clock.rate, 1)) }, icon('forth'))
    this.speed = h(
      'button',
      { class: 'key speed-name', onclick: () => (this.led || clock.rate !== 1 ? clock.run(1) : act.open('time', this.speed)) },
      this.speedText,
    )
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
          this.clockKey,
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
    // At real time there is nothing to go back to: then the key leads to all the speeds there are.
    const back = this.led || clock.rate !== 1
    setText(this.speedText, this.led ? 'Film time' : speedShort(clock.rate))
    setAttr(this.speed, 'aria-label', back ? `Speed: ${this.led ? 'the film sets it' : speedLong(clock.rate)}. Back to real time` : 'Real time. Choose another speed')
    setAttr(this.speed, 'title', back ? 'Back to real time' : 'Choose another speed (T)')
    setAttr(this.speed, 'aria-haspopup', back ? null : 'dialog')
    this.speed.classList.toggle('plain', this.led || clock.rate === 1)
    this.name()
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

  /** What the clock says, for whoever comes across it with a screen reader. */
  private name(): void {
    const { ms, rate } = this.host.session.clock
    this.named = 0
    setAttr(this.clockKey, 'aria-label', `${timeText(ms)}, ${longDate(ms)}${this.slim.matches && rate !== 1 ? `, ${speedLong(rate)}` : ''}. Date and time`)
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
    const fast = this.slim.matches && !this.led && clock.rate !== 1
    const { year } = localParts(ms)
    setText(this.date, fast ? speedShort(clock.rate) : this.narrow.matches && year !== this.thisYear ? `${dayText(ms)}, ${year}` : shortDate(ms, this.thisYear))
    this.date.classList.toggle('fast', fast)
    this.named += dt
    if (this.named > 5) this.name()
  }
}

/** Whether the camera is still about where it was left: it glides on a little after the film lets go. */
function nearby(a: Readonly<CameraPose>, b: Readonly<CameraPose>): boolean {
  return Math.hypot(a.east - b.east, a.north - b.north, a.up - b.up) < 60 && Math.cos(a.yaw - b.yaw) > 0.93
}
