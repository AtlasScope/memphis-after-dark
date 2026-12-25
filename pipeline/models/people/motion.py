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
    for side, (at, pitch, toe) in feet.items():
        f.leg_to(side, at + [root[0] * 0, 0, 0], pitch=pitch, toe=toe, yaw=out, knee=(.02, 0, 1))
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
    for side, (at, pitch, toe) in feet.items():
        f.leg_to(side, at, pitch=pitch, toe=toe, yaw=4)
    for side, k in (('l', -1), ('r', 1)):
        a = k * c
        f.shrug(side, 2, 5 * a)
        f.arm_by(side, 12, -8 + swing * a, 88 + 10 * a, 34, palm=(-1, .1, 0))


@both('jog', 32, stride=2.35, note='2.4 to 3 metres a second')
def _(f, t): run(f, t, 2.35, 8, 26, .40, .028, .22)


@both('run', 32, stride=3.1, note='a trained runner')
def _(f, t): run(f, t, 3.1, 10, 36, .32, .034, .36, sink=.055)
