"""Everything the road traffic of the page is built from. Run one part or all:

    python traffic.py tables    src/city/roadTables.ts: hours, days, months, holidays, the closure of 2021
    python traffic.py flows     public/data/traffic/flows.bin: vehicles a day on every street
    python traffic.py routes    public/data/traffic/routes.bin: trips through downtown and over the bridges
    python traffic.py buses     public/data/traffic/buses.bin: the timetable of MATA
    python traffic.py lots      public/data/traffic/lots.bin: stalls of the car parks outside downtown, places at the
                                kerbs of downtown, and the top decks of garages
    python traffic.py vehicles  public/data/models/vehicles.bin

flows, routes and buses name streets and lanes by their numbers, so they have to be built again after every change of
public/data/roads/network.bin. The page compares a fingerprint and falls back to usual values when they do not match.
lots reads the heights of the garages from the published buildings: run it again when those have changed.
"""
import sys

import numpy as np

from common import OUT

DATA = OUT / "traffic"


def tables():
    import traffic_tables

    traffic_tables.main()


def flows():
    """One byte per street for the traffic of one direction (eighths of a power of two), one for the share of trucks."""
    import traffic_flows
    from traffic_net import net, write_columns

    F = traffic_flows.streets()
    N = net()
    code = np.clip(np.round(np.log2(np.maximum(F["per"], 1)) * 14), 0, 255)
    write_columns(DATA / "flows.bin", dict(network=N.fingerprint(), streets=N.streets), [("day", code, 1), ("single", np.clip(np.round(F["su"] * 250), 0, 255), 1), ("rigs", np.clip(np.round(F["comb"] * 250), 0, 255), 1)])


def routes():
    import traffic_publish

    traffic_publish.routes(DATA / "routes.bin")


def buses():
    import traffic_buses

    traffic_buses.main(DATA / "buses.bin")


def lots():
    import traffic_lots

    traffic_lots.main(DATA / "lots.bin")


def vehicles():
    from models.vehicles import pack

    pack.build()


PARTS = dict(tables=tables, flows=flows, routes=routes, buses=buses, lots=lots, vehicles=vehicles)

if __name__ == "__main__":
    for part in sys.argv[1:] or PARTS:
        print(part, flush=True)
        PARTS[part]()
