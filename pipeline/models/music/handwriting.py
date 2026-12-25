"""A pen alphabet of single strokes for what visitors write on the stones of Graceland: a few triangles a letter.

Letters are drawn on a grid four wide and six high. The words are invented, no real person's message is copied.
"""
import numpy as np
import shapely

PEN = {
    "A": "00 26 40|11 31", "B": "00 06 26 35 33 03|33 41 30 00", "C": "45 26 05 03 01 20 41", "D": "00 06 26 44 42 20 00", "E": "46 06 00 40|03 33", "F": "46 06 00|03 33",
    "G": "45 26 05 03 01 20 41 43 23", "H": "00 06|40 46|03 43", "I": "20 26", "J": "36 31 20 01", "K": "00 06|46 02|13 40", "L": "06 00 40", "M": "00 06 22 46 40", "N": "00 06 40 46",
    "O": "26 05 02 10 30 42 45 26", "P": "00 06 26 45 33 03", "R": "00 06 26 45 33 03|23 40", "S": "45 26 05 04 42 41 20 01", "T": "06 46|26 20", "U": "06 01 10 30 41 46", "V": "06 20 46",
    "W": "06 10 23 30 46", "X": "00 46|06 40", "Y": "06 23 46|23 20", "Z": "06 46 00 40", "+": "03 43|21 25", "&": "40 05 16 25 01 10 42", "*": "20 03 05 16 24 36 45 43 20",
    "0": "26 05 01 20 41 45 26", "1": "04 26 20", "2": "05 26 45 43 00 40", "3": "06 46 23 42 30 00", "4": "30 36 02 42", "5": "46 06 04 34 42 30 00", "6": "46 04 01 20 41 42 23 02", "7": "06 46 10",
    "8": "23 05 26 45 23 02 10 30 42 23", "9": "44 23 04 05 26 45 44 30",
}
WORDS = ("WE LOVE YOU ELVIS", "TCB", "ANNA + JOE", "MEMPHIS 2019", "THANK YOU", "LONG LIVE THE KING", "TOKYO", "BRASIL", "LIVERPOOL", "FOREVER", "1977", "MISS YOU", "JAN 8", "HOLLAND 2022", "OSLO", "PERTH 2016", "KIM * TIM",
         "MAM * ELVIS", "WE WERE HERE", "TEXAS", "KENTUCKY 2024", "LISA 2018", "THE KING", "BERLIN", "OHIO", "2025", "2026", "GRACIAS", "DAD * YOU", "RIP E P", "TUPELO", "J + M", "K B", "BELGIUM", "NAN 2023", "HONEYMOON 2015",
         "THANK YOU VERY MUCH", "* * *", "GLASGOW", "MALTA", "QUEBEC", "S W 1999", "SEE YOU", "OUR HERO", "E A P")


def strokes(word, cap, r):
    """Lines (points along, up) of one word written by hand, `cap` high, beginning at zero, and its width."""
    slant, lift, out, x = r.uniform(-0.05, 0.35), r.uniform(-0.12, 0.16), [], 0.0
    for ch in word:
        for line in PEN[ch].split("|") if ch in PEN else ():
            p = np.array([(int(q[0]), int(q[1])) for q in line.split()], float) + r.normal(0, 0.22, (len(line.split()), 2))
            p = p * [cap / 6.5, cap / 6.0]
            p[:, 0] += x + p[:, 1] * slant
            p[:, 1] += p[:, 0] * lift
            out.append(p)
        x += cap * (0.42 if ch == " " else 0.86)
    return out, x


def page(n, width, base, low, high, cap, seed, clear=()):
    """n words scattered over a wall, each a list of lines. base: height of the ground along the wall, clear: shapes left free."""
    r = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        lines, w = strokes(WORDS[r.integers(len(WORDS))], r.uniform(*cap), r)
        if w > width:
            continue
        s = r.uniform(0, width - w)
        lines = [q + [s, base(s) + h] for h in [r.uniform(low, high)] for q in lines]
        every = np.concatenate(lines)
        if not any(g.intersects(shapely.box(*every.min(0), *every.max(0))) for g in clear):
            out.append(lines)
    return out
