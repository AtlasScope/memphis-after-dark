"""Rebuilds every model of the riverfront: python pipeline/models/riverfront/build.py [name ...]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from riverfront import area  # noqa: E402

if __name__ == "__main__":
    area.publish(set(sys.argv[1:]))
