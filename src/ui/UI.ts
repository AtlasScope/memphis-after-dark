/** Puts the desk on the page and keeps it in step with the visit. */
import type { Moment } from '../city/calendar'
import { PLACES, type Place } from '../city/places'
import type { Scenario } from '../city/scenarios'
import { CHANNELS, type ChannelId } from '../city/types'
import { nextMark } from '../app/moments'
import { recall, remember } from '../app/prefs'
import { localParts } from '../core/time'
import type { Touchpoint } from '../view/types'
import type { Followable } from '../world/World'
import { About } from './About'
import { Announcer } from './announce'
import { Caption } from './Caption'
import { Desk } from './Desk'
import { Dock, type PanelId } from './Dock'
import { h, setText, throttle } from './dom'
import { Dossier } from './Dossier'
import { Finds } from './Finds'
import { house, momentText, plainDate, shiftSpeed, speedLong, timeText } from './format'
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
  private time: Time
  private share: Share
  private dossier: Dossier
  private more: More
  private note = h('p', { class: 'note', 'aria-hidden': 'true' })
  private wait = h('div', { class: 'sr', role: 'progressbar', 'aria-label': 'Loading the city', 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': 0 })
  private noteTimer = 0
  /** What the opening still has to do, each after so many seconds of a picture that runs. */
  private cues: { at: number; go: () => void }[] = []
  private ran = 0
  private ranAt = 0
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
    this.time = new Time(host)
    this.share = new Share(host)
    this.dossier = new Dossier(host)
    this.more = new More(host, {
      scenarios: () => this.dock.show('scenarios'),
      film: () => this.film(),
      sound: () => void this.sound(),
      share: () => this.dock.show('share'),
      // Closed first, so that the focus comes back to the key and not to a list that has gone.
      about: () => {
        this.dock.close()
        this.showAbout()
      },
    })
    this.dock = new Dock([this.desk, this.scenarios, this.places, this.time, this.share, this.more, this.dossier])
    this.transport = new Transport(host, { open: (id, from) => this.dock.toggle(id, from), film: () => this.film(), sound: () => void this.sound(), about: () => this.showAbout() })
    this.root.append(this.hovering.root, this.label.root, this.slate.root, this.caption.root, this.transport.root, this.dock.root, this.note, this.say.root, this.about.root)
    this.slate.root.append(this.wait)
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
      if (open) this.bare(false)
      this.transport.mark(open)
      this.root.classList.toggle('docked', !!open)
      this.root.classList.toggle('console', !!open && !this.dock.open?.small)
      this.idle.hold('dock', !!open)
    }
    this.about.onClose = () => this.idle.hold('about', false)
    this.places.onPlace = (p) => this.goTo(p)
    this.time.onMoment = this.scenarios.onMoment = (m) => this.attend(m)
    this.places.onStand = (p) => this.standAt(p)
    this.places.rides.onFollow = (f) => this.follow(f)
    this.places.onRead = this.caption.onRead = this.label.onRead = () => this.dock.show('dossier')
    this.dossier.onFly = (p) => {
      session.rig.follow(null)
      this.caption.clear()
      void session.travel(p.view)
    }
    this.scenarios.onOpen = () => {
      this.caption.clear()
      this.dock.makeRoom()
    }
    this.scenarios.onNote = (text) => this.tell(text)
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
      // The list says it again, with everything around it.
      this.caption.clear()
      this.dock.show('places')
      this.places.latest()
    }
    this.label.onFollow = (f) => this.follow(f)
    this.label.onStand = (e, n, facing) => this.stand(e, n, facing)
    this.label.onNamed = (text) => this.say.say(text)
    this.finds.onFind = (d) => {
      this.caption.find(d, `${this.finds.found.size} of ${this.finds.offered.length} found`)
      this.idle.wake(9000)
      this.say.say(`Found: ${d.title}. ${d.text}`)
    }
    this.finds.onWait = (d, at) => {
      const day = plainDate(at, localParts(session.clock.ms).year)
      const today = plainDate(at) === plainDate(session.clock.ms)
      this.offer(`There is something to find here ${d.time}.`, today ? `Go to ${timeText(at)}` : `Go to ${timeText(at)}, ${day}`, () => {
        this.caption.clear()
        session.goTo(at)
      })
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
        const { scenario } = session
        if (scenario !== this.said) this.say.say(`${scenario.title}. ${scenario.kind === 'live' ? scenario.text : momentText(session.clock.ms)}`)
        this.said = scenario
      }, 400),
    )
    this.said = session.scenario
    this.keys()
    this.sync()
  }

  /** The scenario that was last spoken of. */
  private said: Scenario

  /** A short written note that leaves by itself, also spoken. */
  tell(text: string, seconds = 5): void {
    setText(this.note, text)
    this.note.classList.add('on')
    this.say.say(text)
    window.clearTimeout(this.noteTimer)
    this.noteTimer = window.setTimeout(() => this.note.classList.remove('on'), seconds * 1000)
  }

  /** Until the city is there, the six tracks of the tape are wound on. */
  loading(share: number): void {
    this.root.style.setProperty('--loaded', share.toFixed(3))
    this.wait.setAttribute('aria-valuenow', String(Math.round(share * 100)))
  }

  /** The city is there: nothing to wait for any more. */
  ready(): void {
    this.loading(1)
    this.wait.remove()
    this.slate.ready()
    this.slate.credit(false)
    this.root.classList.remove('loading')
  }

  /** The first seconds: name, place and hour, then nothing but the picture. `shared` when a link chose the moment. */
  opening(film: boolean, shared = false): void {
    this.ready()
    this.slate.credit(true)
    this.idle.hold('opening', true)
    this.cues = [
      { at: 5.2, go: () => this.greet(film, shared) },
      { at: 7.6, go: () => this.slate.credit(false) },
    ]
  }

  /**
   * The opening is timed by the running picture and not by the clock on the wall: while a machine gets its shaders
   * ready one picture can take seconds, and a name shown meanwhile would pass unseen.
   */
  private cue(dt: number): void {
    if (dt <= 0) return
    const now = performance.now()
    if (this.ranAt) this.ran += Math.min(0.5, (now - this.ranAt) / 1000)
    this.ranAt = now
    while (this.cues.length && this.cues[0]!.at <= this.ran) this.cues.shift()!.go()
    if (!this.cues.length) this.idle.hold('opening', false)
  }

  /** On the first visit one line says what to do. */
  private greet(film: boolean, shared: boolean): void {
    const touch = matchMedia('(pointer: coarse)').matches
    // Whoever asked for less motion starts from a still picture, with the film as an offer.
    if (!film && !shared && this.host.calm) {
      this.offer(touch ? 'Drag to move, pinch to come closer.' : 'Drag to move, scroll to come closer.', 'Play the film', () => this.film())
      return
    }
    const first = !recall('met')
    remember('met', '1')
    if (!first || (film && this.host.session.rig.mode !== 'flight') || this.caption.card) return
    const how = film
      ? touch
        ? 'Drag anywhere to take the camera.'
        : 'Drag or scroll to take the camera.'
      : touch
        ? 'Drag to move, pinch to come closer. The film is under More.'
        : 'Drag to move, scroll to come closer. Press O for the film.'
    // Browsers keep a page silent until it is touched, so the city has to say that it can be heard.
    if (this.host.sound.on) this.caption.hint(how, 8)
    else
      this.offer(
        how,
        'Turn on the sound',
        () => {
          this.caption.clear()
          void this.sound()
        },
        14,
      )
  }

  goTo(p: Place, event?: Moment): void {
    this.host.session.rig.follow(null)
    this.caption.place(p, event)
    this.dock.makeRoom()
    this.label.close()
    const words = event?.text ? `${event.label}. ${event.text}` : `${p.name}. ${p.line}`
    void this.host.session.travel(event?.view ?? p.view).then((arrived) => arrived && this.say.say(words))
  }

  /** The tape only turns the clock; the list of the evening also goes where it happens. */
  private attend(m: Moment): void {
    this.host.session.goTo(m.ms)
    const p = PLACES.find((x) => x.id === m.place)
    if (p) this.goTo(p, m)
  }

  follow(f: Followable): void {
    this.host.session.rig.follow(f)
    this.caption.ride(f)
    this.dock.makeRoom()
    this.label.close()
    this.say.say(house(`Following ${f.title}. ${f.detail}`))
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

  /** Nothing but the picture, until a key or a tap asks for the controls again. */
  private bare(on: boolean): void {
    if (on === this.root.classList.contains('hidden')) return
    if (on) {
      this.dock.close()
      this.label.close()
      this.tell('Press H for the controls', 3)
    }
    this.root.classList.toggle('hidden', on)
  }

  showAbout(): void {
    this.bare(false)
    this.idle.hold('about', true)
    this.about.show()
  }

  /** A tap on the picture that was not a drag. */
  tap(t: Touchpoint): void {
    this.bare(false)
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
  offer(text: string, label: string, run: () => void, seconds?: number): void {
    this.caption.offer(text, label, run, seconds)
    this.idle.wake((seconds ?? 12) * 1000)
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
    const panel = (id: PanelId) => () => this.dock.toggle(id)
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
        h: () => this.bare(!this.root.classList.contains('hidden')),
        '?': () => this.showAbout(),
        '0': () => city.setSolo(null),
        ...Object.fromEntries(CHANNELS.map((id, i) => [String(i + 1), solo(id)])),
        escape: () => {
          if (this.root.classList.contains('hidden')) this.bare(false)
          else if (this.label.open) this.label.close()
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
    if (this.cues.length) this.cue(dt)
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
      this.transport.tape.attend()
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
