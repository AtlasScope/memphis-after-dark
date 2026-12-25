"""Where the towers stand and how high they are.

Places, turns and heights were measured in the USGS 3D Elevation Program lidar of March 2017 (vertical datum NAVD88) and
checked against USDA NAIP imagery of 10 June 2025 and photographs. Turns are fits to the wall lines, good to about 0.3 degrees. Local metres: east and north of 35.145 N, 90.06 W.
"""

DATUM = 56.092  # NAVD88 height of scene height 0

# id: (east, north, degrees counter-clockwise from east to the building's own u axis, ground in NAVD88 metres)
SITES = {
    "n100main": (810.3, 304.2, -18.2, 80.9),
    "rj": (636.9, 240.9, -18.0, 83.0),
    "indigo_rv": (696.2, 295.7, -18.0, 81.9),
    "lincoln": (735.0, 194.3, -18.2, 81.0),
    "courtsq": (750.0, 113.7, -18.2, 82.2),
    "exchange": (760.8, 22.9, -18.3, 80.3),
    "sterick": (924.7, -31.0, -18.3, 78.0),
    "fhorizon": (837.9, -79.6, -18.1, 78.0),
    "ibank": (649.9, -131.3, -17.9, 79.4),
    "omp": (997.0, 189.4, -17.3, 76.1),
    "goodwyn": (743.9, -24.5, -17.9, 79.9),
}
