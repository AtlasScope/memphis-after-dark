"""Runs the steps and writes public/data/roads."""
import os
import pickle
import time
from multiprocessing import get_context

from common import OUT, fresh_dir, write_index

from . import core, corners, earthworks, network, paint, signs, source, wide

# Workers start small instead of inheriting everything that the main process has read, and give memory back at once.
os.environ.setdefault("MALLOC_MMAP_THRESHOLD_", "262144")
os.environ.setdefault("MALLOC_TRIM_THRESHOLD_", "262144")
CLEAN = get_context("forkserver")
CLEAN.set_forkserver_preload(["roads.core", "roads.wide"])


def publish(folder, level, tiles):
    """Writes finished tiles {(x, y): bytes} and their index in one go."""
    (OUT / "roads").mkdir(parents=True, exist_ok=True)
    cut, bare = corners.meet(tiles), corners.clear(tiles)
    if cut or bare:
        print(f"{folder}: {cut} crosswalks stop where another one begins, {bare} short pieces behind a crosswalk lose their lines", flush=True)
    with fresh_dir(OUT / "roads" / folder) as d:
        for (x, y), b in tiles.items():
            (d / f"{x}_{y}.bin").write_bytes(b)
        write_index(d / "index.json", {level: set(tiles)})
    print(f"{folder}: {len(tiles)} tiles, {sum(map(len, tiles.values())) / 1e6:.2f} MB", flush=True)


def write_tiles(folder, level, tiles):
    publish(folder, level, {k: t.write() for k, t in tiles.items() if not t.empty()})


def keep(name, jobs, work, title):
    """Runs jobs in two processes and keeps every result, so that a build that was stopped goes on where it was."""
    folder = source.WORK / name
    folder.mkdir(parents=True, exist_ok=True)
    path = lambda j: folder / ("_".join(map(str, j)) + ".pkl")
    todo = [j for j in jobs if not path(j).exists()]
    t = time.time()
    failed = []
    if todo:
        with CLEAN.Pool(2, maxtasksperchild=1) as pool:
            for k, (j, r) in enumerate([(j, pool.apply_async(work, (j,))) for j in todo]):
                try:
                    path(j).write_bytes(pickle.dumps(r.get(timeout=5400), protocol=4))
                    print(f"  {title} {k + 1}/{len(todo)} {j} {round(time.time() - t)} s", flush=True)
                except Exception as e:  # the others are still worth having
                    failed.append(j)
                    print(f"  {title} {j} failed: {type(e).__name__} {e}", flush=True)
    if failed:
        raise RuntimeError(f"{title}: {len(failed)} failed {failed}")
    return [pickle.loads(path(j).read_bytes()) for j in jobs]


def alone(work, *args):
    """Runs one step in a process of its own, whose memory is free again afterwards."""
    p = CLEAN.Process(target=work, args=args)
    p.start()
    p.join()
    if p.exitcode:
        raise RuntimeError(f"{work.__name__} ended with {p.exitcode}")


def near(only=None):
    if not all(core.portion(b).exists() for b in core.blocks()):
        alone(core.portions)
    jobs = [b for b in core.blocks() if only is None or b in only]
    jobs.sort(key=lambda b: abs(b[0] - 64) + abs(b[1] - 62.5))  # downtown first
    tiles = {}
    for _, part, _ in keep("near", jobs, core.run, "core block"):
        tiles.update(part)
    publish("near", core.LEVEL, tiles)
    paint.sheet(OUT / "roads" / "marks.png")


def far(only=None):
    """The whole city: flat strips by the block, and everything that is raised."""
    if not (source.WORK / "wide_shared.pkl").exists():
        alone(wide.prepare)
    flat, up = {}, {}
    for _, a, b in keep("wide", only or wide.blocks(), wide.run, "city block"):
        flat.update(a), up.update(b)
    publish("wide", wide.LEVEL, flat)
    publish("decks", wide.LEVEL, up)


def traffic():
    parts = [pickle.loads(f.read_bytes())[2] for f in sorted((source.WORK / "near").glob("*.pkl"))]
    network.build(parts)


STEPS = {"ground": earthworks.build, "core": near, "wide": far, "network": traffic, "signs": signs.build}


def main(steps):
    for name, step in STEPS.items():
        if not steps or name in steps:
            step()
