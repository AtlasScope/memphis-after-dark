"""Builds streets, walks, car parks, railways and the traffic network.

    python pipeline/roads.py [measure] [core] [wide] [rail] [network]

Without arguments every step runs. Needs the OpenStreetMap and Overture tables, the ground rasters,
the half-metre lidar layers and the aerial pictures named in docs/DATA.md.
"""
import sys

from roads import build

if __name__ == "__main__":
    build.main(sys.argv[1:])
