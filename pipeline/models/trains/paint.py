"""Paint of the rolling stock: one row of fifteen colours for every livery, sRGB as seen on a clean surface in daylight.

The railroads' colours are described here in words and numbers, with plain lettering; no emblem is drawn. Which shape a
second colour takes (the bands of BNSF, the slanted flash of CN, the sweep on Amtrak's nose) is in stock.frag.glsl.
"""

from kit import BODY, CEILING, DOOR, FRAME, INNER, LETTER, LOAD, LOAD2, NOSE, POST, RAIL, ROOF, SEAT, STRIPE, TRUCK

SOOT, IRON = (36, 35, 34), (74, 66, 58)


def engine(body, roof, nose, frame, stripe, letter, truck=SOOT, rail=None, second=None, third=None):
    """second and third: colours of the bands and flashes, used by the shader."""
    return {BODY: body, ROOF: roof, FRAME: frame, TRUCK: truck, RAIL: rail or stripe, NOSE: nose, DOOR: body, LOAD: second or stripe, LOAD2: third or letter, POST: body, INNER: (150, 150, 144), SEAT: SOOT, CEILING: (200, 200, 196), STRIPE: stripe, LETTER: letter}


def car(body, letter=(232, 230, 222), roof=None, frame=SOOT, truck=(64, 56, 48), rail=None, door=None, trim=None, load=(60, 56, 52)):
    return {BODY: body, ROOF: roof or body, FRAME: frame, TRUCK: truck, RAIL: rail or body, NOSE: body, DOOR: door or body, LOAD: load, LOAD2: load, POST: trim or body, INNER: SOOT, SEAT: SOOT, CEILING: SOOT, STRIPE: trim or body, LETTER: letter}


def tram(body, post, roof, letter, trim=None, seat=(132, 84, 48), inner=(128, 74, 38), door=None, truck=(58, 52, 46)):
    """post: window posts and the band above them. inner: varnished wood."""
    return {BODY: body, ROOF: roof, FRAME: (44, 42, 40), TRUCK: truck, RAIL: (40, 40, 40), NOSE: body, DOOR: door or post, LOAD: trim or post, LOAD2: (230, 226, 214), POST: post, INNER: inner, SEAT: seat, CEILING: (226, 218, 198), STRIPE: trim or post, LETTER: letter}


ORANGE, BLACK, CREAM, WHITE = (214, 84, 28), (26, 26, 27), (226, 214, 184), (226, 226, 220)
YELLOW, GREY = (230, 166, 36), (126, 130, 132)

LIVERIES = {
    # Engines. The names are read by src/world/trains/looks.ts.
    "UP": engine(YELLOW, GREY, YELLOW, GREY, YELLOW, (186, 32, 30), truck=(112, 110, 106), second=(186, 32, 30), third=GREY),
    "BNSF": engine(ORANGE, BLACK, ORANGE, BLACK, BLACK, BLACK, rail=(230, 176, 50), second=(232, 178, 48), third=BLACK),
    "CN": engine(BLACK, BLACK, (200, 40, 26), BLACK, BLACK, WHITE, second=(200, 40, 26), third=(214, 170, 60), rail=WHITE),
    "NS": engine((24, 24, 26), (24, 24, 26), (24, 24, 26), (24, 24, 26), (24, 24, 26), WHITE, rail=WHITE, second=WHITE),
    "CSX": engine((24, 46, 92), (24, 46, 92), (232, 178, 40), (30, 34, 44), (24, 46, 92), (232, 178, 40), rail=(232, 178, 40), second=(232, 178, 40)),
    "Amtrak": engine((26, 36, 72), (30, 36, 52), (26, 36, 72), (44, 46, 50), (26, 36, 72), WHITE, truck=(60, 60, 62), second=(226, 88, 30), third=WHITE),
    # Passenger cars: bare stainless steel.
    "coach": {BODY: (178, 180, 182), ROOF: (150, 152, 154), FRAME: (92, 94, 96), TRUCK: (78, 76, 74), RAIL: (170, 170, 168), NOSE: (170, 172, 174), DOOR: (150, 152, 154), LOAD: (28, 60, 112), LOAD2: (178, 34, 40), POST: (170, 172, 174), INNER: (196, 188, 172), SEAT: (52, 74, 112), CEILING: (232, 226, 212), STRIPE: (28, 60, 112), LETTER: (28, 60, 112)},
    # Well cars
    "well-yellow": car((206, 156, 44), BLACK),
    "well-brown": car((112, 58, 42)),
    "well-grey": car((118, 118, 114), BLACK),
    # Boxes: 53 feet, mostly white; 40 feet, every colour of the sea.
    "box-white": car((222, 222, 216), (30, 60, 120)),
    "box-white2": car((214, 212, 204), (22, 110, 72)),
    "box-white3": car((224, 222, 214), (204, 60, 34)),
    "box-orange": car((216, 92, 32), WHITE),
    "box-blue": car((30, 62, 124), WHITE),
    "box-green": car((28, 108, 72), WHITE),
    "box-sky": car((70, 134, 178), WHITE),
    "box-rust": car((138, 52, 40), WHITE),
    "box-brown": car((112, 62, 46), WHITE),
    "box-grey": car((150, 154, 154), (30, 60, 110)),
    "box-sand": car((196, 164, 104), BLACK),
    "box-magenta": car((176, 34, 92), WHITE),
    "box-navy": car((26, 38, 70), WHITE),
    "box-teal": car((22, 112, 118), WHITE),
    # Automobile cars: galvanised racks on a yellow or brown flat car, now and then painted panels.
    "rack-yellow": car((170, 174, 172), BLACK, roof=(176, 178, 176), frame=(196, 146, 40), door=(188, 190, 186)),
    "rack-brown": car((164, 168, 166), WHITE, roof=(172, 174, 172), frame=(104, 54, 42), door=(110, 58, 46)),
    "rack-maroon": car((118, 50, 44), WHITE, roof=(170, 172, 170), frame=(96, 48, 40), door=(118, 50, 44)),
    "rack-white": car((198, 200, 194), (30, 60, 120), roof=(180, 182, 180), frame=(196, 146, 40), door=(60, 100, 150)),
    # Covered hoppers
    "hop-grey": car((172, 172, 166), BLACK),
    "hop-white": car((206, 206, 198), (30, 60, 110)),
    "hop-tan": car((186, 172, 142), BLACK),
    "hop-blue": car((104, 132, 152), WHITE),
    "hop-green": car((96, 118, 92), WHITE),
    # Tank cars
    "tank-black": car((30, 30, 31)),
    "tank-black2": car((44, 42, 40)),
    "tank-white": car((212, 212, 204), BLACK, frame=(60, 58, 56)),
    "tank-grey": car((142, 144, 142), BLACK),
    # Gondolas and coal cars
    "gon-black": car((38, 37, 36)),
    "gon-brown": car((112, 58, 42)),
    "gon-rust": car((134, 74, 44)),
    "gon-blue": car((50, 78, 116)),
    "coal-steel": car((150, 152, 150), BLACK, load=(24, 24, 25)),
    "coal-black": car((36, 36, 36), load=(24, 24, 25)),
    "coal-red": car((112, 48, 38), load=(24, 24, 25)),
    # Boxcars
    "bx-yellow": car((206, 154, 36), BLACK, roof=(172, 172, 168)),
    "bx-brown": car((118, 58, 42), roof=(168, 168, 164)),
    "bx-oxide": car((140, 70, 46), roof=(150, 146, 140)),
    "bx-blue": car((42, 74, 124), roof=(168, 168, 164)),
    "bx-green": car((40, 88, 62), roof=(160, 160, 156)),
    "bx-white": car((204, 204, 196), (30, 60, 110), roof=(180, 180, 176)),
    "bx-orange": car((204, 86, 34), WHITE, roof=(168, 168, 164)),
    # Centre beam and coil cars
    "beam-blue": car((94, 148, 186), WHITE),
    "beam-yellow": car((206, 154, 40), BLACK),
    "beam-brown": car((112, 58, 42)),
    "beam-green": car((44, 96, 66), WHITE),
    "coil-black": car((38, 38, 40), door=(170, 172, 170)),
    "coil-blue": car((42, 66, 104), door=(186, 188, 184)),
    # Trolleys: body, posts and band above the windows, roof, lettering.
    "red": tram((154, 28, 30), (228, 221, 198), (152, 157, 160), (236, 226, 200), truck=(150, 146, 134)),
    "green": tram((44, 104, 52), (230, 226, 208), (156, 158, 158), (236, 232, 214)),
    "white": tram((222, 218, 204), (222, 218, 204), (168, 170, 168), (40, 62, 128), trim=(30, 48, 116)),
    "blue": tram((82, 116, 158), (218, 218, 206), (96, 122, 154), (236, 232, 214)),
    "lilac": tram((126, 92, 168), (226, 222, 212), (164, 166, 168), (240, 236, 224)),
    "gold": tram((224, 158, 28), (224, 158, 28), (150, 156, 158), (28, 26, 24), door=(150, 26, 28)),
    "orange": tram((206, 82, 24), (232, 214, 176), (222, 206, 172), (236, 204, 120)),
    "ochre": tram((204, 146, 52), (122, 62, 34), (176, 170, 152), (40, 30, 24)),
    "sky": tram((112, 160, 196), (230, 224, 204), (158, 162, 164), (240, 236, 220)),
    # Level crossings
    "signal": car((186, 188, 188), WHITE, frame=(60, 60, 60)),
}

# How the colours lie on the body: numbers known to stock.frag.glsl.
PATTERN = {"UP": 1, "BNSF": 2, "CN": 3, "NS": 4, "CSX": 5, "Amtrak": 6, "coach": 7, **{n: 8 for n in ("red", "green", "white", "blue", "lilac", "gold", "orange", "ochre", "sky")}, "signal": 9}
