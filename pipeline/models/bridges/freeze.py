"""Keeps the measured numbers in the repository.

The bridges were measured in USGS 3DEP lidar (Shelby County 2017, Memphis 2011, MO-AR 2014, AR Eastern 2023),
the National Bridge Inventory, the FAA obstacle file and the 2021 fracture report. The survey is one JSON file
outside the repository; this copies it here without spaces so that the build needs nothing else.

    python pipeline/models/bridges/freeze.py path/to/survey.json
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main(path):
    d = json.loads(Path(path).read_text())
    text = json.dumps(d, separators=(",", ":"), ensure_ascii=False)
    (HERE / "survey.json").write_text(text)
    print("survey.json", len(text), "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
