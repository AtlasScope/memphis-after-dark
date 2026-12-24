"""Runs the steps and writes public/data/roads."""
import json
import time

from common import OUT, fresh_dir, write_index

from . import core, paint


def write_tiles(folder, level, tiles):
    with fresh_dir(OUT / "roads" / folder) as d:
        size = 0
        for (x, y), t in tiles.items():
            if t.empty():
                continue
            b = t.write()
            size += len(b)
            (d / f"{x}_{y}.bin").write_bytes(b)
        write_index(d / "index.json", {level: {k for k, t in tiles.items() if not t.empty()}})
    print(f"{folder}: {len(tiles)} tiles, {size / 1e6:.2f} MB")


def main(steps, clip=None):
    t = time.time()
    (OUT / "roads").mkdir(parents=True, exist_ok=True)
    if not steps or "core" in steps:
        c = core.Core(clip=clip)
        print("prepared", round(time.time() - t), "s", flush=True)
        c.plan()
        print("planned", round(time.time() - t), "s", flush=True)
        c.levels()
        print("levels", round(time.time() - t), "s", flush=True)
        write_tiles("near", core.LEVEL, c.tiles())
        paint.sheet(OUT / "roads" / "marks.png")
        print("written", round(time.time() - t), "s", flush=True)
        return c
