"""Daily river stage at Memphis since 1885, packed so any date can be shown at its recorded level.

Input: river/stage_daily.csv in the raw data folder (USGS 07032000 and US Army Corps of Engineers, see docs/SOURCES.md).
Output: public/data/water/stage.bin, gzip: u32 first day (days since 1970), u32 count, then i16 daily changes in
hundredths of a foot (-32768 marks a day without a reading).
"""
import csv
import datetime
import struct

import numpy as np

from common import OUT, RAW, gz

MISSING = -32768


def main():
    epoch = datetime.date(1970, 1, 1)
    rows = [(datetime.date.fromisoformat(r["date"]), r["stage_ft"]) for r in csv.DictReader(open(RAW / "river/stage_daily.csv"))]
    first, last = rows[0][0], rows[-1][0]
    v = np.full((last - first).days + 1, np.nan)
    for d, s in rows:
        if s:
            v[(d - first).days] = float(s)
    # Short gaps are bridged; the river does not jump.
    ok = np.flatnonzero(~np.isnan(v))
    for a, b in zip(ok, ok[1:]):
        if 1 < b - a <= 10:
            v[a:b] = np.interp(np.arange(a, b), [a, b], [v[a], v[b]])
    level = np.round(v * 100)
    out, prev = np.empty(len(v), np.int16), 0
    for i, x in enumerate(level):
        if np.isnan(x):
            out[i] = MISSING
        else:
            out[i] = int(x) - prev
            prev = int(x)
    data = gz(struct.pack("<iI", (first - epoch).days, len(v)) + out.astype("<i2").tobytes())
    (OUT / "water").mkdir(parents=True, exist_ok=True)
    (OUT / "water/stage.bin").write_bytes(data)
    print("stage.bin", len(data), first, last, "missing", int(np.isnan(v).sum()))


if __name__ == "__main__":
    main()
