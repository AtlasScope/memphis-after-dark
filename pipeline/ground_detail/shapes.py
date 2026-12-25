"""How the plans are written down: see tom_lee.py for the units."""

S = "*"  # sharp corner


class Plan(list):
    def ribbon(self, name, material, points, width, snap=1.0):
        """A path along its centre line; width in metres, one for all or one per point. snap may differ for left and right."""
        self.append(dict(name=name, material=material, line=points, width=width, snap=snap))

    def area(self, name, material, outline, holes=(), snap=0.8, guide=None, angle=None):
        """A plaza, bed or play area. snap: how far an edge may move to meet the picture, metres; 0 leaves it as drawn.
        guide: a line the joints of the paving follow; angle: their bearing in degrees where there is none."""
        self.append(dict(name=name, material=material, ring=outline, holes=list(holes), snap=snap) | ({"guide": guide} if guide else {}) | ({"angle": angle} if angle is not None else {}))
