/** Puts the desk on the page and keeps it in step with the visit. */
import { DISCOVERIES } from '../city/discoveries'
import type { Place } from '../city/places'
import { CHANNELS, type ChannelId } from '../city/types'
import { nextMark } from '../app/moments'
import { recall, remember } from '../app/prefs'
import type { Touchpoint } from '../view/types'
import type { Followable } from '../world/World'
import { About } from './About'
import { Announcer } from './announce'
import { Caption } from './Caption'
import { Desk } from './Desk'
import { Dock, type PanelId } from './Dock'
import { h, setText, throttle } from './dom'
import { Finds } from './Finds'
import { momentText, shiftSpeed, speedLong } from './format'
import type { Host } from './host'
import { Hover } from './Hover'
import { Idle } from './idle'
import { listen } from './keys'
import { More } from './More'
import { PickLabel } from './PickLabel'
import { Places } from './Places'
import { Scenarios } from './Scenarios'
import { Share } from './Share'
import { Slate } from './Slate'
import { Time } from './Time'
import { Transport } from './Transport'

/** Keys and gestures of the camera, as told in the About sheet. */
export type CameraHelp = readonly (readonly [string, string])[]

export class UI {
  readonly root = h('div', { id: 'ui', class: 'ui' })
  readonly idle: Idle
  readonly dock: Dock
  readonly transport: Transport
  readonly label: PickLabel
  readonly caption: Caption
  private hovering: Hover
  private say = new Announcer()
  private slate: Slate
  private about: About
  private finds: Finds
  private desk: Desk
  private scenarios: Scenarios
  private places: Places
  private share: Share
  private more: More
  private note = h('p', { class: 'note', 'aria-hidden': 'true' })
  private wait = h('div', { class: 'sr', role: 'progressbar', 'aria-label': 'Loading the city', 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': 0 })
  private noteTimer = 0
  private slow = 0
  private second = 0
  private shade = -1

  constructor(
    private host: Host,
    help: CameraHelp,
  ) {
    const { session } = host
    this.finds = new Finds(host)
    this.slate = new Slate(host)
    this.caption = new Caption(host)
    this.label = new PickLabel(host)
    this.hovering = new Hover(host)
    this.about = new About(host, help)
    this.desk = new Desk(host)
    this.scenarios = new Scenarios(host)
    this.places = new Places(host, this.finds)
    this.share = new Share(host)
    this.more = new More(host, {
      scenarios: () => this.dock.show('scenarios'),
      film: () => this.film(),
      sound: () => void this.sound(),
      share: () => this.dock.show('share'),
      about: () => this.showAbout(),
    })
    this.dock = new Dock([this.desk, this.scenarios, this.places, new Time(host), this.share, this.more])
    this.transport = new Transport(host, { open: (id, from) => this.dock.toggle(id, from), film: () => this.film(), sound: () => void this.sound(), about: () => this.showAbout() })
    this.root.append(
      this.hovering.root,
      this.label.root,
      this.slate.root,
      this.caption.root,
      this.transport.root,
      this.dock.root,
      this.note,
      this.say.root,
      this.about.root,
      this.wait,
    )
    this.root.classList.add('loading')
    this.slate.credit(true)
    document.body.append(this.root)

    this.idle = new Idle(this.root, (awake) => {
      this.root.classList.toggle('asleep', !awake)
      // The mouse pointer leaves with the controls, as it does in a cinema.
      document.documentElement.classList.toggle('still', !awake)
      if (!awake) this.hovering.clear()
    })
    this.transport.tape.onHold = (held) => {
      this.idle.hold('tape', held)
      this.root.classList.toggle('scrubbing', held)
    }
    this.dock.onChange = (open) => {
      this.transport.mark(open)
      this.root.classList.toggle('docked', !!open)
      this.idle.hold('dock', !!open)
    }
    this.about.onClose = () => this.idle.hold('about', false)
    this.places.onPlace = (p) => this.goTo(p)
    this.places.onStand = (p) => this.standAt(p)
    this.places.onFollow = (f) => this.follow(f)
    this.scenarios.onOpen = () => {
      this.caption.clear()
      this.dock.makeRoom()
    }
    this.desk.onShow = (e) => {
      if (!e.view) return
      session.rig.follow(null)
      this.caption.clear()
      void session.travel(e.view)
      this.dock.makeRoom()
    }
    this.desk.toggleSound = () => void this.sound()
    this.share.onNote = (text) => this.tell(text)
    this.caption.onStand = (p) => this.standAt(p)
    this.caption.onList = () => {
      this.places.show('found')
      this.dock.show('places')
    }
    this.label.onFollow = (f) => this.follow(f)
    this.label.onStand = (e, n, facing) => this.stand(e, n, facing)
    this.label.onNamed = (text) => this.say.say(text)
    this.finds.onFind = (d) => {
      this.caption.find(d, `${this.finds.found.size} of ${DISCOVERIES.length} found`)
      this.idle.wake(9000)
      this.say.say(`Found: ${d.title}. ${d.text}`)
    }
    session.rig.onMode((mode) => {
      if (mode !== 'follow') this.caption.clear('ride')
      if (mode === 'flight') this.caption.clear()
      this.transport.sync()
      this.more.sync()
    })
    const sync = throttle(() => this.sync(), 60)
    session.onChange(sync)
    session.city.onChange(sync)
    session.clock.onChange(sync)
    session.onChange(
      throttle(() => {
        if (session.scenario.id !== this.saidScenario) {
          this.saidScenario = session.scenario.id
          this.say.say(`${session.scenario.title}. ${momentText(session.clock.ms)}`)
        }
      }, 400),
    )
    this.saidScenario = session.scenario.id
    this.keys()
    this.sync()
  }

  private saidScenario = ''

  /** A short written note that leaves by itself, also spoken. */
  tell(text: string, seconds = 5): void {
    setText(this.note, text)
    this.note.classList.add('on')
    this.say.say(text)
    window.clearTimeout(this.noteTimer)
    this.noteTimer = window.setTimeout(() => this.note.classList.remove('on'), seconds * 1000)
  }

  /** Until the city is there, the hairline of the tape fills from noon to noon. */
  loading(share: number): void {
    this.root.style.setProperty('--loaded', share.toFixed(3))
    this.wait.setAttribute('aria-valuenow', String(Math.round(share * 100)))
  }

  /** The first seconds: name, place and hour, then nothing but the picture. `shared` when a link chose the moment. */
  opening(film: boolean, shared = false): void {
    this.loading(1)
    this.wait.remove()
    this.root.classList.remove('loading')
    this.slate.credit(true)
    this.idle.wake(7000)
    window.setTimeout(() => this.slate.credit(false), 7600)
    const first = !recall('met')
    remember('met', '1')
    const touch = matchMedia('(pointer: coarse)').matches
    window.setTimeout(() => {
      // Whoever asked for less motion starts from a still picture, with the film as an offer.
      if (!film && !shared && this.host.calm) {
        this.offer(touch ? 'Drag to move, pinch to come closer.' : 'Drag to move, scroll to come closer.', 'Play the film', () => this.film())
        return
      }
      if (!first || (film && this.host.session.rig.mode !== 'flight')) return
      this.caption.hint(
        film
          ? touch
            ? 'Drag anywhere to take the camera.'
            : 'Drag or scroll to take the camera.'
          : touch
            ? 'Drag to move, pinch to come closer. The film is under More.'
            : 'Drag to move, scroll to come closer. Press O for the film.',
        8,
      )
    }, 5200)
  }

  goTo(p: Place): void {
    this.host.session.rig.follow(null)
    this.caption.place(p)
    this.dock.makeRoom()
    this.label.close()
    void this.host.session.travel(p.view).then((arrived) => arrived && this.say.say(`${p.name}. ${p.line}`))
  }

  follow(f: Followable): void {
    this.host.session.rig.follow(f)
    this.caption.ride(f)
    this.dock.makeRoom()
    this.label.close()
    this.say.say(`Following ${f.title}. ${f.detail}`)
  }

  /** On foot at a place, looking at what one came for. */
  private standAt(p: Place): void {
    if (!p.stand) return
    const [e, n] = p.stand
    const [a, b] = p.view.to
    this.stand(e, n, Math.hypot(a - e, b - n) > 12 ? [a, b] : undefined)
  }

  stand(east: number, north: number, facing?: readonly [east: number, north: number]): void {
    this.host.session.rig.stand(east, north, facing)
    this.caption.stand()
    this.dock.makeRoom()
    this.label.close()
  }

  film(): void {
    const { rig } = this.host.session
    if (rig.mode === 'flight') {
      rig.release()
      this.say.say('Film stopped. The camera is yours')
    } else {
      this.dock.close()
      this.caption.clear()
      this.label.close()
      // It runs on whatever evening is on the desk: over the flood of 2011 as well as tonight.
      rig.startFlight()
      this.say.say('Film running. Move the camera to stop it')
    }
    this.transport.sync()
    this.more.sync()
  }

  async sound(): Promise<void> {
    const { sound } = this.host
    try {
      if (sound.on) sound.stop()
      else await sound.start()
      this.say.say(sound.on ? 'Sound on' : 'Sound off')
    } catch (e) {
      console.error('sound', e)
      this.tell('Sound could not start in this browser.')
    }
    this.sync()
  }

  showAbout(): void {
    this.idle.hold('about', true)
    this.about.show()
  }

  /** A tap on the picture that was not a drag. */
  tap(t: Touchpoint): void {
    const touch = t.pointerType !== 'mouse'
    // A tap that only brings the desk back, or falls into the film, names things but offers no ground to stand on.
    const passing = this.host.session.rig.mode === 'flight' || (touch && performance.now() - this.idle.woke < 700)
    this.hovering.clear()
    this.label.tap(t.ray, touch, !passing)
  }

  /** The mouse moves over the picture, or has left it. */
  hover(t: Touchpoint | null): void {
    this.hovering.move(this.label.open ? null : t)
  }

  /** A suggestion with one button that does it. */
  offer(text: string, label: string, run: () => void): void {
    this.caption.offer(text, label, run)
    this.idle.wake(12000)
    this.say.say(text)
  }

  /** How much of the page an open panel hides, in CSS pixels from the right and from below. */
  cover(): { right: number; bottom: number } {
    return this.dock.cover(this.transport.root)
  }

  private keys(): void {
    const { session } = this.host
    const { clock, city } = session
    const speed = (by: 1 | -1) => {
      if (!clock.playing) clock.play()
      else clock.run(shiftSpeed(clock.rate, by))
      this.say.say(speedLong(clock.rate))
    }
    const jump = (by: 1 | -1) => {
      const m = nextMark(clock.ms, by, (ms) => session.marks(ms))
      if (!m) return
      this.transport.tape.wind(m.ms)
      this.say.say(`${m.label}. ${momentText(m.ms)}`)
      this.tell(m.label, 4)
    }
    const panel = (id: PanelId) => () => this.dock.toggle(id, this.transport.way(id))
    const solo = (id: ChannelId) => () => city.setSolo(city.solo === id ? null : id)
    listen(
      {
        ' ': () => this.transport.toggle(),
        j: () => speed(-1),
        k: () => this.transport.pause(),
        l: () => speed(1),
        '[': () => jump(-1),
        ']': () => jump(1),
        ',': () => session.goTo(clock.ms - 300000),
        '.': () => session.goTo(clock.ms + 300000),
        b: panel('desk'),
        v: panel('scenarios'),
        p: panel('places'),
        t: panel('time'),
        o: () => this.film(),
        m: () => void this.sound(),
        c: () => void this.share.copy(),
        h: () => this.root.classList.toggle('hidden'),
        '?': () => this.showAbout(),
        '0': () => city.setSolo(null),
        ...Object.fromEntries(CHANNELS.map((id, i) => [String(i + 1), solo(id)])),
        escape: () => {
          if (this.label.open) this.label.close()
          else if (this.dock.open) this.dock.close()
          else if (session.rig.following) session.rig.follow(null)
          else this.caption.clear()
        },
      },
      () => !this.about.root.open,
    )
  }

  /** After a lever, a jump or a click: everything that shows state. */
  sync(): void {
    this.transport.sync()
    this.slate.refresh()
    this.desk.sync()
    this.scenarios.sync()
    this.more.sync()
    const open = this.dock.open
    open?.refresh?.()
    this.root.classList.toggle('soloing', !!this.host.session.city.solo)
  }

  /** Every frame, with real seconds since the last. */
  frame(dt: number): void {
    const awake = this.idle.awake
    this.transport.frame(dt, awake)
    if (this.label.open) this.label.frame(this.cover())
    this.slow += dt
    this.second += dt
    const open = this.dock.open
    if (awake) open?.frame?.(dt)
    if (this.slow > 0.24) {
      this.slow = 0
      if (awake) {
        this.slate.refresh()
        open?.refresh?.()
      }
      this.caption.refresh()
      this.hovering.refresh()
      this.dim()
    }
    if (this.second > 0.5) {
      this.second = 0
      if (!this.caption.busy && !this.slate.crediting) this.finds.look(performance.now())
    }
  }

  /** Lettering needs a darker ground over a bright river than over the night. */
  private dim(): void {
    const v = Math.round(this.host.darkness() * 20) / 20
    if (v === this.shade) return
    this.shade = v
    this.root.style.setProperty('--night', String(v))
  }
}
