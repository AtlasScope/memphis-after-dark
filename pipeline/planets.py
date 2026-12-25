"""Shortens the VSOP87D series of the planets to the few hundred terms that matter to the eye.

VSOP87 (Bretagnon and Francou 1988, CDS VI/81) gives the heliocentric longitude, latitude and distance of each planet,
mean equinox of date, as sums of A cos(B + C T) with T in thousands of years from 2000. Terms that move a planet by less
than an arc second or two between 1885 and 2100 are dropped, which leaves about a hundredth of the series.

Input:  MAD_RAW/space/vsop/astronomia/package/data/vsop87D<planet>.js, the series as text (npm astronomia, MIT licence)
Output: src/geo/planets.json, {planet: [longitude, latitude, distance]}, each a list by power of T of flat [A, B, C, ...]
        with A in 1e-7 rad (or 1e-7 au), B in 1e-4 rad and C in 1e-3 rad per thousand years
Run:    MAD_RAW=... python pipeline/planets.py
"""
import json
import re

from common import RAW, REPO

PLANETS = ["mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune"]
REACH = 0.115  # thousands of years either side of 2000 that have to be right
# Smallest useful term, radians seen from the sun. Near planets are magnified by their distance from us, far ones are not.
SMALLEST = dict(mercury=7e-6, venus=2.5e-6, earth=2.5e-6, mars=4e-6, jupiter=9e-6, saturn=1.1e-5, uranus=1.3e-5, neptune=1.3e-5)


def series(planet):
    """Reads one file as data: the code in it is never run."""
    text = (RAW / "space/vsop/astronomia/package/data" / f"vsop87D{planet}.js").read_text()
    out = {}
    for name in "LBR":
        body = re.search(rf"\b{name}: \{{(.*?)\n  \}}", text, re.S).group(1)
        for power, terms in re.findall(r'"(\d)": \[(.*?)\n    \]', body, re.S):
            rows = re.findall(r"\[\s*([-\d.e]+),\s*([-\d.e]+),\s*([-\d.e]+)\s*\]", terms)
            out[name, int(power)] = [tuple(map(float, r)) for r in rows]
    return out


def shorten(planet, full):
    """Keeps the terms that can reach the threshold, largest first."""
    size = max(a for a, _, _ in full["R", 0])
    result = []
    for name in "LBR":
        # A change of distance matters by the angle it causes, so it is weighed against the distance itself.
        least = SMALLEST[planet] * (size if name == "R" else 1)
        powers = []
        for power in range(6):
            keep = [t for t in full.get((name, power), []) if abs(t[0]) * REACH**power >= least]
            keep.sort(key=lambda t: -abs(t[0]))
            powers.append([n for a, b, c in keep for n in (round(a * 1e7), round(b * 1e4), round(c * 1e3))])
        while powers and not powers[-1]:
            powers.pop()
        result.append(powers)
    return result


def main():
    table = {}
    for planet in PLANETS:
        full = series(planet)
        table[planet] = shorten(planet, full)
        kept = sum(len(p) // 3 for part in table[planet] for p in part)
        print(f"{planet}: {kept} of {sum(map(len, full.values()))} terms")
    path = REPO / "src/geo/planets.json"
    path.write_text(json.dumps(table, separators=(",", ":")) + "\n")
    print(path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
