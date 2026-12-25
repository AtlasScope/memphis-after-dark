"""Builds the five river bridges: public/data/models/bridges.bin, src/city/crossings.json and
pipeline/models/bridge_extents.json.

python pipeline/models/bridges.py     needs MAD_RAW/ground and MAD_RAW/osm for the feet of the ramps, MAD_RAW/fonts for the signs

The parts are in the package of the same name beside this file.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]

from bridges import job  # noqa: E402  (a package wins over a module of the same name)

if __name__ == "__main__":
    job.main(sys.argv[1:])
