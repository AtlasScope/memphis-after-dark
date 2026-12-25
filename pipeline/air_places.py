"""Plain names for the airports and aircraft types that occur in the recorded nights.

Kept as a table so that the published files carry words a visitor knows instead of codes. City names follow the
airport names of OurAirports (public domain); a second airport of a city says which one it is.
"""

CITY = {
    "ATL": "Atlanta", "ORD": "Chicago O'Hare", "DFW": "Dallas/Fort Worth", "IAH": "Houston", "CLT": "Charlotte", "SDF": "Louisville",
    "DTW": "Detroit", "~Latin America": "Latin America", "MIA": "Miami", "EWR": "Newark", "DEN": "Denver", "MCO": "Orlando", "LGA": "New York LaGuardia",
    "MSP": "Minneapolis", "LAX": "Los Angeles", "BOS": "Boston", "PHL": "Philadelphia", "OAK": "Oakland", "BNA": "Nashville", "ANC": "Anchorage",
    "PHX": "Phoenix", "DCA": "Washington National", "JFK": "New York Kennedy", "TPA": "Tampa", "AUS": "Austin", "YYZ": "Toronto", "FLL": "Fort Lauderdale",
    "IND": "Indianapolis", "ONT": "Ontario, California", "IAD": "Washington Dulles", "SLC": "Salt Lake City", "RDU": "Raleigh-Durham", "MDW": "Chicago Midway",
    "BWI": "Baltimore", "SEA": "Seattle", "SAT": "San Antonio", "LAS": "Las Vegas", "HOU": "Houston Hobby", "GSP": "Greenville-Spartanburg", "RIC": "Richmond",
    "BHM": "Birmingham", "SJU": "San Juan, Puerto Rico", "~Pacific": "across the Pacific", "LCK": "Columbus, Ohio", "CLE": "Cleveland", "OMA": "Omaha",
    "HNL": "Honolulu", "DJT": "Palm Beach", "TLH": "Tallahassee", "LBB": "Lubbock", "SMF": "Sacramento", "GEG": "Spokane", "SAN": "San Diego", "CHS": "Charleston",
    "DAL": "Dallas Love Field", "MHT": "Manchester, New Hampshire", "OKC": "Oklahoma City", "TUL": "Tulsa", "YVR": "Vancouver", "YMX": "Montreal", "PDX": "Portland, Oregon",
    "CDG": "Paris", "MSY": "New Orleans", "MCI": "Kansas City", "GSO": "Greensboro", "MSN": "Madison", "MKE": "Milwaukee", "ELP": "El Paso", "STL": "St. Louis",
    "YYC": "Calgary", "RSW": "Fort Myers", "PIT": "Pittsburgh", "CHA": "Chattanooga", "ORF": "Norfolk", "JAX": "Jacksonville", "FNT": "Flint", "YWG": "Winnipeg",
    "TYS": "Knoxville", "SHV": "Shreveport", "SWF": "Newburgh, New York", "BUF": "Buffalo", "ABE": "Allentown", "CAE": "Columbia, South Carolina", "YOW": "Ottawa",
    "MDT": "Harrisburg", "DAY": "Dayton", "RST": "Rochester, Minnesota", "BDL": "Hartford", "SGF": "Springfield, Missouri", "FSD": "Sioux Falls", "MTY": "Monterrey",
    "CVG": "Cincinnati", "DHN": "Dothan", "SYR": "Syracuse", "GRR": "Grand Rapids", "BUR": "Burbank", "PWM": "Portland, Maine", "SFO": "San Francisco", "BOI": "Boise",
    "CID": "Cedar Rapids", "ICT": "Wichita", "LFT": "Lafayette", "FWA": "Fort Wayne", "GJT": "Grand Junction", "LGG": "Liege", "CSG": "Columbus, Georgia",
    "TUS": "Tucson", "PVD": "Providence", "ABQ": "Albuquerque", "ALB": "Albany", "FAR": "Fargo", "BMI": "Bloomington", "GDL": "Guadalajara", "RNO": "Reno",
    "COS": "Colorado Springs", "BFM": "Mobile", "YEG": "Edmonton", "SAV": "Savannah", "HRL": "Harlingen", "AFW": "Fort Worth Alliance", "~Atlantic": "across the Atlantic",
    "ROC": "Rochester, New York", "ATW": "Appleton", "RFD": "Rockford", "SBN": "South Bend", "SNA": "Santa Ana", "SBD": "San Bernardino", "SJC": "San Jose",
    "CGN": "Cologne", "STN": "London Stansted", "ROA": "Roanoke", "DSM": "Des Moines", "EVV": "Evansville", "LRD": "Laredo", "AEX": "Alexandria", "HSV": "Huntsville",
    "NRT": "Tokyo", "HTS": "Huntington", "SFB": "Sanford", "TVF": "Thief River Falls", "CA-1291": "Quebec", "VCP": "Campinas", "SJO": "San Jose, Costa Rica",
    "MQY": "Smyrna, Tennessee", "OPF": "Miami Opa-locka", "ORL": "Orlando Executive", "FRG": "Farmingdale", "ARA": "New Iberia", "MMU": "Morristown",
    "PIE": "St. Petersburg", "ISM": "Kissimmee", "JAN": "Jackson, Mississippi", "ACT": "Waco", "TEB": "Teterboro",
}

# ICAO type: (name shown, model that stands for it, length relative to that model)
TYPES = {
    "B763": ("Boeing 767-300F", "b763", 1), "B762": ("Boeing 767-200F", "b763", 0.882), "B764": ("Boeing 767-400", "b763", 1.11),
    "B752": ("Boeing 757-200F", "b752", 1), "B753": ("Boeing 757-300", "b752", 1.15), "B77L": ("Boeing 777F", "b77l", 1), "B77W": ("Boeing 777-300", "b77l", 1.16),
    "MD11": ("MD-11F", "md11", 1), "A306": ("Airbus A300-600F", "a306", 1), "A30B": ("Airbus A300-600F", "a306", 1),
    "B744": ("Boeing 747-400F", "b744", 1), "B748": ("Boeing 747-8F", "b744", 1.08), "A333": ("Airbus A330", "b77l", 0.95),
    "B738": ("Boeing 737-800", "b738", 1), "B737": ("Boeing 737-700", "b738", 0.85), "B739": ("Boeing 737-900", "b738", 1.067), "B38M": ("Boeing 737 MAX 8", "b738", 1),
    "B39M": ("Boeing 737 MAX 9", "b738", 1.067), "B734": ("Boeing 737-400F", "b738", 0.92),
    "A319": ("Airbus A319", "a320", 0.9), "A320": ("Airbus A320", "a320", 1), "A321": ("Airbus A321", "a320", 1.185), "A20N": ("Airbus A320neo", "a320", 1), "A21N": ("Airbus A321neo", "a320", 1.185),
    "BCS1": ("Airbus A220-100", "a320", 0.93), "BCS3": ("Airbus A220-300", "a320", 1.03), "B712": ("Boeing 717", "b712", 1), "MD80": ("MD-80", "b712", 1.19),
    "E75L": ("Embraer 175", "e75l", 1), "E75S": ("Embraer 175", "e75l", 1), "E170": ("Embraer 170", "e75l", 0.944), "E190": ("Embraer 190", "e75l", 1.14),
    "CRJ9": ("CRJ-900", "crj9", 1), "CRJ7": ("CRJ-700", "crj9", 0.892), "CRJ2": ("CRJ-200", "crj9", 0.736), "E145": ("Embraer 145", "crj9", 0.82), "E45X": ("Embraer 145", "crj9", 0.82), "E135": ("Embraer 135", "crj9", 0.73),
    "AT72": ("ATR 72", "at72", 1), "AT73": ("ATR 72", "at72", 1), "AT75": ("ATR 72", "at72", 1), "AT76": ("ATR 72", "at72", 1), "AT43": ("ATR 42", "at72", 0.835), "AT45": ("ATR 42", "at72", 0.835),
    "C408": ("Cessna SkyCourier", "c408", 1), "C208": ("Cessna Caravan", "c208", 1), "C17": ("C-17A", "c17", 1), "C130": ("C-130", "c17", 0.56), "C30J": ("C-130J", "c17", 0.56),
    "H60": ("Helicopter", "ec30", 1.4),
}

# Private and public-service aircraft are shown by kind only, never by type or registration.
KIND_MODEL = {"ga": ("Light aircraft", "c172", 1), "bizjet": ("Business jet", "c680", 1), "heli": ("Helicopter", "ec30", 1), "turboprop": ("Turboprop", "b350", 1), "mil": ("Military aircraft", "c680", 0.85),
              "narrow": ("Business jet", "c680", 1.5), "regional": ("Business jet", "c680", 1.3), "heavy": ("Cargo aircraft", "b763", 1)}

LOW_WING = {"P28A", "P28R", "P28B", "P32R", "PA28", "PA32", "BE33", "BE35", "BE36", "M20P", "M20T", "SR20", "SR22", "S22T", "PA46", "P46T", "DA40", "RV12", "RV7", "RV8", "RV10", "PA24", "PA38", "AA5", "LGEZ", "TBM7", "TBM8", "TBM9", "EPIC"}
TWIN = {"PA30", "PA31", "PA34", "PA44", "BE55", "BE58", "BE76", "BE95", "DA42", "DA62", "C310", "C340", "C414", "C421", "AEST", "BE50", "BE60"}
KING = {"BE20", "BE30", "BE9L", "BE9T", "B350", "BE10", "SW4", "E120", "MU2", "PC12", "PAY3", "C425", "C441"}
BIG_JET = {"GLF4", "GLF5", "GLF6", "GLEX", "GL5T", "GL7T", "GA5C", "GA6C", "F900", "FA7X", "FA8X", "CL60", "CL35", "CL30", "E55P", "C68A", "C680", "C700", "H25B", "F2TH", "GALX", "G280", "LJ60"}


def painted(p):
    """Moves the taxi lane in the pocket between two hub halls onto its paint, as seen in the aerial picture of June 2025.

    The map draws it fifteen metres too close to the tails: an aircraft pushed back onto it would cut its neighbour's wing.
    """
    e, n = p
    line = -9207.7 - (e - 8040.8) * 0.0358
    return (e, line) if 8035 < e < 8440 and 6 < line - n < 19 else (e, n)


# Stands outside the hub's main rows, read from the same picture: largest type, middle of the aircraft, where its line leaves
# the lane. M: the ramp of the maintenance hangars. F2: the Caravans of Feeder City. R: gates without a bridge along the
# south-west arm of the concourse; R5 to R7 are assumed, on the bare concrete where Concourse A stood.
MORE_STANDS = {
    "M1": ("777", (9163.0, -9962.0), (9161.5, -10061.6)), "M2": ("777", (9254.0, -9965.0), (9253.5, -10064.6)), "M3": ("777", (9345.8, -9967.0), (9344.5, -10067.4)),
    "M4": ("777", (9437.5, -9970.0), (9436.0, -10070.0)), "M5": ("MD11", (9375.0, -10172.0), (9377.0, -10068.5)), "M6": ("MD11", (9451.0, -10158.0), (9452.6, -10071.0)),
    "M7": ("MD11", (9512.0, -10158.0), (9514.0, -10069.0)), "M8": ("767", (8736.0, -9977.0), (8769.0, -9914.0)), "M9": ("757", (8788.0, -10007.0), (8823.0, -9944.0)),
    "F2-1": ("C208", (6984.3, -8623.4), (6993.7, -8602.3)), "F2-2": ("C208", (6994.6, -8645.9), (7004.0, -8624.8)), "F2-3": ("C208", (7004.9, -8582.8), (6995.3, -8604.4)),
    "F2-4": ("C208", (7016.0, -8605.0), (7006.4, -8626.6)), "F2-5": ("C208", (7045.6, -8569.5), (7036.0, -8591.1)), "F2-6": ("C208", (7056.4, -8591.5), (7046.8, -8613.1)),
    "R1": ("", (7086.0, -11516.0), (7122.0, -11553.0)), "R2": ("", (7059.0, -11550.0), (7097.0, -11587.0)), "R3": ("", (7035.0, -11585.0), (7072.0, -11619.0)),
    "R4": ("", (6998.5, -11621.0), (7047.6, -11683.5)), "R5": ("", (7317.0, -11250.0), (7264.0, -11303.0)), "R6": ("", (7335.0, -11296.0), (7282.0, -11349.0)),
    "R7": ("", (7366.0, -11326.0), (7313.0, -11379.0)),
}
# Caravans roll out forwards and turn in their own length, towards these points of the next lane.
AHEAD = {"F2-1": (7006.4, -8626.6), "F2-2": (7018.0, -8647.0), "F2-3": (7036.0, -8591.1), "F2-4": (7046.8, -8613.1)}
# Behind these the apron ends, so they are pushed back into place from the lane ahead.
NOSE_OUT = {"F2-1", "F2-2", "A1", "A2"}
# Lanes to them that the map leaves out.
MORE_LANES = [
    [(7047.6, -11683.5), (7072.0, -11619.0), (7097.0, -11587.0), (7122.0, -11553.0), (7139.8, -11525.0)],
    [(7073.0, -8647.0), (7050.0, -8654.0), (7034.0, -8655.0), (7018.0, -8647.0), (7006.4, -8626.6), (6995.3, -8604.4), (6986.5, -8588.0)],
    [(7050.0, -8654.0), (7046.8, -8613.1), (7036.0, -8591.1), (7027.0, -8573.0)],
    # Between the two rows of private jets; the map leads its lane through the hangar.
    [(8311.0, -9959.0), (8335.0, -9941.0), (8360.0, -9932.5), (8446.0, -9932.0)],
]
# Lines to the four stands of the south cargo ramp that the map lacks, read from the same picture.
MORE_LINES = [
    [(8276.0, -10522.1), (8285.6, -10516.6), (8293.0, -10506.4), (8295.8, -10492.9), (8291.1, -10479.4), (8283.4, -10470.8), (8277.5, -10463.4), (8273.2, -10447.7), (8270.1, -10433.8)],
    [(8338.8, -10505.8), (8348.4, -10498.5), (8353.2, -10485.5), (8352.6, -10469.8), (8347.1, -10459.1), (8339.1, -10451.4), (8335.1, -10442.2), (8333.2, -10435.1)],
    [(8276.0, -10522.1), (8286.2, -10523.0), (8295.4, -10528.9), (8301.8, -10538.2), (8305.0, -10551.1), (8303.7, -10565.8), (8304.1, -10578.8), (8307.4, -10593.5), (8310.3, -10605.5)],
    [(8338.8, -10505.8), (8348.9, -10504.4), (8360.0, -10508.2), (8370.2, -10516.9), (8375.3, -10528.0), (8374.8, -10541.8), (8373.3, -10554.8), (8375.3, -10567.7), (8379.0, -10580.6), (8382.5, -10593.9)],
]

# Aircraft that stood on ramps the recorded traffic hardly uses when the region was photographed on 10 June 2025: model,
# paint, middle of the main gear, heading, size against the model. Those on the stands above are left out.
RESIDENTS = [
    ("b738", "plain", 8480.5, -12230.0, 0, 0.92), ("b738", "plain", 7208.0, -9949.0, 254, 1.0), ("c17", "airforce", 8463.5, -13267.5, 90, 1.0),
    ("b350", "private1", 7426.5, -10062.5, 270, 1.0), ("b350", "private3", 7427.5, -10078.0, 270, 1.0), ("b350", "private2", 7422.0, -10093.5, 270, 1.0),
    ("b350", "private4", 7423.0, -10108.0, 270, 0.92), ("b350", "private5", 7422.7, -10156.5, 270, 0.95),
    ("pa28", "private2", 8357.0, -9996.0, 270, 1.15), ("c172", "private1", 7020.5, -10050.5, 90, 1.1),
]
