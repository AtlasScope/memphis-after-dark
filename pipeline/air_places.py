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
