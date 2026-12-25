"""Heads and what grows or sits on them. Faces are modelled planes, not portraits: nobody in this city is a real person."""
from dataclasses import replace

import numpy as np

from . import makehuman as mh, skeleton as sk
from .mesh import Piece, carry, join, keep, parts, patch, rays, seen, smooth, solid, split, thin, tree, weld
from .wardrobe import EXTRA, EYE, HAIR, SKIN, Body, flat, ramp, relax, reshape, wear

EYES = [(14598, 14670), (14670, 14742)]
# Low meshes drawn by hand by the MakeHuman community: their loops run around eyes and lips, which no computer finds
LOW = {'man': 'body_male1591', 'woman': 'body_female1605', 'child': 'body_female1605'}


def lids(raw, shut):
    out = raw.copy()
    for s in ('left', 'right'):
        index, move = mh.target(f'expression/units/african/eye-{s}-closure')
        out[index] += move * shut
    return out


class Head:
    """The head of another person on the neck of `body`. The cut lies inside the collar and is the same for all."""

    def __init__(self, body: Body, shut=.4, extra=(), **dial):
        points = mh.ground(lids(mh.body(**dial, extra=extra), shut))
        neck, top = sk.INDEX['neck'], sk.INDEX['head']
        points = points + body.joints[neck] - sk.joints(points)[neck]
        whole = mh.ground(lids(body.raw, shut))
        up = body.joints[top] - body.joints[neck]
        # From the middle of the neck to the jaw the one turns into the other
        mix = ramp((whole - body.joints[neck]) @ up / (up @ up), .15, .85)[:, None]
        points = whole * (1 - mix) + points * mix
        self.body, self.points = body, points
        skin = body.skin
        self.fine = replace(skin, points=points[:13380], normals=smooth(points[:13380], skin.faces))
        self.fine = keep(self.fine, (np.abs(points[:13380, 0]) < .15)[skin.faces].all(1) & (body.collar(points[:13380])[skin.faces] > -.25).all(1))
        self.eye = points[slice(*EYES[0])].mean(0)
        self.mouth = points[14590:14598].mean(0)
        front = self.fine.points[np.abs(self.fine.points[:, 0]) < .004]
        self.mouth[2] = front[np.abs(front[:, 1] - self.mouth[1]) < .012][:, 2].max()
        self.chin = front[(front[:, 2] > self.eye[2] - .035) & (front[:, 1] < self.mouth[1]) & (front[:, 1] > self.mouth[1] - .075)][:, 1].min()
        self.top = points[:13380, 1].max()
        self.middle = np.array([0, self.eye[1] + .03, self.eye[2] - .085])
        self.line = self.hairline(self.fine)

    def follow(self, points):
        """Neck and head share the skin between them; shoulders and chest do not pull at it."""
        neck, top = sk.INDEX['neck'], sk.INDEX['head']
        up = self.body.joints[top] - self.body.joints[neck]
        share = np.zeros((len(points), len(sk.BONES)))
        share[:, neck] = 1 - ramp((points - self.body.joints[neck]) @ up / (up @ up), .1, .9)
        share[:, top] = 1 - share[:, neck]
        return share

    def hairline(self, piece):
        """How far a point of the head lies inside the hairline, from 0 to 1."""
        crop = wear(self.body, 'hair_culturalibre_hair_02', None, HAIR)
        move = self.eye - self.body.eye
        hit = np.isfinite(rays(tree(crop.points + move, crop.faces), piece.points - piece.normals * .004, piece.normals, .035)).astype(float)
        return even(piece, hit, 5)

    def face(self):
        """Skin and eyes in few triangles, with the light of the fine head."""
        name = LOW[self.body.name]
        points = mh.fit(name, self.points * 10) / 10
        faces, _, _ = mh.faces(f'proxies/{name}')
        points, faces, _ = weld(points, faces)
        p = Piece(points, faces, np.zeros((len(points), len(sk.BONES))), np.zeros((len(points), 3)), SKIN)
        p = split(keep(p, (np.abs(points[:, 0]) < .15)[faces].all(1)), self.body.collar(keep(p, (np.abs(points[:, 0]) < .15)[faces].all(1)).points) + .012)
        p = patch(seen(p, least=5), lambda c: np.linalg.norm(c - self.mouth) < .035)
        q = carry(replace(self.fine, paint=self.line), p.points, p.faces)
        # Between the lips the fine head looks into the mouth, there the few triangles know better
        near = np.exp(-(np.linalg.norm(q.points - self.mouth, axis=1) / .026) ** 2)[:, None]
        n = q.normals * (1 - near) + smooth(q.points, q.faces) * near
        middle = q.points[q.faces].mean(1)
        for a, b in EYES:
            ball = self.points[a:b]
            away = np.linalg.norm(middle - ball.mean(0), axis=1)
            q.zones[away < np.linalg.norm(ball - ball.mean(0), axis=1).mean() * 1.03] = EYE
        return replace(q, normals=n / np.linalg.norm(n, axis=1, keepdims=True), share=self.follow(q.points))

    def grown(self, height, zone=HAIR, floor=.2, rough=0.0, size=.02):
        """Hair that stands off the scalp by a height, a number or a function of the points."""
        p = self.fine
        t = ramp(self.line, floor, .75)
        h = height(p.points) if callable(height) else height
        points = p.points + p.normals * (h * t)[:, None]
        if rough:
            points += p.normals * (rough * t * lumps(points / size))[:, None]
        out = keep(replace(p, points=points, zones=np.full(len(p.faces), zone)), (t[p.faces].max(1) > 0))
        out = replace(out, normals=smooth(out.points, out.faces))
        return replace(out, share=only(len(out.points), 'head'))

    def worn(self, name, zone=HAIR, triangles=320, own=.2):
        """Hair or a hat from the wardrobe: only the outer layer, made light."""
        p = wear(self.body, name, None, zone)
        p = replace(p, points=p.points + self.eye - self.body.eye + p.normals * (.004 if zone == HAIR else 0))
        p = seen(p, [self.fine], 26)
        label = parts(p.faces, len(p.points))
        big = np.bincount(label) > 12
        p = keep(p, big[label])
        out = thin(replace(p, normals=smooth(p.points, p.faces)), triangles, own=own)
        return replace(out, share=hang(self.body, out.points) if zone == HAIR else only(len(out.points), 'head'))

    def ball(self, size, zone=HAIR, rough=.006):
        """An afro: hair that grows to the same distance from the middle of the head everywhere."""
        p = self.fine
        t = ramp(self.line, .15, .7)
        m = self.middle + [0, .012, -.012]
        v = p.points - m
        far = np.linalg.norm(v, axis=1, keepdims=True)
        goal = m + v / far * (size + rough * lumps(p.points / .03))[:, None] * [.98, 1.0, 1.02]
        points = np.where(np.linalg.norm(goal - m, axis=1, keepdims=True) > far, p.points + (goal - p.points) * t[:, None], p.points)
        out = keep(replace(p, points=points, zones=np.full(len(p.faces), zone)), t[p.faces].max(1) > 0)
        return replace(out, normals=smooth(out.points, out.faces), share=only(len(out.points), 'head'))


def only(count, bone):
    share = np.zeros((count, len(sk.BONES)))
    share[:, sk.INDEX[bone]] = 1
    return share


def hang(body, points):
    """Long hair follows the head down to the neck, below that it lies on the shoulders."""
    neck, head, chest = (sk.INDEX[b] for b in ('neck', 'head', 'chest'))
    y0, y1 = body.joints[neck][1], body.joints[head][1]
    t = ramp(points[:, 1], y1 - .02, y0 - .1)
    share = np.zeros((len(points), len(sk.BONES)))
    share[:, head] = 1 - t
    share[:, neck] = t * (1 - ramp(points[:, 1], y0, y0 - .16))
    share[:, chest] = 1 - share[:, head] - share[:, neck]
    return share


def even(piece, value, rounds):
    """Lets a number per point run into its neighbours."""
    f = piece.faces
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    n = np.maximum(np.bincount(e[:, 0], minlength=len(value)), 1)
    for _ in range(rounds):
        m = np.bincount(e[:, 0], value[e[:, 1]], len(value))
        value = .5 * value + .5 * m / n
    return value


def lumps(p):
    """Smooth noise in space, about -1 to 1, the same every time."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = np.zeros(len(p))
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2])
        k = i + o
        h = (k[:, 0] * 374761393 + k[:, 1] * 668265263 + k[:, 2] * 1274126177) & 0xffffffff
        h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
        out += np.prod(np.where(o, f, 1 - f), 1) * (h / 2 ** 31 - 1)
    return out


def tube(path, radius, sides=5):
    """A closed tube along points, with one radius per point."""
    path = np.asarray(path, float)
    radius = np.broadcast_to(radius, len(path))
    d = np.gradient(path, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    a = np.cross(d, (.3, .1, .95))
    a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
    b = np.cross(d, a)
    k = np.arange(sides) * 2 * np.pi / sides
    ring = path[:, None] + radius[:, None, None] * (np.cos(k)[None, :, None] * a[:, None] + np.sin(k)[None, :, None] * b[:, None])
    points = np.concatenate([ring.reshape(-1, 3), path[:1], path[-1:]])
    n, faces = len(path), []
    for i in range(n - 1):
        for j in range(sides):
            p, q = i * sides + j, i * sides + (j + 1) % sides
            faces += [(p, q, q + sides), (p, q + sides, p + sides)]
    for j in range(sides):
        faces += [(n * sides, (j + 1) % sides, j), (n * sides + 1, (n - 1) * sides + j, (n - 1) * sides + (j + 1) % sides)]
    return points, np.array(faces)


def strands(head: Head, count, length, radius, triangles, back=.35, seed=3, base=.013):
    """Locs or braids: ropes that rise from the scalp, bend over and hang down around head, neck and shoulders.

    So many ropes would cost too many triangles; they grow together into one ragged mass, and the shader draws them."""
    from mathutils import Vector
    body = head.body
    where = tree(np.concatenate([head.fine.points, body.skin.points]), np.concatenate([head.fine.faces, body.skin.faces + len(head.fine.points)]))
    p, line = head.fine.points, head.line
    good = np.nonzero(line > .5)[0]
    # Roots spread evenly: each next one is the free place farthest from the others
    rng = np.random.default_rng(seed)
    roots = [good[np.argmax(p[good, 1])]]
    far = np.full(len(good), np.inf)
    for _ in range(count - 1):
        far = np.minimum(far, np.linalg.norm(p[good] - p[roots[-1]], axis=1))
        roots.append(good[int(np.argmax(far))])
    top = head.grown(base, floor=.1)
    top_points, top_faces = close(top.points, top.faces, .01)
    pts, fcs, start = [top_points], [top_faces], len(top_points)
    for r in roots:
        at, n = p[r].copy(), head.fine.normals[r]
        away = np.array([n[0], 0, n[2] - back])
        away /= max(np.linalg.norm(away), 1e-6)
        way = n * .4 + away * .5
        path = [at, at + n * base * .8]
        long = length * (.8 + .4 * rng.random())
        step, gone = .016, 0
        while gone < long:
            way = way * .5 + (np.array([0, -1.0, 0]) + away * .3 * np.exp(-gone * 16)) * .5
            way /= np.linalg.norm(way)
            q = path[-1] + way * step
            hit, normal, _, d = where.find_nearest(Vector(q))
            least = radius * .9 + (base * .7 if q[1] > head.eye[1] - .03 else 0)
            if (q - np.array(hit)) @ np.array(normal) < least:
                q = np.array(hit) + np.array(normal) * least
            # The face stays free
            if q[2] > head.eye[2] - .05 and q[1] < head.eye[1] + .055 and abs(q[0]) < .078:
                q[0], q[2] = np.sign(q[0] or 1) * .08, min(q[2], head.eye[2] - .03)
            path.append(q)
            gone += step
        a, f = tube(path, radius * np.linspace(1, .8, len(path)))
        pts.append(a)
        fcs.append(f + start)
        start += len(a)
    points, faces = solid(np.concatenate(pts), np.concatenate(fcs), .0065, 3)
    out = Piece(points, faces, hang(body, points), np.zeros_like(points), HAIR)
    out = seen(thin(out, triangles * 5), [head.fine], 26)
    return thin(out, triangles, own=.35)


def crown(head: Head, off, brow, back, zone=EXTRA, tall=0.0, bulge=0.0):
    """The part of a cap or knitted hat that holds the skull: from the brow over the ears to the neck and up."""
    p = head.fine
    t = np.clip((head.eye[2] - .02 - p.points[:, 2]) / .15, 0, 1)
    d = p.points[:, 1] - (head.eye[1] + brow * (1 - t) + back * t)
    q = split(replace(p, zones=np.full(len(p.faces), zone)), d)
    m = head.middle
    up = np.clip((q.points[:, 1] - head.eye[1] - .05) / .09, 0, 1)
    v = q.points - m
    ball = m + v / np.linalg.norm(v, axis=1, keepdims=True) * (.104 + bulge * up)[:, None] * [.86, 1.05, 1.08]
    grown = q.points + q.normals * off
    points = np.where((np.linalg.norm(grown - m, axis=1) > np.linalg.norm(ball - m, axis=1))[:, None], grown, ball)
    points[:, 1] += tall * up * up
    return relax(reshape(replace(q, share=only(len(q.points), 'head')), points), 12)


def cap(head: Head):
    """A baseball cap without anybody's badge."""
    c = crown(head, .008, .04, .0, bulge=.004)
    wide, y = .98, head.eye[1] + .043
    rim = np.linspace(-1, 1, 11)
    m = head.middle
    pts = []
    for k in (0, .45, .85, 1):
        for a in rim:
            t = a * wide
            out = .072 * k * np.sqrt(max(np.cos(a * np.pi / 2), .0)) - .004
            pts.append([m[0] + np.sin(t) * (.098 + out * .55) * .82, y - .016 * k * k - .02 * np.sin(t) ** 2 * (.4 + .6 * k), m[2] + np.cos(t) * .098 * 1.06 + out])
    pts = np.array(pts)
    n = len(rim)
    top = [(i * n + j, i * n + n + j, i * n + n + j + 1) for i in range(3) for j in range(n - 1)] + [(i * n + j, i * n + n + j + 1, i * n + j + 1) for i in range(3) for j in range(n - 1)]
    top = np.array(top)
    both = np.concatenate([pts, pts - [0, .003, 0]])
    edge = [(3 * n + j, 3 * n + j + 4 * n, 3 * n + j + 1) for j in range(n - 1)] + [(3 * n + j + 1, 3 * n + j + 4 * n, 3 * n + j + 1 + 4 * n) for j in range(n - 1)]
    p = pts[top[0]]
    up = np.cross(p[1] - p[0], p[2] - p[0])[1] > 0
    faces = np.concatenate([top if up else top[:, ::-1], (top[:, ::-1] if up else top) + len(pts), np.array(edge) if not up else np.array(edge)[:, ::-1]])
    visor = Piece(both, faces, only(len(both), 'head'), np.zeros_like(both), EXTRA)
    return join([thin(c, 150, own=.3), visor])


def beanie(head: Head):
    """A knitted hat with a turned-up rim."""
    c = crown(head, .01, .03, -.03, tall=.016, bulge=.006)
    band = split(c, -(c.points[:, 1] - (head.eye[1] + .036 + .045 + np.clip((head.eye[2] - .02 - c.points[:, 2]) / .15, 0, 1) * -.055)))
    band = reshape(band, band.points + band.normals * .007)
    return join([thin(c, 150, own=.2), thin(band, 80, own=.2)])


def wrap(head: Head):
    """A scarf around the hair, knotted above the brow."""
    c = crown(head, .014, .046, -.05, bulge=.03, tall=.022)
    c = reshape(c, c.points + c.normals * (.004 * np.sin(np.arctan2(c.points[:, 0], c.points[:, 2] - head.middle[2]) * 3 + c.points[:, 1] * 60))[:, None])
    y, z = head.eye[1] + .085, head.eye[2] + .012
    knots = []
    for path, r in (([(-.03, y + .004, z), (-.012, y + .016, z + .014), (.012, y + .016, z + .014), (.03, y + .004, z)], [.012, .02, .02, .012]),
                    ([(0, y + .02, z + .006), (-.02, y + .05, z + .004), (-.034, y + .07, z - .004)], [.014, .017, .007]),
                    ([(0, y + .02, z + .006), (.018, y + .046, z + .006), (.036, y + .058, z)], [.014, .017, .007])):
        a, f = tube(path, r, 6)
        knots.append(Piece(a, f, only(len(a), 'head'), np.zeros_like(a), EXTRA))
    return join([thin(c, 190, own=.3), *knots])


def drape(head: Head):
    """A scarf over hair, ears and neck that lies on the shoulders and leaves the face free."""
    body, eye = head.body, head.eye
    skin = body.skin
    f = skin.faces
    low = keep(skin, ((np.abs(skin.points[:, 0]) < .19) & (skin.points[:, 1] > body.joints[sk.INDEX['neck']][1] - .2))[f].all(1))
    low = split(low, -(body.collar(low.points) - .01))
    high = head.fine
    face = ((high.points[:, 0] / .068) ** 2 + ((high.points[:, 1] - (eye[1] - .012)) / .092) ** 2)
    high = split(high, np.where(high.points[:, 2] > eye[2] - .055, face - 1, 1))
    high = split(high, body.collar(high.points) + .01)
    shell = join([low, replace(high, share=head.follow(high.points))])
    points = shell.points + shell.normals * .016
    a, tri = solid(*close(points, shell.faces), .008, 14)
    out = carry(shell, a, tri)
    out = replace(out, normals=smooth(a, tri), zones=np.full(len(tri), EXTRA))
    return thin(out, 380, own=.3)


def close(points, faces, thick=.012):
    """Gives a surface the thickness that a solid needs."""
    n = smooth(points, faces)
    count = len(points)
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    known = set(map(tuple, e.tolist()))
    rim = np.array([(a, b) for a, b in e.tolist() if (b, a) not in known]).reshape(-1, 2)
    side = np.concatenate([np.column_stack([rim[:, 0], rim[:, 0] + count, rim[:, 1]]), np.column_stack([rim[:, 1], rim[:, 0] + count, rim[:, 1] + count])])
    return np.concatenate([points, points - n * thick]), np.concatenate([faces, faces[:, ::-1] + count, side])


def brimmed(head: Head):
    """A broad hat with a dented crown and a curled brim, as visitors carry it out of the shops on Beale Street."""
    m, y = head.middle, head.eye[1] + .062
    around = np.arange(20) * 2 * np.pi / 20
    rings = [(.174, .0, .034), (.172, .006, .036), (.128, .004, .0), (.1, .006, 0), (.097, .05, 0), (.088, .098, 0), (.07, .112, 0), (.03, .1, 0)]
    pts = []
    for r, h, curl in rings:
        for a in around:
            s, c = np.sin(a), np.cos(a)
            dent = 0 if r > .09 else .022 * np.exp(-(s * r / .022) ** 2) * (1 if r < .08 else .5)
            pts.append([m[0] + s * r * .88, y + h + curl * s * s * abs(s) - .012 * (r > .12) * abs(c) - dent, m[2] + c * r * 1.08])
    n = len(around)
    faces = []
    for i in range(len(rings) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces += [(a, b, b + n), (a, b + n, a + n)]
    pts.append([m[0], y + .098, m[2]])
    faces += [((len(rings) - 1) * n + j, (len(rings) - 1) * n + (j + 1) % n, len(pts) - 1) for j in range(n)]
    # Underside of the brim
    under = len(pts)
    pts += [[p[0], p[1] - .004, p[2]] for p in pts[:n]] + [[m[0] + np.sin(a) * .094 * .88, y + .002, m[2] + np.cos(a) * .094 * 1.08] for a in around]
    faces += [q for j in range(n) for q in ((under + j, under + n + j, under + (j + 1) % n), (under + (j + 1) % n, under + n + j, under + n + (j + 1) % n))]
    pts, faces = np.array(pts), np.array(faces)
    a = pts[faces[2 * n * 3]]
    if np.cross(a[1] - a[0], a[2] - a[0]) @ (a.mean(0) - [m[0], a[:, 1].mean(), m[2]]) < 0:
        faces = faces[:, ::-1]
    return Piece(pts, faces, only(len(pts), 'head'), np.zeros_like(pts), EXTRA)


def hood(head: Head):
    """The hood of a sweatshirt, up."""
    body, eye = head.body, head.eye
    high = head.fine
    face = ((high.points[:, 0] / .074) ** 2 + ((high.points[:, 1] - (eye[1] + .0)) / .105) ** 2)
    high = split(high, np.where(high.points[:, 2] > eye[2] - .035, face - 1, 1))
    high = split(high, body.collar(high.points) + .03)
    up = ramp(high.points[:, 1], eye[1] + .02, eye[1] + .1)
    points = high.points + high.normals * (.022 + .012 * up)[:, None]
    points[:, 2] += .018 * ramp(high.points[:, 2], eye[2] - .07, eye[2] - .02) - .02 * ramp(high.points[:, 2], eye[2] - .1, eye[2] - .18)
    a, tri = solid(*close(points, high.faces), .008, 10)
    out = carry(high, a, tri)
    out = replace(out, normals=smooth(a, tri), zones=np.full(len(tri), 2), share=head.follow(a))
    return thin(out, 300, own=.3)
