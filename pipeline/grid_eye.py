"""What was read by eye where the rules of grid_match.py and grid_towers.py do not reach.

Each place was judged from the points of the survey, seen from the front, from the side and from above, and where it reaches
from the photograph of June 2025. Supports go by the key of grid_osm.key. Kinds are those of models/grid/structures.py.
"""

# The eight towers beside the Mississippi and McKellar Lake, too large for grid_match.py: kind, height over the level around
# them, metres across the line and along it from where the map has them, and on which of its six arms, left ones first and
# seen along the line, a wire hangs
WATER = {
    (-194284, -146187): ("deltatall", 88.2, 4.5, 1.0),
    (-195895, -133464): ("deltatall", 98.3, 4.1, 2.9),
    (-207847, -95332): ("deltatall", 95.2, 4.3, -10.8),
    (-222354, -87622): ("deltatall", 91.8, 0.4, 9.1),
    (-164098, -129256): ("doubletall", 63.1, 0.1, -0.8, [1, 1, 0, 1, 0, 0]),
    (-165186, -139881): ("doubletall", 76.8, 2.5, -1.3, [1, 1, 0, 1, 0, 0]),
    (-166215, -148683): ("doubletall", 78.1, -2.4, -2.2, [1, 0, 0, 1, 1, 0]),
    (-167334, -159675): ("doubletall", 76.4, 0.0, 1.3, [1, 1, 0, 1, 0, 0]),
}

# Supports of which the survey shows too little for a program, or that stand further from their place on the map than one
# would look: kind, height, metres across the line and along it. A minus before the kind: its arms point the other way
SEEN = {
    # Lattice towers beside their place on the map
    (-143480, -217745): ("double", 36.5, -6.5, -7.0),
    (-143401, -217161): ("double", 36.5, 4.4, 14.2),
    (524207, 381486): ("deltaend", 36.5, -0.5, 17.0),
    (701741, 75748): ("waist", 26.2, -1.3, 8.2),
    # Low ones for flat lines, near substations and under other lines
    (587814, 84022): ("deltaend", 27.5, 0.0, 0.0),
    (648432, 205924): ("deltaend", 26.4, 0.5, 0.0),
    (-234025, -70434): ("deltaend", 34.0, 0.0, 0.0),
    (-233562, -64042): ("deltaend", 31.0, 0.0, 0.0),
    (342151, -150002): ("waist", 21.6, -0.5, -0.5),
    (185097, 162841): ("waist", 21.6, -0.9, 1.4),
    (485416, 301256): ("waist", 22.7, 5.0, -4.3),
    (63334, 76446): ("umbrella", 21.0, 0.6, -0.3),
    # Three poles with a beam, where lines turn or end
    (263531, -209665): ("three161", 17.0, -1.0, -0.7),
    (343806, -98938): ("three161", 17.5, -1.3, 0.3),
    (568559, 65124): ("three161", 15.4, 2.0, 2.0),
    (568761, 63116): ("three161", 15.0, -0.8, -1.3),
    (185004, 281518): ("three161", 18.3, 2.3, 0.7),
    (336221, -149394): ("three115", 17.3, 1.0, -0.5),
    (337417, -148444): ("three161", 13.8, 0.0, 0.0),
    (340661, -146497): ("three161", 14.6, -3.0, 0.0),
    (622777, 33734): ("three161", 14.7, 0.0, 0.0),
    (139665, 268799): ("three115", 13.3, 0.0, 2.2),
    (284775, 107475): ("three115", 13.3, 0.0, 0.0),
    (286179, 106101): ("three115", 14.8, 0.0, 0.0),
    (-20427, -149518): ("three161", 23.2, 0.0, 0.0),
    (-19095, -149515): ("three161", 23.2, 0.0, 0.0),
    # Two poles
    (-63074, -170371): ("hframe161", 15.0, 0.0, -1.0),
    (569741, 66180): ("hframe161", 13.6, 0.3, -1.3),
    (184738, 281102): ("hframe161", 14.2, 0.0, 0.0),
    (16394, 142909): ("hframe115", 21.5, 1.0, -0.8),
    (64771, 114996): ("hframe115", 22.8, 0.7, -1.3),
    (-5037, 201127): ("hframe115", 14.9, 2.4, 1.7),
    (-1697, 225779): ("hframe115", 16.1, 0.5, 0.2),
    (14251, 163083): ("hframe115", 19.8, 0.0, -1.3),
    (59528, 297338): ("hframe115", 15.6, 0.6, -1.0),
    (106067, 270476): ("hframe115", 16.8, 0.0, -0.5),
    # One pole; beside a crown the crown was taken for it
    (235703, -276209): ("singlestrut", 32.5, 0.0, 0.0),
    (302008, -276344): ("singlestrut", 32.0, 9.7, 0.0),
    (-187344, -207399): ("singlestrut", 25.5, 0.0, -1.0),
    (-185806, -206302): ("-singlestrut", 27.0, 0.0, -2.0),
    (475351, -235956): ("post", 23.5, -1.2, 0.0),
    (-139027, -126454): ("singlestrut", 31.2, -2.1, 0.0),
    (-10538, -124975): ("singlestrut", 29.5, -0.5, 0.0),
    (-9022, -96831): ("singlestrut", 29.5, -3.4, 0.5),
    (-8809, -129952): ("singlestrut", 30.3, 0.8, 0.5),
    (-10403, -78963): ("singlestrut", 27.0, -1.5, 0.0),
    (174577, -12468): ("-singlestrut", 31.4, -1.5, -12.5),
    (126042, 58179): ("-singlestrut", 27.0, -1.0, 0.0),
    (199803, 62693): ("-singlestrut", 22.8, -0.7, 1.0),
    (169241, -686): ("tee", 13.8, 0.5, -0.3),
}

# The lines from the gas plant to the old yard at Allen are younger than the survey, and one there was moved. In the photograph
# they run on steel poles that lean as far as a lattice tower of 37 metres beside them would at 30. Kind and usual height
YOUNGER = {
    **{k: ("singlestrut", 30.0) for k in ((-164913, -162450), (-165046, -163892), (-164415, -165811), (-164708, -168902), (-164869, -171072), (-165098, -172903), (-165168, -173836), (-163937, -173359), (-161893, -172555))},
    **{k: ("singlestrut", 30.0) for k in ((-161128, -162192), (-160860, -162211), (-161193, -163766), (-161029, -163786), (-161731, -171958), (-161939, -172097), (-160398, -172228))},
    **{k: ("davit", 30.0) for k in ((-161283, -165585), (-161520, -168332), (-161713, -170592))},
    **{k: ("singlestrut", 29.0) for k in ((-159152, -162284), (-159466, -164423), (-159602, -165784), (-161473, -165166), (-163009, -164483), (-164694, -163704), (-164277, -171027))},
    # Two of the frames of the line across West Memphis: the survey of 2023 shows no lattice tower there
    (-232649, 44200): ("hframe161", 16.5),
    (-226116, 43460): ("hframe161", 16.5),
}

# The map has a tower or a corner here, but the survey shows wires that pass in the middle of their span, and so does the
# photograph
NOTHING = {
    (-166710, -203925), (-104542, -169917), (-19792, -147915), (199438, -151158), (335536, -149420), (301943, 64643),
    (213845, 108331), (300751, 85753), (380611, 94716), (598658, 84508), (600420, 84699), (648712, 308239),
}

# Towers inside substations that the map lacks: east, north, metres to keep clear around them, kind, height, which way they
# look, and whether the line that ends beside them ends on them
LACKING = (
    (4757.1, -5078.6, 6.0, "strain", 36.75, (0.0, 1.0), False),  # Millbranch: no wires are left on it
    (8698.3, -1126.2, 6.0, "waist", 23.5, (-0.219, -0.976), True),  # Poplar Avenue
    (3204.1, 3820.9, 4.0, "umbrella", 21.0, (1.0, 0.0), True),  # North Primary
    (28608.3, 3374.2, 9.5, None, 85.6, (0.0, 1.0), False),  # Cordova: a radio mast, drawn with the others of the city
)
