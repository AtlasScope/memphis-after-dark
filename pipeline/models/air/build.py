"""Builds the models of aircraft, the ramp and the airport: python3 pipeline/models/air/build.py [fleet] [airfield] [airport] [around]"""
import sys
from pathlib import Path

here = Path(__file__).resolve()
sys.path[:0] = [str(here.parents[2]), str(here.parents[1])]

if __name__ == "__main__":
    want = sys.argv[1:] or ["fleet", "airfield", "airport", "around"]
    if "fleet" in want:
        from models.air import fleet
        fleet.report(fleet.build())
    if "airfield" in want:
        from models.air import airfield
        airfield.build()
    if "airport" in want:
        from models.air import airport
        airport.build()
    if "around" in want:
        from models.air import around
        around.build()
