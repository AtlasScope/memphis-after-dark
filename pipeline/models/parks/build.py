"""Rebuilds every model of the river parks: python pipeline/models/parks/build.py [group ...]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from parks import area  # noqa: E402

if __name__ == "__main__":
    area.publish(set(sys.argv[1:]))
