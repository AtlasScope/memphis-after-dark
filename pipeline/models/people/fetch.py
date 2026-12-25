"""Fetches the raw shapes of the people: python pipeline/models/people/fetch.py

Two archives, about 150 MB together, of which 50 MB are kept in MAD_RAW/people. Everything taken from them is CC0 1.0:

- makehuman: the MakeHuman base mesh with its body shapes, clothes, hair and shoes, packed by the authors of the npm
  package ara3d-data 1.4.0 (the package is CC0 1.0 as well).
- rig: the game engine skeleton of MPFB2 with its weights, from the source archive of anny 0.6.2 on PyPI. The code in that
  archive is under Apache 2.0 and is not used; the data folder has its own CC0 licence, which is kept beside it.
"""
import base64
import hashlib
import io
import sys
import tarfile
import urllib.request
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import RAW  # noqa: E402

HOME = RAW / "people"
SHAPES = (
    "https://registry.npmjs.org/ara3d-data/-/ara3d-data-1.4.0.tgz",
    "sha512",
    base64.b64decode("qgfC8Y6zxFBqHnEQpLPBw77ork592V7IMYHe+UEmNWWqC7qPsPvtYW8VvFeMNxkH7yOGXRmckuMUQL0u1udtGQ==").hex(),
    "package/assets/",
    "makehuman",
    ("LICENSE.txt", "base.pack", "targets.pack", "catalog.json", "proxies/", "textures/"),
)
RIG = (
    "https://files.pythonhosted.org/packages/2f/8b/e62b5ce45f234d0f8ee07956d7fa3ef831debdb427e50b07128e5281e017/anny-0.6.2.tar.gz",
    "sha256",
    "270ef9ce790a940199f79b66556a11f9b90793e4bbe7ce8242f31442cde4c9ea",
    "anny-0.6.2/src/anny/data/mpfb2/",
    "rig",
    ("LICENSE.md", "mesh_metadata/basemesh_vertex_groups.json", "rigs/standard/rig.game_engine.json", "rigs/standard/weights.game_engine.json"),
)


def fetch(url, kind, digest, inside, folder, wanted):
    """Unpacks only what is wanted, and only after the archive has proved to be the one that was looked at."""
    ask = urllib.request.Request(url, headers={"User-Agent": "memphis-3d-research/1.0"})
    data = urllib.request.urlopen(ask, timeout=600).read()
    if hashlib.new(kind, data).hexdigest() != digest:
        raise ValueError(f"{url} is not the archive that these people were made from")
    n = 0
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in archive:
            name = member.name
            if not member.isfile() or not name.startswith(inside) or not name[len(inside):].startswith(wanted):
                continue
            path = PurePosixPath(name[len(inside):])
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"{name} would land outside its folder")
            to = HOME / folder / path
            to.parent.mkdir(parents=True, exist_ok=True)
            to.write_bytes(archive.extractfile(member).read())
            n += 1
    print(f"{folder}: {n} files")


if __name__ == "__main__":
    fetch(*SHAPES)
    fetch(*RIG)
