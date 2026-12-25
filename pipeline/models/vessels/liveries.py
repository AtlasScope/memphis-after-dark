"""Paint. One row of colours per livery; the numbers of the columns are the parts named in parts.py.

Barge colours follow the measured mix of lids and end decks in NAIP photographs at Memphis. Boat liveries are the kinds
of schemes worn on this river (white houses with a trim colour); they are not tied to a company.
"""

from parts import BOARD, CAP, CARGO, COAMING, DECK, DOOR, HOUSE, HULL, LETTER, LID, RAIL, ROOF, STACK, STRIPE, TRIM

WHITE, BLACK = (229, 230, 226), (25, 26, 28)
STEEL_BLUE, GREY = (92, 108, 120), (112, 116, 118)


def boat(trim, stack=WHITE, cap=BLACK, stripe=None, house=WHITE, deck=STEEL_BLUE, roof=(128, 138, 146), hull=BLACK, door=(118, 122, 122), plate=WHITE, letter=(18, 18, 20), rail=WHITE, lid=WHITE):
    return {HOUSE: house, TRIM: trim, STACK: stack, CAP: cap, HULL: hull, DECK: deck, ROOF: roof, STRIPE: stripe or trim, DOOR: door, BOARD: plate, COAMING: hull, LID: lid, CARGO: BLACK, RAIL: rail, LETTER: letter}


def barge(lid, hull=(118, 72, 54), deck=(142, 120, 72), coaming=(122, 50, 44), cargo=(38, 36, 35), house=(214, 210, 200)):
    return {HOUSE: house, TRIM: hull, STACK: hull, CAP: BLACK, HULL: hull, DECK: deck, ROOF: deck, STRIPE: (204, 158, 50), DOOR: GREY, BOARD: coaming, COAMING: coaming, LID: lid, CARGO: cargo, RAIL: (214, 204, 150), LETTER: (226, 224, 216)}


OXIDE, BUFF, BLUE, DUST = (134, 72, 58), (156, 132, 76), (60, 88, 122), (122, 112, 100)

LIVERIES = {
    # Towboats
    "blue": boat((28, 56, 122), stripe=(28, 56, 122)),
    "red": boat((166, 30, 36), stack=(28, 28, 30), cap=(166, 30, 36), stripe=WHITE, letter=(160, 26, 32)),
    "navy": boat((26, 34, 62), stack=(26, 34, 62), cap=(26, 34, 62), stripe=(196, 120, 52), deck=(104, 104, 106), plate=(26, 54, 48), letter=(226, 200, 96)),
    "plain": boat((206, 208, 206), stack=WHITE, cap=(28, 40, 78), stripe=(28, 40, 78), deck=(96, 116, 132)),
    "green": boat((22, 84, 62), stack=(22, 84, 62), stripe=WHITE, letter=(16, 70, 52)),
    "maroon": boat((112, 30, 38), house=(230, 222, 200), stack=(112, 30, 38), stripe=(230, 222, 200), deck=OXIDE, roof=(150, 110, 92)),
    "orange": boat((204, 92, 34), stack=(34, 34, 36), cap=(34, 34, 36), stripe=(204, 92, 34), deck=GREY),
    "teal": boat((20, 104, 118), stack=WHITE, cap=(20, 104, 118), deck=(120, 72, 58), roof=(140, 104, 88)),
    # Excursion boats and the cruise ship
    "island": boat((172, 30, 36), stack=(24, 25, 27), cap=(172, 30, 36), stripe=(172, 30, 36), hull=(28, 29, 31), deck=(150, 152, 150), roof=(66, 101, 137), letter=(20, 20, 24)),
    "queen": boat((30, 30, 32), stack=(24, 25, 27), cap=(30, 30, 32), stripe=(30, 30, 32), hull=(28, 29, 31), deck=(146, 150, 150), roof=(152, 158, 160), letter=(20, 20, 24)),
    "showboat": boat((172, 30, 36), stack=(24, 25, 27), cap=(172, 30, 36), stripe=(172, 30, 36), hull=(28, 29, 31), deck=(150, 152, 150), roof=(146, 148, 150), letter=(20, 20, 24)),
    "belle": boat((172, 30, 36), stack=(24, 25, 27), cap=(172, 30, 36), stripe=(172, 30, 36), hull=(30, 34, 52), deck=(140, 146, 150), roof=(196, 198, 194), letter=(150, 26, 34)),
    "viking": boat(WHITE, hull=(214, 216, 216), stripe=(150, 28, 36), deck=(150, 128, 100), roof=(156, 142, 122), door=GREY, letter=(150, 28, 36)),
    # Small craft
    "craft": boat((30, 52, 96), stripe=(30, 52, 96), deck=(206, 200, 186), hull=WHITE),
    "craft2": boat((140, 30, 36), stripe=(140, 30, 36), deck=(206, 200, 186), hull=WHITE),
    # Dry cargo barges, the common ones listed more than once
    "h0": barge((206, 206, 198), deck=BUFF),
    "h1": barge((212, 211, 204), deck=OXIDE),
    "h2": barge((198, 198, 190), hull=(104, 66, 52), deck=BUFF, coaming=(134, 84, 66)),
    "h3": barge((208, 208, 202), hull=(62, 58, 58), deck=(150, 126, 70), coaming=(96, 48, 44)),
    "h4": barge((204, 206, 204), hull=(58, 72, 92), deck=BLUE, coaming=(66, 90, 120)),
    "h5": barge((196, 200, 196), hull=(112, 70, 54), deck=DUST, coaming=(170, 166, 156)),
    "h6": barge((132, 158, 140), deck=OXIDE),
    "h7": barge((190, 108, 98), deck=OXIDE),
    "h8": barge((112, 138, 166), hull=(78, 70, 68), deck=BLUE),
    "h9": barge((116, 160, 158), deck=BUFF),
    "h10": barge((168, 142, 156), hull=(104, 66, 52), deck=OXIDE),
    "h11": barge((198, 146, 92), deck=BUFF),
    # Tank and deck barges
    "t0": barge(WHITE, hull=(38, 36, 38), deck=(146, 58, 50), coaming=(120, 48, 42)),
    "t1": barge(WHITE, hull=(96, 42, 38), deck=(164, 74, 66), coaming=(130, 54, 48)),
    "t2": barge(WHITE, hull=(38, 36, 38), deck=(188, 190, 186), coaming=(120, 48, 42)),
    "d0": barge(WHITE, hull=(98, 66, 52), deck=(114, 88, 70), coaming=(108, 74, 58), cargo=(142, 138, 130)),
    "d1": barge(WHITE, hull=(72, 60, 54), deck=(104, 92, 82), coaming=(92, 74, 62), cargo=(176, 154, 116)),
}

# Which rows a barge draws from: ordinary loads, and by the letters of the measured fleets.
DRAW = {
    "hopper": ["h0", "h0", "h1", "h1", "h2", "h2", "h3", "h4", "h5", "h5", "h6", "h7", "h8", "h9", "h10", "h11"],
    "tank": ["t0", "t0", "t1", "t2"],
    "deck": ["d0", "d1"],
    "line": ["blue", "red", "navy", "plain", "green", "maroon", "teal", "red", "blue"],
    "tug": ["orange", "blue", "green", "maroon", "plain", "red"],
}
