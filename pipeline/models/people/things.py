"""What people carry, push, ride and lead. Every thing is shaped in the pose in which it is used and then brought back to the
rest pose of the bone that holds it, so that it lies in the hand when the figure moves."""
from dataclasses import dataclass, replace

import numpy as np

from . import motion, skeleton as sk
from .heads import tube
from .mesh import Piece, join, smooth, solid, thin, tree
from .wardrobe import BAG, EXTRA, GLOW, HAIR, SHOES, SKIN, SOLE, UNDER

PROP, ROOT = 'prop', 'root'  # two more bones: a thing that a loop moves on its own, and the ground under the person
ALL = sk.BONES + [PROP, ROOT]
METAL, RUBBER = SHOES, SOLE  # zones that things borrow: a thing has colours of its own


def box(size, at=(0, 0, 0), axes=np.eye(3), round_=0.0):
    """A box; with `round_` its corners are cut."""
    s = np.asarray(size, float) / 2
    if not round_:
        p = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s
        f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
        p, f = p[np.array(f)].reshape(-1, 3), np.arange(36).reshape(-1, 3)
    else:
        from scipy.spatial import ConvexHull
        p = []
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1):
                    for k in range(3):
                        q = np.array([x, y, z]) * s
                        q[k] -= np.sign(q[k]) * round_
                        p.append(q)
        p = np.array(p)
        h = ConvexHull(p)
        f = h.simplices.copy()
        n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        turned = (n * p[f].mean(1)).sum(1) < 0
        f[turned] = f[turned][:, ::-1]
    return p @ np.asarray(axes).T + np.asarray(at), f


def thing(points, faces, bone, zone, paint=.5):
    share = np.zeros((len(points), len(ALL)))
    share[:, ALL.index(bone)] = 1
    p = Piece(np.asarray(points, float), np.asarray(faces), share, np.zeros((len(points), 3)), zone)
    p.paint[:] = paint
    return p


def ring(centre, axis, radius, thick, around=20, sides=4, bone=ROOT, zone=RUBBER):
    """A tyre."""
    a = motion.unit(np.cross(axis, (.12, .9, .3)))
    b = np.cross(axis, a)
    k = np.linspace(0, 2 * np.pi, around, endpoint=False)
    path = np.asarray(centre) + radius * (np.cos(k)[:, None] * a + np.sin(k)[:, None] * b)
    out = path - np.asarray(centre)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    q = np.arange(sides) * 2 * np.pi / sides
    p = (path[:, None] + thick * (np.cos(q)[None, :, None] * out[:, None] + np.sin(q)[None, :, None] * np.asarray(axis, float)[None, None])).reshape(-1, 3)
    f = []
    for i in range(around):
        for j in range(sides):
            c, d, e, g = i * sides + j, i * sides + (j + 1) % sides, ((i + 1) % around) * sides + j, ((i + 1) % around) * sides + (j + 1) % sides
            f += [(c, d, g), (c, g, e)]
    return thing(p, f, bone, zone)


def rod(path, radius, bone=ROOT, zone=METAL, sides=4, paint=.5):
    p, f = tube(path, radius, sides)
    return thing(p, f, bone, zone, paint)


def held(piece, figure, bone):
    """From the pose of the figure back to the rest pose of the bone."""
    if bone in (PROP, ROOT):
        return replace(piece, share=thing(piece.points, piece.faces, bone, 0).share)
    r, at, j = figure.r[bone], figure.at(bone), figure.of(bone)
    p = (piece.points - at) @ r + j
    return replace(piece, points=p, normals=piece.normals @ r, share=thing(p, piece.faces, bone, 0).share)


def pose(joints, low, high=None, t=0.0):
    by = {c.name: c for c in motion.CLIPS}
    if high:
        return motion.together(joints, by[low], t, by[high], t)
    f = motion.Figure(joints)
    by[low].make(f, t)
    return f


def palm(f, side):
    """Middle of the hand, the way the fingers point, and the way the palm looks."""
    k = 1 if side == 'l' else -1
    d0 = motion.unit(f.of(f'hand.{side}') - f.of(f'fore.{side}'))
    rest = np.array([-.55 * k, -.8, -.1])
    rest = motion.unit(rest - d0 * (rest @ d0))
    r = f.r[f'hand.{side}']
    return f.at(f'hand.{side}') + r @ (d0 * .085 + rest * .03), r @ d0, r @ rest


def telephone(j):
    f = pose(j, 'stand', 'phone', .1)
    at, along, look = palm(f, 'r')
    axes = np.stack([np.cross(along, look), along, look], 1)
    body = box((.073, .150, .008), at + look * .008, axes)
    n = axes[:, 2]
    glass = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * [.033, .070]
    glass = at + look * .0125 + glass @ axes[:, :2].T
    screen = thing(glass, [(0, 1, 2), (0, 2, 3)], 'hand.r', GLOW)
    screen = replace(screen, normals=np.tile(n, (4, 1)))
    return held(join([thing(*body, 'hand.r', EXTRA), screen]), f, 'hand.r')


def camera(j):
    """The telephone held up with both hands."""
    f = pose(j, 'stand wide', 'photo', .1)
    a, _, _ = palm(f, 'r')
    b, _, _ = palm(f, 'l')
    at = (a + b) / 2 + [0, .02, .01]
    body = box((.150, .073, .008), at)
    glass = np.array([(-.07, -.033, 0), (-.07, .033, 0), (.07, .033, 0), (.07, -.033, 0)]) + at - [0, 0, .0045]
    screen = replace(thing(glass, [(0, 1, 2), (0, 2, 3)], 'hand.r', GLOW), normals=np.tile([0, 0, -1.0], (4, 1)))
    return held(join([thing(*body, 'hand.r', EXTRA), screen]), f, 'hand.r')


def cup(j):
    f = pose(j, 'stand', 'drink', .1)
    at, _, look = palm(f, 'r')
    at = at + look * .025
    k = np.array([[0, -.060, 0], [0, -.058, 0], [0, .062, 0], [0, .066, 0]])
    p, q = tube(at + k, [.028, .030, .041, .042], 8)
    return held(thing(p, q, 'hand.r', EXTRA, .6), f, 'hand.r')


def umbrella(j):
    f = pose(j, 'stand', 'umbrella', .1)
    at, _, _ = palm(f, 'r')
    head = f.at('head')
    top = np.array([head[0] * .3 + at[0] * .3, head[1] + .47, head[2] + .05])
    way = motion.unit(top - at)
    stick = rod([at - way * .10, at + way * .02, top + way * .05], [.011, .008, .006], 'chest', SHOES, 4, .3)
    side = motion.unit(np.cross(way, (0, 0, 1)))
    ahead = np.cross(side, way)
    k = np.arange(8) * np.pi / 4
    pts, faces = [top], []
    for r, down in ((.27, .055), (.52, .19)):
        pts += [top + r * (np.cos(a) * side + np.sin(a) * ahead) - way * down for a in k]
    # Between the ribs the edge is drawn up
    pts += [top + .47 * (np.cos(a + np.pi / 8) * side + np.sin(a + np.pi / 8) * ahead) - way * .168 for a in k]
    for i in range(8):
        n = (i + 1) % 8
        faces += [(0, 1 + n, 1 + i), (1 + i, 1 + n, 17 + i), (1 + i, 17 + i, 9 + i), (1 + n, 9 + n, 17 + i)]
    return held(join([thing(pts, faces, 'chest', EXTRA, .5), stick]), f, 'chest')


def stick(j):
    """A walking stick stands by itself; its loop moves it."""
    p, q = tube([[0, -.02, 0], [0, .80, 0]], [.010, .012], 5)
    grip = tube([[0, .80, -.035], [0, .812, .02], [0, .808, .075]], [.011, .014, .012], 5)
    return join([thing(p, q, PROP, SHOES, .5), thing(*grip, PROP, SHOES, .6)])


# Where a dog at heel walks beside its owner: to the right and ahead of the middle, metres. people.trips.ts has the same numbers
HEEL = (.50, .45)


def lead(j, size):
    """The lead of a dog: a loop round the hand, and a slack band down to the collar of a dog of some size, .8 or 1.06."""
    f = pose(j, 'walk', 'lead', .1)
    at, along, _ = palm(f, 'r')
    end = np.array([-HEEL[0], .600 * size, HEEL[1] + .262 * size])
    t = np.linspace(0, 1, 9)[:, None]
    path = at * (1 - t) + end * t - [0, .30, 0] * t * (1 - t)
    side = motion.unit(np.cross(end - at, (0, 1, 0)))
    pts = np.concatenate([path - side * .011, path + side * .011])
    n = len(path)
    faces = [q for i in range(n - 1) for q in ((i, i + 1, i + n), (i + 1, i + 1 + n, i + n))]
    share = np.zeros((2 * n, len(ALL)))
    share[:, ALL.index('hand.r')] = np.tile(1 - t[:, 0], 2)
    share[:, ALL.index(ROOT)] = np.tile(t[:, 0], 2)
    # The rest position from which both bones together bring a point to its place
    r, home, own = f.r['hand.r'], f.at('hand.r'), f.of('hand.r')
    rest = np.array([np.linalg.solve(w * r + (1 - w) * np.eye(3), p - w * (home - r @ own)) for p, w in zip(pts, share[:, ALL.index('hand.r')])])
    band = Piece(rest, np.array(faces), share, np.zeros_like(rest), BAG)
    band.paint[:] = .35
    k = np.linspace(0, 2 * np.pi, 9)[:-1]
    ring_ = at + along * .02 - np.array([0, .070, 0]) + np.stack([0 * k, .075 * np.cos(k), .032 * np.sin(k)], 1)
    loop = np.concatenate([ring_ - [.011, 0, 0], ring_ + [.011, 0, 0]])
    m = len(ring_)
    round_ = [q for i in range(m) for q in ((i, (i + 1) % m, i + m), ((i + 1) % m, (i + 1) % m + m, i + m))]
    return join([band, held(thing(loop, round_, 'hand.r', BAG, .35), f, 'hand.r')])


def on_skin(points, skin, off):
    from mathutils import Vector
    where = tree(skin.points, skin.faces)
    out = []
    for p in points:
        at, n, _, _ = where.find_nearest(Vector(p))
        out.append(np.array(at) + np.array(n) * off)
    return np.array(out)


def strap(path, skin, width=.032, off=.022, bone='chest', zone=BAG):
    """A band that lies on the body."""
    p = on_skin(path, skin, off)
    d = np.gradient(p, axis=0)
    n = on_skin(path, skin, off + .05) - p
    side = np.cross(d, n)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    pts = np.concatenate([p - side * width / 2, p + side * width / 2])
    m = len(p)
    f = [q for i in range(m - 1) for q in ((i, i + 1, i + m), (i + 1, i + 1 + m, i + m))]
    return thing(pts, f, bone, zone, .4)


def backpack(body):
    j = body.joints
    c, n = j[sk.INDEX['chest']], j[sk.INDEX['neck']]
    s = (n[1] - c[1]) / .354
    skin = body.skin
    back = skin.points[(np.abs(skin.points[:, 0]) < .06) & (np.abs(skin.points[:, 1] - c[1] - .08) < .05)][:, 2].min()
    mid = np.array([0, c[1] + .045 * s, back - .095 * s])
    big = box((.30 * s, .43 * s, .165 * s), mid, round_=.05 * s)
    pocket = box((.23 * s, .20 * s, .07 * s), mid + [0, -.09 * s, -.095 * s], round_=.025 * s)
    p, f = solid(np.concatenate([big[0], pocket[0]]), np.concatenate([big[1], pocket[1] + len(big[0])]), .014, 4)
    bag = thin(thing(p, f, 'chest', BAG), 150, own=.3)
    out = [bag]
    for k in (1, -1):
        path = np.array([[.075, .26, -.12], [.080, .325, -.04], [.085, .315, .05], [.095, .22, .13], [.12, .09, .12], [.17, -.04, .03], [.14, -.10, -.09]]) * s
        path[:, 0] *= k
        out.append(strap(c + path, skin))
    return join(out)


def shoulder_bag(body):
    """On the left shoulder, under the arm."""
    j = body.joints
    c, n = j[sk.INDEX['chest']], j[sk.INDEX['neck']]
    s = (n[1] - c[1]) / .354
    mid = c + np.array([.215, -.20, .0]) * s
    p, f = box((.10 * s, .24 * s, .33 * s), mid, round_=.03 * s)
    a = strap(c + np.array([[.21, -.09, .09], [.19, .06, .13], [.155, .20, .10], [.150, .285, .03], [.155, .22, -.07], [.19, .06, -.11], [.21, -.09, -.09]]) * s, body.skin, .026)
    return join([thing(p, f, 'chest', BAG), a])


def guitar(j):
    f = pose(j, 'stand', 'guitar', .1)
    at, _, _ = palm(f, 'r')
    left, _, _ = palm(f, 'l')
    way = motion.unit(left - at)
    face = motion.unit(np.cross(way, np.cross((.15, .1, 1), way)))
    up = np.cross(face, way)
    mid = at - way * .03 - face * .045
    k = np.linspace(0, 2 * np.pi, 22, endpoint=False)
    r = .165 + .035 * np.cos(2 * k) - .012 * np.cos(k)
    edge = np.stack([np.cos(k) * r * 1.18, np.sin(k) * r * (1 - .06 * np.cos(k))], -1)
    front = mid + edge[:, :1] * way + edge[:, 1:] * up + face * .045
    back = front - face * .09
    m = len(k)
    pts = np.concatenate([front, back, [mid + face * .047], [mid - face * .047]])
    q = [x for i in range(m) for x in ((2 * m, i, (i + 1) % m), (2 * m + 1, m + (i + 1) % m, m + i), (i, m + i, (i + 1) % m), ((i + 1) % m, m + i, m + (i + 1) % m))]
    neck = box((.60, .045, .022), mid + way * .47 + face * .05, np.stack([way, up, face], 1))
    head = box((.15, .07, .018), mid + way * .82 + face * .043, np.stack([way, up, face], 1))
    hole = [mid + face * .049 + .045 * (np.cos(a) * way + np.sin(a) * up) + way * .05 for a in np.arange(7) * 2 * np.pi / 7]
    return held(join([thing(pts, q, 'chest', EXTRA, .5), thing(*neck, 'chest', SHOES, .3), thing(*head, 'chest', SHOES, .3), thing(hole, [(0, i, i + 1) for i in range(1, 6)], 'chest', SHOES, .05)]), f, 'chest')


def saxophone(j):
    f = pose(j, 'stand', 'horn', .1)
    l, _, _ = palm(f, 'l')
    r, _, _ = palm(f, 'r')
    mouth = f.at('head') + f.r['head'] @ np.array([0, -.045, .15])
    path = [mouth, mouth + [.0, .035, .07], mouth + [-.005, .0, .13], l + [-.02, .01, .02], r + [.03, 0, .02], r + [.04, -.13, .0], r + [.045, -.20, .05], r + [.045, -.16, .12], r + [.05, .0, .16], r + [.055, .06, .18]]
    return held(rod(path, [.006, .008, .012, .017, .022, .028, .034, .040, .050, .072], 'chest', EXTRA, 7, .7), f, 'chest')


def fishing_rod(j):
    f = pose(j, 'fish', None, .1)
    a, _, _ = palm(f, 'r')
    b, _, _ = palm(f, 'l')
    way = motion.unit(b - a + [0, .06, 0])
    pole = rod([a - way * .28, a, b, b + way * .8, b + way * 1.7 + [0, -.05, 0]], [.014, .013, .012, .006, .003], 'hand.r', SHOES, 4, .3)
    reel = thing(*box((.035, .06, .05), (a + b) / 2 - [0, .045, 0]), 'hand.r', EXTRA)
    return held(join([pole, reel]), f, 'hand.r')


def stroller(scale=1.0):
    parts_ = []
    for k in (1, -1):
        parts_ += [rod([[.21 * k, 1.03, .42], [.22 * k, .80, .55], [.23 * k, .32, 1.02], [.23 * k, .12, 1.18]], .011), rod([[.22 * k, .78, .56], [.24 * k, .42, .66], [.25 * k, .13, .62]], .010),
                   ring((.25 * k, .125, .62), (1, 0, 0), .115, .014, 12, 4), ring((.20 * k, .085, 1.18), (1, 0, 0), .075, .014, 10, 4)]
    parts_.append(rod([[-.21, 1.03, .42], [0, 1.035, .40], [.21, 1.03, .42]], .016, zone=RUBBER))
    # Seat and hood in one shell
    seat = box((.36, .05, .34), (0, .47, .84), motion.euler(0, -8, 0), .02)
    back = box((.36, .46, .05), (0, .68, .68), motion.euler(0, 28, 0), .02)
    # Hoops from behind the head to over the knees, turning about a point beside the head, with cloth between them and at the sides
    hood, f, turn_ = [], [], np.radians([118, 96, 72, 48, 26])
    for a in turn_:
        for x, r in ((-.195, .235), (-.17, .285), (0, .305), (.17, .285), (.195, .235)):
            hood.append([x, .745 + r * np.sin(a), .745 + r * np.cos(a)])
    for i in range(len(turn_) - 1):
        for c in range(4):
            q = i * 5 + c
            f += [(q, q + 1, q + 5), (q + 1, q + 6, q + 5)]
    for x in (-.195, .195):
        k = len(hood)
        hood.append([x, .745, .745])
        for i in range(len(turn_) - 1):
            a, b = i * 5 + (0 if x < 0 else 4), i * 5 + (5 if x < 0 else 9)
            f.append((k, a, b) if x < 0 else (k, b, a))
    parts_ += [thing(*seat, ROOT, EXTRA), thing(*back, ROOT, EXTRA), thing(hood, f, ROOT, EXTRA, .45)]
    # Somebody small under a blanket, knees over the edge of the seat
    from .heads import tube as t
    child = [thing(*t([[0, .52, .80], [0, .58, .77], [0, .66, .735], [0, .735, .715]], [.070, .082, .078, .045], 8), ROOT, UNDER, .35)]
    child.append(thing(*t([[0, .52, .77], [0, .555, .84], [0, .555, .93], [0, .52, 1.00], [0, .43, 1.03]], [.05, .092, .088, .080, .055], 9), ROOT, BAG, .55))
    child.append(thing(*t([[0, .745, .715], [0, .775, .735], [0, .830, .745], [0, .872, .735]], [.030, .058, .062, .040], 8), ROOT, SKIN, 0))
    child.append(thing(*t([[0, .800, .700], [0, .845, .705], [0, .885, .715], [0, .905, .720]], [.050, .064, .052, .015], 8), ROOT, HAIR, .3))
    basket = thing(*box((.34, .10, .34), (0, .27, .80), round_=.02), ROOT, BAG, .3)
    return join([*parts_, *child, basket])


def wheelchair():
    out = []
    for k in (1, -1):
        x = .285 * k
        out += [ring((x, .305, .03), (1, 0, 0), .29, .016, 20, 4), ring((x + .02 * k, .305, .03), (1, 0, 0), .255, .007, 16, 3, zone=METAL),
                ring((.215 * k, .075, .47), (1, 0, 0), .065, .014, 9, 4),
                rod([[.225 * k, .93, -.20], [.225 * k, .90, -.12], [.225 * k, .48, -.10], [.225 * k, .46, .36], [.215 * k, .20, .52], [.20 * k, .12, .60]], .012),
                rod([[.235 * k, .68, -.11], [.24 * k, .70, .02], [.24 * k, .69, .28], [.235 * k, .46, .32]], .013), rod([[.215 * k, .46, .36], [.215 * k, .10, .46]], .010)]
        for a in np.arange(5) * 2 * np.pi / 5:
            out.append(rod([[x, .305, .03], [x, .305 + .275 * np.cos(a), .03 + .275 * np.sin(a)]], .0035, sides=3))
        out.append(thing(*box((.13, .02, .20), (.09 * k, .11, .58), motion.euler(0, -8, 0)), ROOT, RUBBER))
    out += [thing(*box((.42, .05, .42), (0, .475, .12), round_=.015), ROOT, BAG, .3), thing(*box((.40, .42, .03), (0, .72, -.11), motion.euler(0, -4, 0), .012), ROOT, BAG, .3)]
    return join(out)


def bicycle():
    """An ordinary city bike; the crank turns with the feet."""
    out = [ring((0, .34, .62), (1, 0, 0), .325, .018, 24, 4), ring((0, .34, -.45), (1, 0, 0), .325, .018, 24, 4)]
    crank, saddle, head, back, front = np.array([0, .29, .06]), np.array([0, .93, -.17]), np.array([0, .88, .38]), np.array([0, .34, -.45]), np.array([0, .34, .62])
    low = np.array([0, .74, .43])
    out += [rod([crank, saddle - [0, .05, -.016]], .015), rod([crank, low], .017), rod([[0, .80, -.12], head], .014), rod([head + [0, .06, -.02], low], .018),
            rod([[.055, .34, -.45], [.03, .30, -.1], crank], .009), rod([[-.055, .34, -.45], [-.03, .30, -.1], crank], .009), rod([[.05, .34, -.45], [0, .80, -.12]], .008), rod([[-.05, .34, -.45], [0, .80, -.12]], .008),
            rod([low, [.05, .62, .47], [.055, .34, .62]], .010), rod([low, [-.05, .62, .47], [-.055, .34, .62]], .010),
            rod([[.32, 1.035, .40], [.25, 1.05, .44], [.05, 1.03, .42], [0, 1.02, .40], [-.05, 1.03, .42], [-.25, 1.05, .44], [-.32, 1.035, .40]], .012, zone=RUBBER), rod([head + [0, .05, -.02], [0, 1.02, .40]], .012)]
    out.append(thing(*box((.15, .055, .26), (0, .955, -.18), round_=.03), ROOT, RUBBER, .3))
    for k in range(10):
        a = k * 2 * np.pi / 10
        for c in (front, back):
            out.append(rod([c, c + .31 * np.array([0, np.cos(a), np.sin(a)])], .0022, sides=3, paint=.8))
    # Crank and pedals around the axle, the left one up
    out += [rod([[.075, 0, 0], [.08, .17, 0]], .011, PROP, sides=4), rod([[-.075, 0, 0], [-.08, -.17, 0]], .011, PROP, sides=4), ring((.055, 0, 0), (1, 0, 0), .08, .006, 12, 3, PROP, METAL)]
    out += [thing(*box((.09, .022, .085), (.125, .17, 0)), PROP, RUBBER), thing(*box((.09, .022, .085), (-.125, -.17, 0)), PROP, RUBBER)]
    return join(out)


# ---- a dog ----------------------------------------------------------------------------------------------------------------

# Borrowed slots: the body is the hips, head and neck the trunk, the four legs have an upper and a lower half
DOG = {'hips': (0, .47, 0), 'trunk': (0, .55, .21), 'thigh.l': (.066, .43, .17), 'shin.l': (.066, .245, .150), 'foot.l': (-.066, .43, .17), 'toe.l': (-.066, .245, .150),
       'thigh.r': (.062, .43, -.19), 'shin.r': (.062, .26, -.225), 'foot.r': (-.062, .43, -.19), 'toe.r': (-.062, .26, -.225), PROP: (0, .53, -.28)}


def dog():
    """A dog of middle size and of no particular breed, something of a retriever in it, shoulders 55 cm high."""
    j = {k: np.array(v, float) for k, v in DOG.items()}
    pieces = []

    def add(path, radius, bone, sides=7):
        p, f = tube(path, radius, sides)
        pieces.append((p, f, bone))

    # Barrel and keel of the chest, neck, skull and muzzle
    add([[0, .49, .315], [0, .485, .265], [0, .462, .17], [0, .458, .03], [0, .478, -.11], [0, .488, -.22], [0, .482, -.295]], [.05, .088, .108, .103, .088, .086, .048], 'hips', 10)
    add([[0, .425, .245], [0, .385, .15], [0, .392, .03], [0, .43, -.09]], [.05, .078, .068, .045], 'hips', 8)
    add([[0, .505, .205], [0, .588, .285], [0, .665, .338]], [.098, .082, .068], 'trunk', 9)
    add([[0, .700, .322], [0, .714, .362], [0, .702, .412]], [.048, .070, .060], 'trunk', 9)
    add([[0, .690, .405], [0, .674, .448], [0, .664, .500], [0, .662, .532]], [.052, .041, .034, .024], 'trunk', 7)
    for k in (1, -1):
        add([[.046 * k, .760, .345], [.068 * k, .742, .348], [.083 * k, .695, .360], [.080 * k, .650, .370]], [.012, .022, .022, .009], 'trunk', 5)
    for side, k in (('l', 1), ('r', -1)):
        upper, lower = ('thigh.l', 'shin.l') if k > 0 else ('foot.l', 'toe.l')
        add([[.058 * k, .475, .18], [.074 * k, .385, .155], [.070 * k, .30, .145], j[lower]], [.066, .060, .042, .034], upper, 6)
        add([j[lower], [.066 * k, .13, .160], [.066 * k, .045, .160], [.066 * k, .026, .185], [.066 * k, .020, .215]], [.034, .028, .027, .032, .022], lower, 6)
        upper, lower = ('thigh.r', 'shin.r') if k > 0 else ('foot.r', 'toe.r')
        add([[.052 * k, .475, -.20], [.068 * k, .39, -.175], [.070 * k, .315, -.165], j[lower]], [.082, .074, .052, .035], upper, 6)
        add([j[lower], [.062 * k, .175, -.268], [.062 * k, .09, -.250], [.062 * k, .042, -.238], [.062 * k, .025, -.21], [.062 * k, .020, -.18]], [.035, .027, .024, .027, .032, .022], lower, 6)
    add([[0, .515, -.27], [0, .545, -.35], [0, .60, -.43], [0, .665, -.475], [0, .70, -.485]], [.034, .026, .021, .014, .006], PROP, 6)
    names = [b for _, _, b in pieces]
    total = np.concatenate([p for p, _, _ in pieces])
    start = np.cumsum([0] + [len(p) for p, _, _ in pieces])
    points, faces = solid(total, np.concatenate([f + s for (_, f, _), s in zip(pieces, start)]), .012, 3)
    # Every point follows the parts near it
    far = np.stack([np.linalg.norm(points[:, None] - p[None], axis=2).min(1) for p, _, _ in pieces], 1)
    w = np.exp(-(far - far.min(1, keepdims=True)) / .012)
    order = list(DOG)
    share = np.zeros((len(points), len(order)))
    for i, b in enumerate(names):
        share[:, order.index(b)] += w[:, i]
    share /= share.sum(1, keepdims=True)
    return Piece(points, faces, share, np.zeros_like(points), SKIN), order, np.array([j[b] for b in order])
