"""How people move: short loops of joint angles, made from what is known about gait and from watching people stand around.

Nothing here is recorded from anybody. A walk follows the textbook (Perry, Gait Analysis; Winter, Biomechanics and Motor
Control of Human Movement): a foot stands for 62 percent of a stride, lands on the heel, leaves over the ball; the pelvis
turns, drops and sways a little; arms swing against the legs. The foot is placed first and the knee follows from it, so a
standing foot stays exactly where it is.

A loop has two halves that can be put together freely: `low` moves hips and legs, `high` everything above the hips.
Axes here are those of the body meshes: X to the left hand, Y up, Z ahead.
"""
from dataclasses import dataclass, field

import numpy as np

from .skeleton import BONES, INDEX, PARENT, turn

LOW = ['hips', 'thigh.l', 'shin.l', 'foot.l', 'toe.l', 'thigh.r', 'shin.r', 'foot.r', 'toe.r']
HIGH = ['waist', 'chest', 'neck', 'head', 'shoulder.l', 'arm.l', 'fore.l', 'hand.l', 'shoulder.r', 'arm.r', 'fore.r', 'hand.r']
X, Y, Z = np.eye(3)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def frame(d, h):
    """Axes of a limb: along the bone, along the hinge, and across."""
    d = unit(d)
    h = unit(h - d * (h @ d))
    return np.stack([d, h, np.cross(d, h)], 1)


def euler(yaw=0.0, pitch=0.0, roll=0.0):
    """Degrees: to the left, forwards and down, towards the left shoulder."""
    return turn(Y, np.radians(yaw)) @ turn(X, np.radians(pitch)) @ turn(Z, np.radians(-roll))


class Figure:
    """A skeleton in one pose. Matrices are absolute; `local` turns them into what every joint does."""

    def __init__(self, joints):
        self.j = joints
        self.r = {b: np.eye(3) for b in BONES}
        self.root = np.zeros(3)  # how far the hips lie from where they are in the rest pose
        self.base = None  # what the upper half stands on, see `trunk_of`
        self.prop = np.eye(3), np.zeros(3)  # turn and place of a thing that moves by itself: a stick, a crank
        self.leg = np.linalg.norm(self.of('thigh.l') - self.of('shin.l')) + np.linalg.norm(self.of('shin.l') - self.of('foot.l'))
        self.arm = np.linalg.norm(self.of('arm.l') - self.of('fore.l')) + np.linalg.norm(self.of('fore.l') - self.of('hand.l'))

    def of(self, bone):
        return self.j[INDEX[bone]]

    def at(self, bone):
        """Where the head of a bone is now."""
        chain = []
        b = INDEX[bone]
        while b >= 0:
            chain.append(b)
            b = PARENT[b]
        p = self.j[0] + self.root
        for parent, child in zip(chain[::-1], chain[::-1][1:]):
            p = p + self.r[BONES[parent]] @ (self.j[child] - self.j[parent])
        return p

    def trunk(self, hips=(0, 0, 0), waist=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), root=(0, 0, 0)):
        """Yaw, pitch and roll of every part of the trunk, each on top of the one below. The head is given against the world."""
        self.root = np.asarray(root, float)
        self.r['hips'] = euler(*hips)
        self.r['waist'] = self.r['hips'] @ euler(*waist)
        self.r['chest'] = self.r['waist'] @ euler(*chest)
        self.r['head'] = euler(*head)
        a = self.r['chest']
        self.r['neck'] = half(a, self.r['head']) @ euler(*neck)
        for s in 'lr':
            self.r[f'shoulder.{s}'] = a

    def shrug(self, side, up=0.0, ahead=0.0):
        k = 1 if side == 'l' else -1
        self.r[f'shoulder.{side}'] = self.r['chest'] @ turn(Z, np.radians(up) * k) @ turn(Y, np.radians(ahead) * -k)

    def arm_to(self, side, wrist, elbow=(0.6, -1, -.4), palm=None):
        """Puts the wrist somewhere, with the elbow pointing roughly the given way (outwards, up, ahead)."""
        k = 1 if side == 'l' else -1
        elbow = np.array([elbow[0] * k, elbow[1], elbow[2]], float)
        a, b, c = self.of(f'arm.{side}'), self.of(f'fore.{side}'), self.of(f'hand.{side}')
        start = self.at(f'arm.{side}')
        l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b)
        to = np.asarray(wrist, float) - start
        d = np.clip(np.linalg.norm(to), abs(l1 - l2) * 1.05, (l1 + l2) * .995)
        to = unit(to)
        side_way = unit(elbow - to * (elbow @ to))
        x = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        joint = to * x + side_way * np.sqrt(max(l1 * l1 - x * x, 0))
        self.limb(side, 'arm', 'fore', 'hand', joint, to * d - joint)
        self.twist(side, palm)

    def arm_by(self, side, out, ahead, bend, inward=20.0, palm=None):
        """Arm by angles: away from the body, swung ahead, elbow bent, forearm turned in."""
        k = 1 if side == 'l' else -1
        o, f = np.radians(out), np.radians(ahead)
        chest = self.r[f'shoulder.{side}']
        d = np.array([k * np.sin(o), -np.cos(o) * np.cos(f), np.sin(f) * np.cos(o)])
        side_way = np.array([k * np.cos(o), np.sin(o) * np.cos(f), 0])
        fold = unit(np.cross(d, side_way) * k)
        i = np.radians(inward)
        fold = unit(fold * np.cos(i) - side_way * np.sin(i))
        b = np.radians(bend)
        self.limb(side, 'arm', 'fore', 'hand', chest @ d, chest @ (d * np.cos(b) + fold * np.sin(b)), chest @ unit(np.cross(d, fold)))
        self.twist(side, palm)

    def twist(self, side, palm):
        """Turns the forearm until the palm looks a given way; None lets the hand hang as it likes."""
        a, b = self.of(f'fore.{side}'), self.of(f'hand.{side}')
        d0 = unit(b - a)
        k = 1 if side == 'l' else -1
        # In the rest pose the palm looks down and in
        rest = unit(np.array([-.55 * k, -.8, -.1]))
        rest = unit(rest - d0 * (rest @ d0))
        r = self.r[f'fore.{side}']
        d = r @ d0
        want = r @ rest if palm is None else np.array([palm[0] * k, palm[1], palm[2]], float)
        want = want - d * (want @ d)
        if np.linalg.norm(want) < .05:
            return
        now, want = r @ rest, unit(want)
        angle = np.arctan2(np.cross(now, want) @ d, now @ want)
        # Most of the turn happens in the forearm, the rest at the wrist, as in the real bones
        self.r[f'fore.{side}'] = turn(d, angle * .55) @ r
        self.r[f'hand.{side}'] = turn(d, angle) @ r

    def wrist(self, side, down=0.0, out=0.0):
        """Bends the hand: towards the palm, and towards the little finger."""
        k = 1 if side == 'l' else -1
        a, b = self.of(f'fore.{side}'), self.of(f'hand.{side}')
        d0 = unit(b - a)
        rest = unit(np.array([-.55 * k, -.8, -.1]))
        rest = unit(rest - d0 * (rest @ d0))
        axis = np.cross(d0, rest)
        r = self.r[f'hand.{side}']
        self.r[f'hand.{side}'] = r @ turn(axis, np.radians(down)) @ turn(rest, np.radians(out) * k)

    def limb(self, side, upper, lower, end, one, two, hinge=None):
        """Turns two bones so that they point along `one` and `two`."""
        a, b, c = (self.of(f'{x}.{side}') for x in (upper, lower, end))
        rest_hinge = np.cross(b - a, c - b)
        if hinge is None:
            hinge = np.cross(one, two)
            if np.linalg.norm(hinge) < 1e-4 * np.linalg.norm(one) * np.linalg.norm(two) + 1e-9:
                hinge = self.r[f'shoulder.{side}'] @ X
        elif hinge @ np.cross(one, two) < 0:
            hinge = -hinge
        self.r[f'{upper}.{side}'] = frame(one, hinge) @ frame(b - a, rest_hinge).T
        self.r[f'{lower}.{side}'] = frame(two, hinge) @ frame(c - b, rest_hinge).T
        self.r[f'{end}.{side}'] = self.r[f'{lower}.{side}']

    def leg_to(self, side, ankle, knee=(0, 0, 1), pitch=0.0, yaw=0.0, toe=0.0):
        """Puts the ankle somewhere. `pitch` lifts the heel, `yaw` turns the foot out, `toe` bends the ball."""
        k = 1 if side == 'l' else -1
        a, b, c = self.of(f'thigh.{side}'), self.of(f'shin.{side}'), self.of(f'foot.{side}')
        start = self.at(f'thigh.{side}')
        l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b)
        to = np.asarray(ankle, float) - start
        d = np.clip(np.linalg.norm(to), abs(l1 - l2) * 1.05, (l1 + l2) * .9985)
        to = unit(to)
        out = np.radians(yaw) * k
        way = turn(Y, out) @ np.array([knee[0] * k, knee[1], knee[2]], float)
        way = unit(way - to * (way @ to))
        x = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        joint = to * x + way * np.sqrt(max(l1 * l1 - x * x, 0))
        # The knee is a hinge across the way it points, whatever small angle the rest pose has
        self.stick(side, 'thigh', b - a, joint, way)
        self.stick(side, 'shin', c - b, to * d - joint, way)
        self.r[f'foot.{side}'] = turn(Y, out) @ turn(X, np.radians(pitch)) @ self.level(side)
        self.r[f'toe.{side}'] = turn(Y, out) @ turn(X, np.radians(pitch - toe)) @ self.level(side)

    def level(self, side):
        """In the rest pose the feet stand a little apart and turned out; this puts them straight."""
        foot = self.of(f'toe.{side}') - self.of(f'foot.{side}')
        return turn(Y, -np.arctan2(foot[0], foot[2]))

    def stick(self, side, bone, rest, now, ahead):
        self.r[f'{bone}.{side}'] = frame(now, np.cross(ahead, now)) @ frame(rest, np.cross(Z, rest)).T

    def local(self):
        """What every joint does against the bone before it."""
        out = []
        for i, b in enumerate(BONES):
            p = PARENT[i]
            out.append(self.r[b] if p < 0 else self.r[BONES[p]].T @ self.r[b])
        return np.array(out)


# name: (frames, seconds, stride in metres)
DOG_CLIPS = {'dog walk': (32, 0, .78), 'dog trot': (32, 0, 1.05), 'dog stand': (64, 11, 0), 'dog sit': (48, 13, 0)}


def dog_pose(name, t, joints, order):
    """Turn of every borrowed slot of the dog and the place of its body, see things.DOG."""
    r = {b: np.eye(3) for b in order}
    root = np.zeros(3)
    w = lambda n=1, k=0.0: np.sin(2 * np.pi * (n * t + k))
    if name in ('dog walk', 'dog trot'):
        trot = name == 'dog trot'
        # Walk: the legs follow each other in quarters. Trot: crossed pairs together
        phase = dict(zip(('thigh.l', 'foot.l', 'thigh.r', 'foot.r'), (0, .5, .5, 0) if trot else (.25, .75, 0, .5)))
        swing = 25 if trot else 19
        for upper, k in phase.items():
            lower = {'thigh.l': 'shin.l', 'foot.l': 'toe.l', 'thigh.r': 'shin.r', 'foot.r': 'toe.r'}[upper]
            p = (t + k) % 1
            on = .5 if trot else .64
            a = swing * (1 - 2 * p / on) if p < on else -swing * np.cos(np.pi * (p - on) / (1 - on))
            fold = 0 if p < on else np.sin(np.pi * (p - on) / (1 - on))
            front = upper.endswith('l')
            r[upper] = turn(X, -np.radians(a + (14 * fold if front else 10 * fold)))
            r[lower] = turn(X, -np.radians(a + (-46 if front else -30) * fold + (0 if front else 6)))
        root = np.array([0, (.012 if trot else .006) * np.cos(4 * np.pi * t) - (.012 if trot else .008), 0])
        r['hips'] = turn(Z, np.radians(1.5 * w())) @ turn(Y, np.radians(2.5 * w()))
        r['trunk'] = turn(X, np.radians(6 + 4 * np.cos(4 * np.pi * t))) @ turn(Y, np.radians(5 * w(1, .2)))
        r['prop'] = turn(Y, np.radians(16 * w(2))) @ turn(X, np.radians(4))
    elif name == 'dog stand':
        look = keys(t, (0, 0), (.2, 34), (.38, 30), (.5, -20), (.7, -34), (.88, 4))
        down = keys(t, (0, 0), (.42, 0), (.52, 0), (.75, 0), (.9, 6))
        r['trunk'] = turn(Y, np.radians(look)) @ turn(X, np.radians(down + 2 * w(3)))
        r['prop'] = turn(Y, np.radians(26 * w(14) * (.35 + .65 * max(0, w(1, .1)))))
    else:  # sitting
        look = keys(t, (0, 0), (.25, 28), (.5, 0), (.72, -30))
        # Up on the front legs, the rest on the ground: turned about the shoulders
        place = dict(zip(order, joints))
        r['hips'] = turn(X, -np.radians(47))
        shoulder = (place['thigh.l'] - place['hips']) * [0, 1, 1]
        root = shoulder - r['hips'] @ shoulder + [0, -.012, 0]
        for side in ('thigh.r', 'foot.r'):
            r[side] = turn(X, np.radians(36))
        for side in ('shin.r', 'toe.r'):
            r[side] = turn(X, -np.radians(86))
        for side in ('thigh.l', 'foot.l', 'shin.l', 'toe.l'):
            r[side] = turn(X, np.radians(3))
        r['trunk'] = turn(Y, np.radians(look)) @ turn(X, np.radians(2 + 3 * w(2)))
        r['prop'] = turn(X, np.radians(48)) @ turn(Y, np.radians(20 * w(10) * max(0, w())))
    return r, root


def trunk_of(f):
    """The frame in which the upper half is told: the spine takes up most of the roll and part of the turn of the hips."""
    if f.base is not None:
        return f.base
    h = f.r['hips']
    ahead = h @ Z
    yaw, pitch = np.arctan2(ahead[0], ahead[2]), -np.arcsin(np.clip(ahead[1], -1, 1))
    level = turn(Y, yaw) @ turn(X, pitch)
    roll = np.arctan2((level.T @ h)[1, 0], (level.T @ h)[0, 0])
    return turn(Y, yaw * .6) @ turn(X, pitch * .75) @ turn(Z, roll * .15)


def together(joints, low_clip, a, high_clip, b):
    """Lower half of one loop, upper half of another."""
    f, g = Figure(joints), Figure(joints)
    low_clip.make(f, a)
    high_clip.make(g, b)
    base, own = trunk_of(f), trunk_of(g) if high_clip.half == 'both' else np.eye(3)
    for bone in HIGH:
        f.r[bone] = base @ own.T @ g.r[bone]
    return f


def half(a, b):
    """The turn in the middle between two."""
    from scipy.spatial.transform import Rotation, Slerp
    return Slerp([0, 1], Rotation.from_matrix([a, b]))(.45).as_matrix()


@dataclass
class Clip:
    name: str
    frames: int
    make: object  # function of (figure, phase from 0 to 1)
    seconds: float = 0.0  # one round, where time drives it
    stride: float = 0.0  # one round in leg lengths, where the way walked drives it
    half: str = 'low'
    note: str = ''
    beats: int = 0  # beats of music in one round


CLIPS: list[Clip] = []


def clip(name, half, frames, **more):
    def take(make):
        CLIPS.append(Clip(name, frames, make, half=half, **more))
        return make
    return take


def wave(t, n=1, shift=0.0):
    return np.sin(2 * np.pi * (n * t + shift))


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def keys(t, *points):
    """A smooth way through values at given times of a round, the last flowing back into the first."""
    times = np.array([p[0] for p in points])
    values = np.array([np.atleast_1d(np.asarray(p[1], float)) for p in points])
    i = np.searchsorted(times, t % 1, side='right') - 1
    a, b = i % len(points), (i + 1) % len(points)
    gap = (times[b] - times[a]) % 1 or 1
    u = ease(((t - times[a]) % 1) / gap)
    v = values[a] * (1 - u) + values[b] * u
    return v if len(v) > 1 else float(v[0])


# ---- walking and running ------------------------------------------------------------------------------------------------

def step(f, side, t, s, stance=.62, land=-18, leave=60, wide=.05, out=6, lift=.02, first=.40):
    """One foot through one stride. `t` is 0 when it lands, `s` the way covered in a round in metres.

    Returns ankle, pitch and bend of the toes; on the ground the point that carries the weight does not move."""
    k = 1 if side == 'l' else -1
    rest = f.of(f'foot.{side}')
    ankle = rest[1]
    ball = np.linalg.norm((f.of(f'toe.{side}') - rest)[[0, 2]])
    low = f.of(f'toe.{side}')[1]
    heel = -.05
    start = s * stance * first

    def held(p):
        """The foot on the ground at a time of the stance."""
        z = start - s * p
        q = p / stance
        if q < .16:
            a = np.radians(land * (1 - ease(q / .16)))
            # Turns about the heel
            y = ankle * np.cos(a) + (-heel) * np.sin(-a)
            dz = heel + ankle * np.sin(a) + (-heel) * np.cos(a)
            return np.array([wide * k, y, z + dz]), np.degrees(a), 0.0
        a = np.radians(leave * np.clip((q - .56) / .44, 0, 1) ** 1.6)
        # Turns about the ball, the toes stay flat until the very end
        y = low + (ankle - low) * np.cos(a) + ball * np.sin(a)
        dz = ball + (ankle - low) * np.sin(a) - ball * np.cos(a)
        return np.array([wide * k, y, z + dz]), np.degrees(a), np.degrees(a) * (1 - .35 * ease((q - .86) / .14))

    p = t % 1
    if p < stance:
        return held(p)
    u = (p - stance) / (1 - stance)
    a, pa, ta = held(stance - 1e-6)
    b, pb, _ = held(0)
    d = 1 - stance
    h = 1e-3
    va = (held(stance - 1e-6)[0] - held(stance - h)[0]) / h * d
    vb = (held(h)[0] - held(0)[0]) / h * d
    va[1] *= .6
    u2, u3 = u * u, u * u * u
    at = a * (2 * u3 - 3 * u2 + 1) + va * (u3 - 2 * u2 + u) + b * (3 * u2 - 2 * u3) + vb * (u3 - u2)
    at[1] += lift * np.sin(np.pi * u) ** 1.5
    at[0] += .012 * k * np.sin(np.pi * u)
    pitch = keys_open(u, (0, pa), (.14, pa + 5), (.55, 12), (.85, land - 1), (1, pb))
    return at, pitch, ta * (1 - ease(u / .3))


def keys_open(u, *points):
    for (a, x), (b, y) in zip(points, points[1:]):
        if u <= b:
            return x + (y - x) * ease((u - a) / (b - a))
    return points[-1][1]


def walk(f, t, stride=1.56, wide=.05, out=7, bounce=.021, turn_=6, drop=4, sway=.02, lean=2, look=4, swing=18, bend=16, stance=.62, land=-18, leave=60, back=0.0, crouch=.0, arms=True, hang=8, limp=0.0, chest_turn=5):
    s = stride * f.leg
    c, q = np.cos(2 * np.pi * t), np.sin(2 * np.pi * t)
    feet = {'l': step(f, 'l', t, s, stance, land, leave, wide), 'r': step(f, 'r', t + .5, s, stance, land, leave, wide)}
    up = f'{stride}|{wide}|{stance}|{land}|{leave}|{drop}|{turn_}|{sway}|{bounce}|{crouch}|{f.leg:.4f}'
    if up not in HEIGHT:
        HEIGHT[up] = highest(f, lambda x: hips_of(x, sway, turn_, drop, bounce), lambda x: {'l': step(f, 'l', x, s, stance, land, leave, wide), 'r': step(f, 'r', x + .5, s, stance, land, leave, wide)}, stance) - crouch
    root, yaw, roll = hips_of(t, sway, turn_, drop, bounce)
    root[1] += HEIGHT[up]
    root[2] += back
    f.trunk(hips=(yaw, lean * .4, roll), waist=(chest_turn * .6 * c - yaw * .5, lean * .3, -roll * .7), chest=(chest_turn * .4 * c - yaw * .5, lean * .3, -roll * .45),
            head=(-.6 * c, look + .8 * np.cos(4 * np.pi * t), 0), root=root)
    f.base = euler(chest_turn * .5 * c, lean, 0)
    for side, (at, pitch, toe) in feet.items():
        f.leg_to(side, at, pitch=pitch, toe=toe, yaw=out, knee=(.02, 0, 1))
    if arms:
        for side, k in (('l', -1), ('r', 1)):
            a = k * c
            f.shrug(side, 0, 3 * a)
            f.arm_by(side, hang, -2 + swing * a, bend + 9 * (1 + a), 24, palm=(-1, .05, -.25))
            f.wrist(side, 8, 0)


HEIGHT = {}


def hips_of(t, sway, turn_, drop, bounce):
    c, q = np.cos(2 * np.pi * t), np.sin(2 * np.pi * t)
    return np.array([sway * np.sin(2 * np.pi * (t - .03)), bounce * np.cos(4 * np.pi * (t - .32)), 0]), -turn_ * c, -drop * np.sin(2 * np.pi * (t + .02))


def highest(f, hips, feet, stance, reach=.992):
    """How high the hips can be so that no standing leg is too short at any time of the round."""
    best = 1.0
    l = f.leg * reach
    for t in np.arange(0, 1, 1 / 48):
        root, yaw, roll = hips(t)
        m = euler(yaw, 0, roll)
        for side, at in feet(t).items():
            p = (t + (0 if side == 'l' else .5)) % 1
            if p > stance:
                continue
            hip = f.j[0] + root + m @ (f.of(f'thigh.{side}') - f.j[0])
            d = at[0] - hip
            free = l * l - d[0] ** 2 - d[2] ** 2
            best = min(best, at[0][1] + np.sqrt(max(free, 0)) - hip[1])
    return best


def both(name, frames, **more):
    def take(make):
        CLIPS.append(Clip(name, frames, make, half='both', **more))
        return make
    return take


@both('walk', 32, stride=1.56, note='a man at an ordinary pace')
def _(f, t): walk(f, t)


@both('walk woman', 32, stride=1.52, note='feet closer together, more turn and drop in the hips')
def _(f, t): walk(f, t, stride=1.52, wide=.03, out=4, turn_=8, drop=6, sway=.022, swing=20, bend=12, hang=11, lean=1, look=3, bounce=.018)


@both('stroll', 32, stride=1.24, note='slow, looking around')
def _(f, t): walk(f, t, stride=1.24, wide=.055, out=10, turn_=4, drop=3, sway=.026, swing=9, bend=10, lean=0, look=1, bounce=.012, stance=.65, land=-13, leave=48)


@both('stride', 32, stride=1.82, note='somebody who wants to get there')
def _(f, t): walk(f, t, stride=1.82, wide=.045, out=5, turn_=8, drop=5, sway=.018, swing=27, bend=26, lean=5, look=3, bounce=.024, stance=.60, land=-22, leave=64)


@both('swagger', 32, stride=1.46, note='shoulders roll, one side dips')
def _(f, t):
    walk(f, t, stride=1.46, wide=.065, out=12, turn_=5, drop=4, sway=.034, swing=15, bend=14, lean=-1, look=-1, bounce=.02, chest_turn=9, hang=13)


@both('old', 32, stride=.98, note='short steps, knees and back a little bent')
def _(f, t):
    walk(f, t, stride=.98, wide=.07, out=12, turn_=3, drop=2, sway=.022, swing=7, bend=24, lean=11, look=9, bounce=.007, stance=.68, land=-7, leave=30, crouch=.022, chest_turn=3)


def run(f, t, stride, lean, swing, stance, air, kick, wide=.03, sink=.05):
    """Both feet leave the ground; the heel comes up behind."""
    s = stride * f.leg
    c = np.cos(2 * np.pi * t)
    feet = {}
    for side, k in (('l', 0), ('r', .5)):
        at, pitch, toe = step(f, side, t + k, s, stance, -6, 58, wide, lift=0, first=.41)
        p = (t + k) % 1
        if p >= stance:
            u = (p - stance) / (1 - stance)
            at[1] += kick * np.sin(np.pi * np.clip(u / .86, 0, 1)) ** 1.3 * (1 - .35 * u)
            pitch = keys_open(u, (0, 58), (.3, 95), (.62, 45), (.9, 0), (1, -6))
        feet[side] = (at, pitch, toe)
    # Lowest just after landing, highest in the air
    y = -sink + air * np.cos(4 * np.pi * (t - stance * .5 - .25))
    f.trunk(hips=(-7 * c, lean * .5, -3 * np.sin(2 * np.pi * (t + .06))), waist=(7 * c, lean * .3, 1), chest=(6 * c, lean * .2, 1.5 * np.sin(2 * np.pi * t)),
            head=(0, 3 + 1.5 * np.cos(4 * np.pi * t), 0), root=(.008 * np.sin(2 * np.pi * t), y, 0))
    f.base = euler(3 * c, lean, 0)
    for side, (at, pitch, toe) in feet.items():
        f.leg_to(side, at, pitch=pitch, toe=toe, yaw=4)
    for side, k in (('l', -1), ('r', 1)):
        a = k * c
        f.shrug(side, 2, 5 * a)
        # The hand crosses in front of the chest only at the end of its way forward
        f.arm_by(side, 13, -8 + swing * a, 88 + 10 * a, 13 + 17 * a, palm=(-1, .1, 0))


@both('jog', 32, stride=2.35, note='2.4 to 3 metres a second')
def _(f, t): run(f, t, 2.35, 8, 26, .40, .028, .22)


@both('run', 32, stride=3.1, note='a trained runner')
def _(f, t): run(f, t, 3.1, 10, 36, .32, .034, .36, sink=.055)


# ---- legs that stand, sit and dance -------------------------------------------------------------------------------------

def planted(f, root, yaw=0.0, roll=0.0, pitch=0.0, left=(.10, .02), right=(-.10, -.02), out=(9, 12), heel=(0, 0), knee=((.05, 1), (.05, 1))):
    """Both feet on the ground at given places, hips anywhere above them."""
    f.r['hips'] = euler(yaw, pitch, roll)
    f.root = np.asarray(root, float)
    for side, at, o, h, n in (('l', left, out[0], heel[0], knee[0]), ('r', right, out[1], heel[1], knee[1])):
        up, ahead = lifted(f, side, h)
        way = turn(Y, np.radians(o) * (1 if side == 'l' else -1)) @ np.array([0, up, ahead])
        f.leg_to(side, [at[0] + way[0], way[1], at[1] + way[2]], knee=(n[0], 0, n[1]), yaw=o, pitch=h, toe=h)


def lifted(f, side, heel):
    """Height of the ankle and its way forward when the heel is lifted by an angle and the ball stays."""
    rest, low = f.of(f'foot.{side}'), f.of(f'toe.{side}')
    ball = np.linalg.norm((low - rest)[[0, 2]])
    a = np.radians(heel)
    return low[1] + (rest[1] - low[1]) * np.cos(a) + ball * np.sin(a), ball + (rest[1] - low[1]) * np.sin(a) - ball * np.cos(a)


def stand_on(f, side, lean=.052, tilt=5, down=-.014, ahead=0.0, turned=0.0, **feet):
    """Weight on one leg: the hip comes out over it and up on its side, the other knee gives way."""
    k = {'l': 1, 'r': -1}.get(side, side)
    planted(f, (lean * k, down - .006 * (1 - abs(k)), ahead), yaw=turned, roll=-tilt * k, **feet)


def trunk_over(f, hips_yaw=0.0, waist=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), neck=(0, 0, 0)):
    """Everything above hips that are already in place."""
    h = f.r['hips']
    f.r['waist'] = h @ euler(*waist)
    f.r['chest'] = f.r['waist'] @ euler(*chest)
    f.r['head'] = euler(*head)
    f.r['neck'] = half(f.r['chest'], f.r['head']) @ euler(*neck)
    for s in 'lr':
        f.r[f'shoulder.{s}'] = f.r['chest']


def low(name, frames, **more):
    return clip(name, 'low', frames, **more)


def high(name, frames, **more):
    return clip(name, 'high', frames, **more)


@low('stand', 48, seconds=17, note='weight goes from one leg to the other')
def _(f, t):
    k = keys(t, (0, .9), (.36, 1), (.46, -.85), (.84, -1), (.95, .9))
    stand_on(f, k + .05 * wave(t, 5), .045, 4.5, turned=3 * wave(t, 1, .1), left=(.115, .03), right=(-.11, -.02), out=(11, 15))


@low('stand easy', 40, seconds=13, note='on one leg, the other foot a little ahead')
def _(f, t):
    stand_on(f, .92 + .08 * wave(t, 2), .055, 6, turned=-6 + 2 * wave(t), left=(.085, -.02), right=(-.13, .1), out=(8, 22), knee=((.04, 1), (.12, 1)))


@low('stand wide', 32, seconds=11, note='both feet firm, for looking and for taking pictures')
def _(f, t):
    planted(f, (.012 * wave(t), -.012, .012 * wave(t, 1, .3)), left=(.15, .04), right=(-.15, -.06), out=(9, 13))


def seated(f, height, ahead=.42, wide=.11, out=8, tilt=-8, yaw=0.0, foot=0.0):
    """Hips on a seat of this height; the origin lies below the middle of the hips."""
    f.r['hips'] = euler(yaw, tilt, 0)
    f.root = np.array([0, height + .085 - f.j[0][1] + .02, -f.j[0][2]])
    for side, k in (('l', 1), ('r', -1)):
        up, on = lifted(f, side, foot)
        f.leg_to(side, [wide * k, up, ahead + on], knee=(.04, 1, .4), yaw=out, pitch=foot, toe=foot)


@low('sit', 32, seconds=12, note='on a bench, 45 cm high')
def _(f, t): seated(f, .45, .42 + .004 * wave(t), .12, 9, -7)


@low('sit easy', 32, seconds=15, note='legs stretched out, ankles crossed')
def _(f, t):
    f.r['hips'] = euler(4, -17, 0)
    f.root = np.array([0, .45 + .1 - f.j[0][1], .03])
    f.leg_to('l', [.0, .085, .73], knee=(.1, 1, .3), yaw=14, pitch=-34)
    f.leg_to('r', [.02, .15, .74 + .006 * wave(t)], knee=(.1, 1, .3), yaw=10, pitch=-36)


@low('sit crossed', 32, seconds=9, note='one leg over the other, the free foot rocks')
def _(f, t):
    seated(f, .45, .40, .07, 4, -7)
    p = 7 * wave(t, 3) * (.5 + .5 * wave(t))
    f.leg_to('r', [.13, .37 + .004 * p, .50 + .002 * p], knee=(-.15, 1, .35), yaw=-14, pitch=22 + p)


@low('sit low', 32, seconds=16, note='on a step or on the grass, knees up')
def _(f, t):
    f.r['hips'] = euler(0, -14, 0)
    f.root = np.array([0, .10 + .06 - f.j[0][1] + .0, 0])
    for side, k in (('l', 1), ('r', -1)):
        up, on = lifted(f, side, 0)
        f.leg_to(side, [.13 * k, up, .52 + .05 * k + .006 * wave(t)], knee=(.12, 1, .1), yaw=10)


@low('bounce', 32, seconds=0, beats=2, note='dancing on the spot, a knee for every beat')
def _(f, t):
    b = np.cos(4 * np.pi * t)
    s = wave(t)
    planted(f, (.042 * s, -.045 + .024 * b, .0), yaw=7 * wave(t, 1, .12), roll=-5 * s, left=(.15, .03), right=(-.15, -.02), out=(12, 14), heel=(16 * max(-s, 0), 16 * max(s, 0)), knee=((.08, 1), (.08, 1)))


@low('two-step', 48, seconds=0, beats=4, note='side together, side touch')
def _(f, t):
    def foot(side):
        k = 1 if side == 'l' else -1
        # Beat 1: left out, beat 2: right joins, beat 3: right out, beat 4: left joins
        x = keys(t, (0, .10), (.17, .30), (.25, .30), (.5, .30), (.75, .30), (.92, .10)) if side == 'l' else keys(t, (0, -.10), (.25, -.10), (.42, .12), (.5, .12), (.67, -.10), (.75, -.10))
        up = max(np.sin(np.pi * np.clip((t - (.0 if side == 'l' else .27)) / .17, 0, 1)), np.sin(np.pi * np.clip((t - (.76 if side == 'l' else .51)) / .17, 0, 1)))
        return x, .045 * up, k
    b = np.cos(8 * np.pi * t)
    mid = keys(t, (0, 0), (.25, .2), (.5, .2), (.75, 0.0))
    f.r['hips'] = euler(8 * wave(t), 0, 4 * wave(t, 2))
    f.root = np.array([mid, -.045 + .02 * b, 0])
    for side in 'lr':
        x, up, k = foot(side)
        h, on = lifted(f, side, up * 400)
        f.leg_to(side, [x, h + up * .4, on], knee=(.06, 0, 1), yaw=10, pitch=up * 400, toe=up * 300)


@low('sway', 40, seconds=0, beats=4, note='hips draw a slow eight')
def _(f, t):
    s = wave(t, 2)
    planted(f, (.05 * wave(t, 2), -.05 + .014 * np.cos(8 * np.pi * t), .025 * wave(t, 1)), yaw=12 * wave(t, 1), roll=-8 * s, left=(.12, .05), right=(-.12, -.05), out=(12, 16), heel=(10 * max(-s, 0), 10 * max(s, 0)), knee=((.1, 1), (.1, 1)))


@low('lean back', 32, seconds=15, note='back against a wall, one sole on it')
def _(f, t):
    planted(f, (.03, -.03, -.02), yaw=0, roll=-4, pitch=-5, left=(.07, .16), right=(-.1, .02), out=(9, 8), knee=((.04, 1), (.05, 1)))
    f.leg_to('r', [-.09, .37, -.13 + .002 * wave(t)], knee=(.05, .2, 1), yaw=6, pitch=48)


@low('crouch', 24, seconds=10, note='down on the heels')
def _(f, t):
    f.r['hips'] = euler(0, 4, 0)
    f.root = np.array([.004 * wave(t), .30 - f.j[0][1], -.10])
    for side, k in (('l', 1), ('r', -1)):
        h, on = lifted(f, side, 34)
        f.leg_to(side, [.13 * k, h, .02 + on], knee=(.25, .4, 1), yaw=14, pitch=34, toe=34)


# ---- both halves together, where the hands hold on to something ----------------------------------------------------------

@both('lean', 40, seconds=14, note='forearms on a railing 1.07 m high, looking out')
def _(f, t):
    s = .012 * wave(t)
    planted(f, (.03 + s, -.055, -.12), yaw=3, roll=-4, pitch=13, left=(.08, -.10), right=(-.13, -.30), out=(6, 14), heel=(0, 24), knee=((.03, 1), (.06, 1)))
    trunk_over(f, waist=(-1, 9, 2), chest=(-2, 9, 2), head=(16 * wave(t, 1, .1) + 6 * wave(t, 2), 3 + 3 * wave(t, 1, .4), 0))
    for side, k in (('l', 1), ('r', -1)):
        f.shrug(side, 7, 6)
        f.arm_to(side, [.075 * k + s * .3, 1.105, .47], elbow=(.9, -.4, -.3), palm=(-.5, -1, .1))
        f.wrist(side, 24, 0)


@both('ride', 32, seconds=0, note='on a bicycle; one round is one turn of the pedals')
def _(f, t):
    f.r['hips'] = euler(0, 14, 1.5 * wave(t))
    f.root = np.array([0, .97 + .03 - f.j[0][1], -.17])
    for side, s, k in (('l', 1, 0), ('r', -1, .5)):
        a = 2 * np.pi * (t + k)
        y, z = .29 + .17 * np.cos(a), .06 + .17 * np.sin(a)
        p = 14 - 14 * np.sin(a + .9)
        up, on = lifted(f, side, p)
        f.leg_to(side, [.10 * s, y + up + .01, z - .11 + on], knee=(.02, .5, 1), yaw=2, pitch=p)
    f.prop = turn(X, 2 * np.pi * t), np.array([0, .29, .06])
    trunk_over(f, waist=(0, 9, 0), chest=(0, 9, 0), head=(0, 4, 0))
    for side, k in (('l', 1), ('r', -1)):
        f.shrug(side, 0, 8)
        f.arm_to(side, [.238 * k, 1.082, .352], elbow=(.7, -1, -.3), palm=(-.1, -1, .15))
        f.wrist(side, down=-4)


@both('swing', 32, seconds=2.9, note='on a swing: legs reach out on the way forward and fold on the way back')
def _(f, t):
    k = -np.cos(2 * np.pi * t)
    f.r['hips'] = euler(0, -8 - 7 * k, 0)
    f.root = np.array([0, .5 + .09 - f.j[0][1], 0])
    for side, s in (('l', 1), ('r', -1)):
        f.leg_to(side, [.09 * s, .26 + .17 * k, .47 + .22 * k], knee=(.03, 1, .3), yaw=5, pitch=18 - 30 * k)
    trunk_over(f, waist=(0, 6 - 2 * k, 0), chest=(0, 8 - 3 * k, 0), head=(4 * wave(t, 1, .2), 2 - 3 * k, 0))
    for side, s in (('l', 1), ('r', -1)):
        f.arm_to(side, [.24 * s, 1.13, .08], elbow=(.9, -1, -.2), palm=(-1, .1, .2))


@both('wheel', 32, seconds=1.9, note='in a wheelchair, pushing the rims')
def _(f, t):
    f.r['hips'] = euler(0, -8, 0)
    f.root = np.array([0, .50 + .085 - f.j[0][1] + .02, -.04])
    for side, k in (('l', 1), ('r', -1)):
        f.leg_to(side, [.09 * k, .19, .50], knee=(.03, 1, .4), yaw=5, pitch=-6)
    push = keys(t, (0, 0), (.42, 1), (.55, 1), (.9, 0))
    trunk_over(f, waist=(0, 6 + 5 * push, 0), chest=(0, 6 + 5 * push, 0), head=(0, 4, 0))
    a = keys(t, (0, -.42), (.42, .72), (.56, .8), (.9, -.42))
    off = keys(t, (0, 0), (.42, 0), (.66, .05), (.95, 0))
    for side, k in (('l', 1), ('r', -1)):
        f.arm_to(side, [(.31 + off) * k, .30 + (.27 + off) * np.cos(a) + .1, .04 + .27 * np.sin(a)], elbow=(.8, .2, -1), palm=(-1, -.3, .2))


@both('fish', 48, seconds=16, note='holding a rod and waiting, once in a while a little pull')
def _(f, t):
    pull = keys(t, (0, 0), (.55, 0), (.6, 1), (.66, .1), (.7, .8), (.78, 0))
    planted(f, (.012 * wave(t), -.018, -.01 - .02 * pull), yaw=8, left=(.14, .06), right=(-.13, -.10), out=(9, 18))
    trunk_over(f, waist=(-2, 3 - 3 * pull, 0), chest=(-2, 5 - 3 * pull, 0), head=(-6 + 9 * wave(t, 1, .2), 8 + 3 * wave(t, 2), 0))
    f.arm_to('r', [-.12, 1.10 + .05 * pull, .24 - .06 * pull], elbow=(.7, -1, -.6), palm=(-.8, -.3, .3))
    f.arm_to('l', [.03, 1.15 + .09 * pull, .43 - .05 * pull], elbow=(.6, -1, -.2), palm=(-.2, 1, .1))


@both('walk with cane', 32, stride=.98, note='short steps, a stick on the right')
def _(f, t):
    walk(f, t, stride=.98, wide=.07, out=12, turn_=3, drop=2, sway=.022, swing=7, bend=24, lean=9, look=8, bounce=.007, stance=.68, land=-7, leave=30, crouch=.02, chest_turn=3)
    # The stick goes with the left leg and stands as long as that leg does
    s = .98 * f.leg
    p = t % 1
    if p < .62:
        z, y = s * .62 * .45 - s * p, 0
    else:
        u = (p - .62) / .38
        z, y = -s * .62 * .55 + s * .62 * ease(u), .05 * np.sin(np.pi * u)
    hand = np.array([-.27, .84 + y, .10 + z * .62])
    f.arm_to('r', hand, elbow=(.4, -.6, -1), palm=(-.4, -1, .1))
    # The tip stays where it was put down while the hand goes over it
    tip = np.array([-.29, y, .12 + z])
    way = unit(hand + [-.02, -.02, .05] - tip)
    f.prop = np.stack([unit(np.cross(way, Z)), way, unit(np.cross(unit(np.cross(way, Z)), way))], 1), tip


@both('paddle', 32, seconds=3.4, note='in a kayak')
def _(f, t):
    f.r['hips'] = euler(4 * wave(t), -12, 0)
    f.root = np.array([0, .22 - f.j[0][1], 0])
    for side, k in (('l', 1), ('r', -1)):
        f.leg_to(side, [.13 * k, .1, .66], knee=(.2, 1, .1), yaw=12, pitch=-28)
    y = wave(t)
    trunk_over(f, waist=(14 * wave(t, 1, .22), 8, 0), chest=(16 * wave(t, 1, .22), 8, 0), head=(0, 4, 0))
    mid = np.array([0, .72, .42])
    way = unit(np.array([1, .75 * y, .55 * np.cos(2 * np.pi * t)]))
    f.arm_to('l', mid + way * .3, elbow=(.9, -1, -.3), palm=(0, -.4, 1))
    f.arm_to('r', mid - way * .3, elbow=(.9, -1, -.3), palm=(0, -.4, 1))


# ---- what the upper half does --------------------------------------------------------------------------------------------

def still(f, t, chest=(0, 0, 0), head=(0, 0, 0), waist=(0, 0, 0), breath=1.0):
    """Trunk of somebody who stands or sits; breathing lifts the shoulders by a few millimetres."""
    b = breath * wave(t, 4)
    f.r['hips'] = np.eye(3)
    f.root = np.zeros(3)
    trunk_over(f, waist=waist, chest=(chest[0], chest[1] - .5 * b, chest[2]), head=head)
    for s in 'lr':
        f.shrug(s, 1.2 * b, 0)


def hang(f, side, t, out=9, ahead=2, bend=17, shift=0.0):
    k = .0 if side == 'l' else .4
    f.arm_by(side, out + 1.0 * wave(t, 2, k), ahead + 2 * wave(t, 1, k + shift), bend + 3 * wave(t, 1, k), 22, palm=(-1, .05, -.3))
    f.wrist(side, 8, 0)


def pocket(f, side, t, deep=0.0):
    k = 1 if side == 'l' else -1
    f.arm_to(side, [.198 * k, .975 - deep + .003 * wave(t, 4), .052], elbow=(.42, -.3, -1), palm=(-1, 0, -.1))
    f.wrist(side, -6, 14)


@high('hang', 48, seconds=12, note='arms down, eyes wander')
def _(f, t):
    look = keys(t, (0, 0), (.2, 14), (.32, 14), (.5, -20), (.66, -18), (.85, 4))
    still(f, t, (.25 * look, 2, 0), (look, 3 + 2 * wave(t, 2), 1.5 * wave(t)))
    hang(f, 'l', t)
    hang(f, 'r', t)


@high('look', 48, seconds=15, note='one hand in the pocket, looking up at things')
def _(f, t):
    look = keys(t, (0, -10), (.22, -46), (.4, -42), (.56, 24), (.78, 38), (.9, 6))
    up = keys(t, (0, 2), (.22, -8), (.4, -12), (.56, 0), (.78, -10), (.9, 2))
    still(f, t, (.3 * look, 1, 0), (look, up, 0), (.12 * look, 0, 0))
    pocket(f, 'l', t)
    hang(f, 'r', t, 10, 3, 20)


@high('pockets', 40, seconds=13, note='both hands in the pockets, shoulders up a little')
def _(f, t):
    look = keys(t, (0, 5), (.3, 18), (.55, -16), (.8, -8))
    still(f, t, (.2 * look, 3, 0), (look, 4 + 2 * wave(t, 2), 0))
    for s in 'lr':
        f.shrug(s, 3, 2)
        pocket(f, s, t)


@high('crossed', 48, seconds=14, note='arms crossed, listening, a nod now and then')
def _(f, t):
    nod = max(0, wave(t, 6)) ** 2 * (np.sin(np.pi * np.clip((t - .3) / .35, 0, 1)))
    still(f, t, (3 * wave(t), -1, 0), (6 * wave(t, 1, .2), 4 + 7 * nod, 3 * wave(t, 1, .1)))
    for s in 'lr':
        f.shrug(s, 1, 9)
    f.arm_to('r', [.085, 1.235, .235], elbow=(1, -.9, -.05), palm=(-.3, -.2, -1))
    f.arm_to('l', [-.075, 1.265, .275], elbow=(1, -.9, -.05), palm=(-.4, -.3, -1))


@high('talk', 64, seconds=11, note='telling something, one hand helps')
def _(f, t):
    look = keys(t, (0, 0), (.25, 9), (.5, -8), (.75, 5))
    still(f, t, (.4 * look, 2, 0), (look, 2 + 3 * wave(t, 5) * (.4 + .6 * wave(t, 1) ** 2), 3 * wave(t, 2)))
    p = keys(t, (0, (-.24, 1.08, .22)), (.1, (-.22, 1.22, .34)), (.17, (-.30, 1.14, .36)), (.24, (-.18, 1.24, .32)), (.33, (-.33, 1.18, .34)), (.42, (-.23, 1.07, .25)),
             (.58, (-.22, 1.06, .22)), (.66, (-.17, 1.28, .33)), (.72, (-.24, 1.20, .38)), (.79, (-.16, 1.25, .36)), (.9, (-.25, 1.10, .26)))
    turn_ = keys(t, (0, (-1, 0, 0)), (.1, (-.4, .8, .1)), (.24, (-.7, .4, 0)), (.33, (-.1, 1, .2)), (.5, (-1, 0, 0)), (.66, (-.6, .6, 0)), (.79, (-.3, .9, .2)), (.92, (-1, .1, 0)))
    f.arm_to('r', p, elbow=(.5, -1, -.5), palm=turn_)
    hang(f, 'l', t, 9, 3, 24)


@high('laugh', 64, seconds=9, note='both hands, leaning back to laugh in between')
def _(f, t):
    l = np.sin(np.pi * np.clip((t - .62) / .26, 0, 1)) ** 1.5
    shake = l * wave(t, 18)
    still(f, t, (5 * wave(t), 1 - 7 * l + 1.2 * shake, 0), (7 * wave(t, 1, .1), 1 - 11 * l + 1.5 * shake, 4 * wave(t)), (2 * wave(t), -3 * l, 0))
    for side, k in (('l', .12), ('r', 0)):
        s = 1 if side == 'l' else -1
        p = keys(t, (0, (.21, 1.10, .24)), (.12, (.25, 1.22, .33)), (.2, (.18, 1.15, .34)), (.3, (.31, 1.24, .30)), (.42, (.20, 1.12, .31)), (.55, (.22, 1.17, .30)), (.7, (.16, 1.13, .21)), (.86, (.17, 1.12, .2)))
        q = keys(t + k, (0, (.21, 1.10, .24)), (.12, (.25, 1.22, .33)), (.2, (.18, 1.15, .34)), (.3, (.31, 1.24, .30)), (.42, (.20, 1.12, .31)), (.55, (.22, 1.17, .30)), (.7, (.16, 1.13, .21)), (.86, (.17, 1.12, .2)))
        p = p * .4 + q * .6
        f.arm_to(side, [p[0] * s, p[1], p[2]], elbow=(.6, -1, -.4), palm=(-.5, .7 - l, .1 - l))


@high('phone', 48, seconds=14, note='reading on the telephone')
def _(f, t):
    glance = keys(t, (0, 0), (.6, 0), (.67, 1), (.76, 1), (.84, 0))
    still(f, t, (-2, 6 - 3 * glance, 0), (-3 - 24 * glance, 27 - 25 * glance, 0))
    f.arm_to('r', [-.07, 1.205 + .004 * wave(t, 3), .295], elbow=(.45, -1, -.2), palm=(-.35, .75, -.65))
    f.wrist('r', 10, 0)
    tap = .008 * max(0, wave(t, 9)) * (1 - glance)
    f.arm_to('l', [.095, 1.165 + tap, .275], elbow=(.5, -1, -.3), palm=(-.7, .5, -.2))


@high('call', 40, seconds=12, note='telephone at the ear')
def _(f, t):
    look = keys(t, (0, 10), (.3, -14), (.6, -22), (.8, 6))
    still(f, t, (.4 * look, 2, 0), (look, 8 + 3 * wave(t, 2), -5))
    head = f.at('head')
    m = f.r['head']
    f.arm_to('r', head + m @ np.array([-.115, -.035, .035]), elbow=(.75, -1, .25), palm=(-1, .15, -.2))
    f.wrist('r', 14, 0)
    pocket(f, 'l', t)


@high('drink', 56, seconds=17, note='a cup in the right hand, a sip on the way round')
def _(f, t):
    sip = keys(t, (0, 0), (.42, 0), (.5, 1), (.58, 1), (.66, 0))
    look = keys(t, (0, 12), (.25, -12), (.5, 0), (.6, 0), (.8, 20))
    still(f, t, (.3 * look, 1 - 3 * sip, 0), (look, 2 - 12 * sip, 0))
    m = f.at('head') + f.r['head'] @ np.array([-.055, -.045, .185])
    p = np.array([-.17, 1.13, .29]) * (1 - sip) + m * sip
    f.arm_to('r', p, elbow=(.6 + .3 * sip, -1, -.2), palm=(-1, .05 - .35 * sip, .1))
    hang(f, 'l', t, 9, 4, 22)


@high('photo', 48, seconds=16, note='holding the telephone up for a picture')
def _(f, t):
    up = keys(t, (0, 1), (.66, 1), (.76, 0), (.9, 0))
    still(f, t, (0, -1 + 4 * (1 - up), 0), (2 * wave(t), 22 * (1 - up) - 3 * up, 0))
    for side, k in (('l', 1), ('r', -1)):
        a, b = np.array([.075 * k, 1.545, .42]), np.array([.07 * k, 1.21, .29])
        f.shrug(side, 5 * up, 8 * up)
        f.arm_to(side, a * up + b * (1 - up) + [0, .004 * wave(t, 3), 0], elbow=(.75, -1, -.1), palm=(-1, .1, -.45))


@high('point', 56, seconds=18, note='showing somebody something far away')
def _(f, t):
    p = keys(t, (0, 0), (.25, 0), (.34, 1), (.58, 1), (.68, 0))
    still(f, t, (10 * p, 1, 0), (16 * p - 10 * wave(t) * (1 - p), 2 - 6 * p, 0))
    a, b = np.array([-.46, 1.50 + .012 * wave(t, 5), .60]), np.array([-.26, 1.0, .10])
    f.shrug('r', 7 * p, 8 * p)
    f.arm_to('r', a * p + b * (1 - p), elbow=(.8, -1, -.4), palm=(-.9, -.3, 0))
    pocket(f, 'l', t)


@high('groove', 32, seconds=0, beats=2, note='elbows bent, hands swing across with the beat')
def _(f, t):
    s, b = wave(t), np.cos(4 * np.pi * t)
    still(f, t, (-13 * wave(t, 1, .1), 5 + 3 * b, 5 * s), (6 * s, 4 + 4 * b, -5 * s), (-6 * wave(t, 1, .1), 2, 4 * s), 0)
    for side, k in (('l', 1), ('r', -1)):
        a = k * s
        f.shrug(side, 4 + 3 * a, 4)
        f.arm_to(side, [.25 * k - .07 * s, 1.17 + .055 * a + .02 * b, .28 + .09 * wave(t, 1, .1) * k], elbow=(1, -.7, -.5), palm=(-.7, -.5, 0))


@high('hands up', 32, seconds=0, beats=4, note='arms above the head, from side to side')
def _(f, t):
    s = wave(t, 1)
    b = np.cos(8 * np.pi * t)
    still(f, t, (5 * s, -4, 7 * s), (4 * s, -9, 4 * s), (2 * s, -2, 5 * s), 0)
    for side, k in (('l', 1), ('r', -1)):
        f.shrug(side, 22, 0)
        f.arm_to(side, [.24 * k + .13 * s, 1.86 + .018 * b - .03 * s * k, .12], elbow=(1, .1, .3), palm=(-.4, 0, 1))


@high('clap', 32, seconds=0, beats=4, note='clapping on two and four')
def _(f, t):
    c = np.cos(4 * np.pi * (t - .25))
    gap = .035 + .11 * (.5 - .5 * c) ** 1.2
    still(f, t, (3 * wave(t), 2, 3 * wave(t)), (5 * wave(t), 2 + 3 * wave(t, 4), 3 * wave(t)), (0, 0, 2 * wave(t)), 0)
    for side, k in (('l', 1), ('r', -1)):
        f.arm_to(side, [gap * k, 1.285 + (.012 * k), .335], elbow=(.9, -1, -.1), palm=(-1, .1 * k, .1))


@high('push', 32, seconds=9, note='both hands on the handle of a stroller, 1.02 m high')
def _(f, t):
    still(f, t, (0, 5, 0), (6 * wave(t), 9 + 3 * wave(t, 2), 0), (0, 4, 0))
    for side, k in (('l', 1), ('r', -1)):
        f.arm_to(side, [.17 * k, 1.05, .37], elbow=(.6, -1, -.5), palm=(-.1, -1, .2))


@high('lead', 40, seconds=10, note='a dog on the lead: the right hand ahead of the hip')
def _(f, t):
    look = keys(t, (0, 0), (.3, 16), (.6, -8))
    still(f, t, (-3, 3, 0), (look, 7 + 3 * wave(t, 2), 0))
    f.arm_to('r', [-.27, 1.0 + .012 * wave(t, 3), .22 + .02 * wave(t, 2)], elbow=(.6, -1, -.6), palm=(-1, -.2, 0))
    hang(f, 'l', t, 9, 4, 20)


@high('strap', 40, seconds=12, note='one hand on the strap of a bag')
def _(f, t):
    look = keys(t, (0, 4), (.3, -14), (.6, 12))
    still(f, t, (.2 * look, 3, 0), (look, 4 + 2 * wave(t, 2), 0))
    f.arm_to('l', [.125, 1.30, .165], elbow=(.7, -1, .1), palm=(.2, -.2, -1))
    hang(f, 'r', t, 9, 3, 20)


@high('lap', 40, seconds=14, note='sitting, hands on the thighs')
def _(f, t):
    look = keys(t, (0, 0), (.3, 22), (.5, 18), (.7, -20), (.88, -12))
    still(f, t, (.2 * look, 6, 0), (look, 3 + 2 * wave(t, 2), 0), (0, 6, 0))
    f.arm_to('l', [.115, 1.045, .30], elbow=(.8, -1, -.4), palm=(-.3, -1, 0))
    f.arm_to('r', [-.085, 1.05, .285], elbow=(.8, -1, -.4), palm=(-.4, -1, 0))


@high('back', 40, seconds=16, note='sitting, one arm along the back of the bench')
def _(f, t):
    look = keys(t, (0, 20), (.35, 34), (.6, -6), (.85, 6))
    still(f, t, (6, -2, 0), (look, 0 + 2 * wave(t, 2), 0), (3, -3, 0))
    f.shrug('l', 6, -6)
    f.arm_to('l', [.62, 1.33, -.07], elbow=(.5, -1, -.6), palm=(0, -1, .3))
    f.arm_to('r', [-.13, 1.04, .27], elbow=(.8, -1, -.4), palm=(-.3, -1, 0))


@high('guitar', 32, seconds=0, beats=4, note='a street musician: left hand on the neck, right hand across the strings')
def _(f, t):
    b = wave(t, 4)
    still(f, t, (6 + 2 * wave(t), 5 + 1.5 * wave(t, 2), 2 * wave(t)), (12 + 6 * wave(t), 10 + 4 * np.cos(4 * np.pi * t), 3 * wave(t)), (2, 3, 0), 0)
    f.shrug('r', 2, 8)
    f.arm_to('r', [-.035, 1.10 + .034 * b, .275], elbow=(1, -.5, .1), palm=(-.1, -.2, -1))
    f.wrist('r', 20, 0)
    slide = keys(t, (0, 0), (.25, .05), (.5, 0), (.75, -.035))
    f.arm_to('l', [.46 + slide, 1.24 + slide * .35, .26], elbow=(.4, -1, .1), palm=(-.35, .75, -.5))


@high('horn', 32, seconds=0, beats=4, note='a saxophone')
def _(f, t):
    still(f, t, (4 * wave(t), -1 - 4 * wave(t, 1, .2), 2 * wave(t, 2)), (3 * wave(t), 6 - 5 * wave(t, 1, .2), 0), (0, -2, 0), 0)
    f.arm_to('l', [.07, 1.27, .29], elbow=(.8, -1, 0), palm=(-.7, .1, -.6))
    f.arm_to('r', [-.13, 1.04, .27], elbow=(.8, -1, -.3), palm=(-.8, .1, -.3))


@high('umbrella', 40, seconds=12, note='an umbrella in the right hand')
def _(f, t):
    look = keys(t, (0, 0), (.4, 12), (.7, -12))
    still(f, t, (0, 3, 0), (look, 7 + 2 * wave(t, 2), 0))
    f.arm_to('r', [-.155, 1.235, .215], elbow=(.4, -1, -.2), palm=(-1, 0, -.1))
    pocket(f, 'l', t)


@high('greet', 48, seconds=10, note='a wave to somebody across the street')
def _(f, t):
    p = keys(t, (0, 0), (.3, 0), (.38, 1), (.62, 1), (.72, 0))
    still(f, t, (-6 * p, 1, 0), (-14 * p + 8 * wave(t) * (1 - p), 1, 0))
    a = np.array([-.36 + .055 * wave(t, 10) * p, 1.72, .22])
    f.shrug('r', 10 * p, 0)
    f.arm_to('r', a * p + np.array([-.27, .96, .08]) * (1 - p), elbow=(1, -.6, 0), palm=(-.3, 0, 1) if p > .4 else None)
    hang(f, 'l', t)


@high('cold', 40, seconds=8, note='hands together in front of the mouth, shoulders high')
def _(f, t):
    r = .012 * wave(t, 8) * (.5 + .5 * wave(t))
    still(f, t, (2 * wave(t), 6, 0), (8 * wave(t, 1, .2), 12, 0), (0, 2, 0))
    for side, k in (('l', 1), ('r', -1)):
        f.shrug(side, 8, 10)
        f.arm_to(side, [.045 * k, 1.36 + r * k, .27], elbow=(.45, -1, 0), palm=(-1, .1, -.3))
