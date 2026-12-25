"""Builds streets, walks, car parks, railways and the traffic network into public/data/roads.

    python pipeline/roads.py [ground] [core] [wide] [network]

ground   streets below railways, and what was rebuilt since the lidar was flown (ground/earthworks.npz under MAD_RAW)
core     downtown at full detail: kerbs, walks, paint, car parks, tracks, trolley poles (near/, marks.png)
wide     the whole city by the block, and everything that is raised (wide/, decks/)
network  lanes, signals, tracks, parking places, walks and trolley wire (network.bin, parking.bin, walks.bin, wire.bin)

Without arguments all four run in this order; network uses what core has found. Finished blocks stay in
MAD_WORK, so a build that was stopped goes on where it was. Needs the OpenStreetMap and Overture tables,
the ground rasters, the half-metre lidar layers and the aerial pictures named in docs/DATA.md.
"""
import sys

from roads import build

if __name__ == "__main__":
    build.main(sys.argv[1:])
