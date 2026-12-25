"""What a person has on, from the neck down: the clothes, the skin between them, hands and shoes.

Every outfit is a list of pieces with the number of triangles that each may keep near by and at a middle distance.
"""
from dataclasses import dataclass, replace

import numpy as np

from . import skeleton as sk
from .heads import tube
from .mesh import Piece, cap, carry, clear, cover, join, keep, outside, parts, solid, split, thin
from .wardrobe import BOTTOM, EXTRA, SHOES, SKIN, TOP, UNDER, Body, legs, ramp, relax, reshape, swell, wear


@dataclass
class Outfit:
    name: str
    body: Body
    cloth: list  # (piece, triangles near, triangles in the middle distance)
    bare: int = 520  # triangles of the skin that shows
    bare_middle: int = 84
    note: str = ''


def coat_share(points, body, reach=.4, tight=False):
    """Skirts and coat tails: the hips carry them, the thighs push them."""
    hip, i = body.joints[sk.INDEX['thigh.l']], sk.INDEX
    t = (1 if tight else .93) * ramp(points[:, 1], hip[1] + .04, hip[1] - reach * (.3 if tight else .55))
    wide = .05 if tight else .12
    left = ramp(points[:, 0], -wide, wide)
    out = np.zeros((len(points), len(sk.BONES)))
    out[:, i['hips']], out[:, i['thigh.l']], out[:, i['thigh.r']] = 1 - t, t * left, t * (1 - left)
    return out


def hung(piece, body, reach=.4, top=.03, tight=False):
    """Lets everything below the hips hang from them, and blends into the waist above."""
    hip = body.joints[sk.INDEX['thigh.l']][1]
    arm = piece.share[:, [sk.INDEX[f'{b}.{s}'] for b in ('arm', 'fore', 'hand') for s in 'lr']].sum(1)
    t = ramp(piece.points[:, 1], hip + top + .07, hip + top) * (arm < .3)
    return replace(piece, share=piece.share * (1 - t[:, None]) + coat_share(piece.points, body, reach, tight) * t[:, None], loose=.3)


def lengthen(piece, body, start, hem, flare=1.0):
    """Makes a coat of a jacket: everything below `start` is drawn down to `hem` and kept outside the legs."""
    p = piece.points.copy()
    arm = piece.share[:, [sk.INDEX[f'{b}.{s}'] for b in ('arm', 'fore', 'hand') for s in 'lr']].sum(1) > .3
    low = p[~arm][:, 1].min()
    t = np.where(arm, 0, np.clip((start - p[:, 1]) / (start - low), 0, 1))
    p[:, 1] = np.where(t > 0, start - t * (start - hem), p[:, 1])
    hip, knee = body.joints[sk.INDEX['thigh.l']], body.joints[sk.INDEX['shin.l']]
    s = np.clip((hip[1] - p[:, 1]) / (hip[1] - knee[1]), 0, 1.6)
    wide = np.abs(hip[0] + (knee[0] - hip[0]) * s) + .095 - .02 * s
    mid = np.array([0, 0, hip[2] - .005])
    v = p - mid
    half = np.abs(v[t > .9][:, 0]).max() if (t > .9).any() else .2
    grow = np.maximum(1, wide / half) * (1 + (flare - 1) * t)
    p[:, 0] = np.where(t > 0, v[:, 0] * (1 + (grow - 1) * t), p[:, 0])
    p[:, 2] = np.where(t > 0, mid[2] + v[:, 2] * (1 + (.2 + (flare - 1)) * t), p[:, 2])
    return hung(reshape(piece, p), body, start - hem)


def shoes(body, name, zone=SHOES):
    """The shader paints the sole, which is thinner than the few triangles of a shoe can show."""
    return wear(body, name, [0, 1], zone)


def boots(body, top=.3):
    """Shoes with a shaft."""
    p = wear(body, 'shoes_shoes01', [0, 1], SHOES)
    skin = body.skin
    shin = sum(skin.share[:, sk.INDEX[b]] for b in ('shin.l', 'shin.r', 'foot.l', 'foot.r'))
    leg = keep(skin, (shin[skin.faces] > .5).all(1))
    leg = split(split(leg, leg.points[:, 1] - .055), -(split(leg, leg.points[:, 1] - .055).points[:, 1] - top))
    leg = swell(relax(replace(leg, zones=np.full(len(leg.faces), SHOES)), 10), .011)
    return join([p, leg])


def sleeves(piece, body, keep_part):
    """Cuts sleeves: `keep_part` 0 leaves none, 1 all of them down to the elbow."""
    out = piece
    for side in 'lr':
        a, b = body.joints[sk.INDEX[f'arm.{side}']], body.joints[sk.INDEX[f'fore.{side}']]
        d = (b - a) / np.linalg.norm(b - a)
        v = out.points - a
        along = v @ d
        away = np.linalg.norm(v - along[:, None] * d, axis=1)
        out = split(out, np.where(away < .125, keep_part * np.linalg.norm(b - a) - along, 1))
    return out


def hood_down(body):
    """A hood that lies on the back."""
    n, c = body.joints[sk.INDEX['neck']], body.joints[sk.INDEX['chest']]
    a = np.linspace(-2.25, 2.25, 17)
    s = np.cos(a / 2.25 * np.pi / 2)
    path = np.stack([np.sin(a) * (.078 + .012 * s), n[1] - .042 + .012 * s - .02 * s * s, n[2] - np.cos(a) * (.062 + .045 * s) - .006], -1)
    points, faces = tube(path, .012 + .03 * s ** 1.2, 9)
    # Flat, and deeper at the back
    m = path[np.clip(np.repeat(np.arange(17), 9), 0, 16)]
    points[:len(m), 1] = m[:, 1] + (points[:len(m), 1] - m[:, 1]) * 1.25 - .03 * np.repeat(s, 9) ** 2
    share = np.zeros((len(points), len(sk.BONES)))
    share[:, sk.INDEX['chest']] = .8
    share[:, sk.INDEX['neck']] = .2
    p = Piece(points, faces, share, np.zeros_like(points), TOP)
    p.paint[:] = .5
    return p


def puffed(piece, body, by=.026):
    """Down between the seams: round everywhere, tight at hem, cuffs and collar."""
    p = relax(swell(piece, by), 14)
    return p


def scarf(body):
    """Wool around the neck, one end hanging."""
    n = body.joints[sk.INDEX['neck']]
    a = np.linspace(0, 2 * np.pi, 15)
    path = np.stack([np.sin(a) * .073, n[1] + .0 + .012 * np.cos(a) * -1, n[2] + .004 + np.cos(a) * .072], -1)
    r1 = tube(path, .024, 7)
    end = np.array([[.02, n[1] - .01, n[2] + .085], [.03, n[1] - .08, n[2] + .115], [.035, n[1] - .18, n[2] + .125], [.035, n[1] - .3, n[2] + .12]])
    r2 = tube(end, [.022, .026, .028, .028], 6)
    out = []
    for pts, f in (r1, r2):
        if len(pts) < 40:
            pts = pts.copy()
            pts[:, 0] = .03 + (pts[:, 0] - .03) * 1.5
        share = np.zeros((len(pts), len(sk.BONES)))
        share[:, sk.INDEX['chest']], share[:, sk.INDEX['neck']] = .6, .4
        q = Piece(pts, f, share, np.zeros_like(pts), EXTRA)
        q.paint[:] = .5
        out.append(q)
    return join(out)


def tucked(piece, top, hem=9.0):
    """Trouser legs that end inside a boot, and start under a coat."""
    out = split(piece, piece.points[:, 1] - top + .035)
    return split(out, hem - out.points[:, 1]) if hem < 2 else out


def cuffed(piece, body, by=.012):
    """Sweat pants: wide on the leg, gathered at the ankle."""
    y = piece.points[:, 1]
    ankle = body.joints[sk.INDEX['foot.l']][1]
    wide = by * ramp(y, ankle + .03, ankle + .16) * ramp(y, 1.0, .9) - .006 * ramp(y, ankle + .08, ankle + .02)
    return relax(swell(piece, wide), 5)


def bib(body, name):
    """Of the shirt under a jacket only the collar and what shows above the buttons."""
    shirt = join([wear(body, name, 2, UNDER), wear(body, name, 4, UNDER)])
    return split(shirt, shirt.points[:, 1] - body.joints[sk.INDEX['chest']][1] - .03)


def men(b: Body):
    jeans = wear(b, 'outfit_male_casualsuit06', 1, BOTTOM)
    trousers = wear(b, 'outfit_toigo_male_double-breasted_suit', 0, BOTTOM)
    tee = wear(b, 'outfit_male_casualsuit06', 0, TOP)
    slim = wear(b, 'outfit_male_casualsuit04', 1, TOP)
    sweat = wear(b, 'outfit_male_casualsuit02', 0, TOP)
    knee = b.joints[sk.INDEX['shin.l']][1]
    sneakers, leather = shoes(b, 'shoes_shoes02'), shoes(b, 'shoes_shoes01')
    jacket = 'outfit_toigo_male_double-breasted_suit'
    suit = [(wear(b, jacket, 1, TOP), 1000, 150), (bib(b, jacket), 110, 10), (wear(b, jacket, 3, EXTRA), 40, 4), (wear(b, jacket, [5, 6], UNDER), 40, 0)]
    field = [(join([wear(b, 'outfit_male_casualsuit05', 0, TOP), wear(b, 'outfit_male_casualsuit05', 3, TOP)]), 1080, 150), (wear(b, 'outfit_male_casualsuit05', 2, UNDER), 120, 12)]
    coat = lengthen(wear(b, jacket, 1, TOP), b, 1.0, knee - .02, 1.02)
    down = puffed(sweat, b)
    yield Outfit('tee and jeans', b, [(tee, 820, 120), (jeans, 560, 96), (sneakers, 260, 40)])
    yield Outfit('tee and shorts', b, [(slim, 760, 120), (legs(b, trousers, knee + .015, .03), 460, 70), (sneakers, 260, 40)], 760, 120)
    yield Outfit('hoodie', b, [(relax(swell(sweat, .010), 6), 900, 130), (hood_down(b), 150, 20), (cuffed(jeans, b), 520, 90), (sneakers, 260, 40)], 330, 60)
    yield Outfit('shirt and jeans', b, [(wear(b, 'outfit_male_casualsuit03', 0, TOP), 980, 130), (jeans, 540, 90), (leather, 240, 40)], 400, 60)
    yield Outfit('field jacket', b, [*field, (jeans, 500, 86), (leather, 240, 40)], 340, 56)
    yield Outfit('suit', b, [*suit, (trousers, 520, 90), (leather, 240, 40)], 330, 50)
    yield Outfit('overcoat', b, [(coat, 1080, 170), *suit[1:3], (split(trousers, knee + .05 - trousers.points[:, 1]), 200, 40), (leather, 240, 40), (scarf(b), 160, 14)], 330, 50)
    yield Outfit('down jacket', b, [(down, 960, 140), (jeans, 520, 88), (boots(b, .2), 280, 44)], 330, 56)
    yield Outfit('scrubs', b, [(relax(swell(slim, .008), 4), 700, 110), (swell(trousers, .004), 520, 92), (sneakers, 260, 40)], 640, 100)
    yield Outfit('runner', b, [(sleeves(slim, b, .02), 600, 100), (legs(b, trousers, knee + .19, .022), 340, 56), (sneakers, 260, 40)], 860, 130)


def women(b: Body):
    jeans = wear(b, 'outfit_female_casualsuit01', 1, BOTTOM)
    tee = wear(b, 'outfit_female_casualsuit01', 0, TOP)
    trousers = wear(b, 'outfit_toigo_female_double-breasted_suit', 0, BOTTOM)
    jacket = 'outfit_toigo_female_double-breasted_suit'
    blouse = wear(b, 'outfit_female_elegantsuit01', 0, TOP)
    knee = b.joints[sk.INDEX['shin.l']][1]
    sneakers, flats = shoes(b, 'shoes_shoes02'), shoes(b, 'shoes_shoes03')
    sweat = blouse
    coat = lengthen(wear(b, jacket, 1, TOP), b, .9, knee - .05, 1.05)
    skirt = hung(wear(b, 'outfit_female_elegantsuit01', 1, BOTTOM), b, .42, tight=True)
    yield Outfit('tee and jeans', b, [(tee, 780, 120), (jeans, 540, 96), (sneakers, 260, 40)], 560)
    yield Outfit('tank and shorts', b, [(sleeves(tee, b, .04), 640, 110), (wear(b, 'outfit_female_casualsuit02', 1, BOTTOM), 300, 50), (sneakers, 260, 40)], 940, 150)
    yield Outfit('short dress', b, [(hung(wear(b, 'outfit_toigo_bodice_dress_with_lace_ruffle_skirt', None, TOP), b, .4), 980, 160), (flats, 230, 40)], 980, 150)
    yield Outfit('long dress', b, [(hung(wear(b, 'outfit_toigo_halter_dress_midi', None, TOP), b, .55), 920, 160), (flats, 230, 40)], 820, 130)
    yield Outfit('skirt and blouse', b, [(blouse, 860, 124), (skirt, 240, 44), (flats, 230, 40)], 620, 100)
    yield Outfit('sweater and leggings', b, [(relax(swell(sweat, .014), 10), 860, 130), (wear(b, 'outfit_female_sportsuit01', 1, BOTTOM), 500, 90), (sneakers, 260, 40)], 380, 60)
    yield Outfit('long coat', b, [(coat, 1080, 170), (scarf(b), 160, 16), (tucked(jeans, .33, knee + .03), 90, 20), (boots(b, .33), 320, 50)], 330, 50)
    yield Outfit('down jacket', b, [(puffed(sweat, b, .024), 940, 140), (tucked(jeans, .24), 480, 86), (boots(b, .24), 300, 46)], 340, 56)
    yield Outfit('evening dress', b, [(hung(wear(b, 'outfit_toigo_dress_with_tiered_skirt', None, TOP), b, .4), 940, 150), (flats, 230, 40)], 760, 120)
    yield Outfit('runner', b, [(sleeves(wear(b, 'outfit_female_sportsuit01', 0, TOP), b, .04), 420, 70), (wear(b, 'outfit_female_sportsuit01', 1, BOTTOM), 520, 94), (sneakers, 260, 40)], 760, 120)
    yield Outfit('suit', b, [(wear(b, jacket, 1, TOP), 940, 140), (bib(b, jacket), 100, 10), (trousers, 500, 90), (flats, 230, 40)], 340, 50)
    yield Outfit('scrubs', b, [(relax(swell(tee, .012), 8), 680, 110), (swell(trousers, .004), 500, 92), (sneakers, 260, 40)], 660, 100)


def children(b: Body):
    knee = b.joints[sk.INDEX['shin.l']][1]
    jeans, tee = wear(b, 'outfit_male_casualsuit04', 0, BOTTOM), wear(b, 'outfit_male_casualsuit04', 1, TOP)
    sweat = wear(b, 'outfit_male_casualsuit02', 0, TOP)
    trousers = wear(b, 'outfit_toigo_male_double-breasted_suit', 0, BOTTOM)
    sneakers = shoes(b, 'shoes_shoes02')
    yield Outfit('tee and shorts', b, [(tee, 600, 110), (legs(b, trousers, knee + .01, .022), 360, 64), (sneakers, 230, 40)], 700, 110)
    yield Outfit('down jacket', b, [(puffed(sweat, b, .02), 760, 130), (jeans, 440, 84), (sneakers, 230, 40)], 320, 56)
    yield Outfit('dress', b, [(hung(wear(b, 'outfit_wdg_mycenaean_tunic', None, TOP), b, .35), 640, 130), (sneakers, 230, 40)], 760, 110)


def small(piece, triangles):
    """Far away only the big parts of a garment matter; ruffles of their own would keep the count up."""
    label = parts(piece.faces, len(piece.points))
    count = np.bincount(label)
    if len(count[count > 0]) > 1:
        size = np.array([np.ptp(piece.points[piece.faces[label == k]].reshape(-1, 3), axis=0).max() if count[k] else 0 for k in range(len(count))])
        piece = keep(piece, size[label] > .12)
    out = thin(piece, triangles)
    if len(out.faces) > triangles * 1.3:
        # Many layers: one skin around them all
        points, faces = solid(*cap(piece.points, piece.faces), .016, 2)
        out = thin(carry(piece, points, faces), triangles, own=.3)
    return out


def finish(o: Outfit):
    """Puts the pieces together, near by and at the middle distance, without what nobody can see."""
    b = o.body
    body = split(b.skin, .012 - b.collar(b.skin.points))
    cloth = [(clear(outside(p, b.skin), b.skin), n, m) for p, n, m in o.cloth]
    skin = cover(body, [p for p, _, _ in cloth])
    big = parts(skin.faces, len(skin.points))
    skin = keep(skin, np.bincount(big)[big] > 40)
    near = [thin(skin, o.bare), *[thin(p, n) for p, n, _ in cloth]]
    middle = [thin(skin, o.bare_middle), *[small(p, m) for p, _, m in cloth if m]]
    return join(near), join(middle)
