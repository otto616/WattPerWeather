#!/usr/bin/env python3
"""Build web/public/data/relief.json: ground elevation on two grids (the whole peninsula, coarse, and
Catalonia, finer) from the Open-Meteo Elevation API (Copernicus DEM, 90 m).

It is run once, by hand, and the result is committed: the running platform does not call this API.
Each coordinate costs 1 unit of the Open-Meteo rate limit (600 per minute), so requests are spaced out.

    python3 scripts/build_relief.py            # about 10 minutes
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://api.open-meteo.com/v1/elevation"
BATCH = 100
PAUSE = 14  # seconds between calls: ~430 units per minute, under the 600 limit

GRIDS = {
    # name: (lon_min, lon_max, lat_max, lat_min, step in degrees). Rows run north to south.
    "iberia": (-10.9, 4.9, 44.7, 35.3, 0.3),
    "catalonia": (0.1, 3.4, 42.95, 40.45, 0.06),
}


def axis(start, stop, step):
    n = int(round(abs(stop - start) / step)) + 1
    sign = 1 if stop >= start else -1
    return [round(start + sign * step * i, 4) for i in range(n)]


def fetch(points):
    lats = ",".join(str(p[0]) for p in points)
    lons = ",".join(str(p[1]) for p in points)
    for attempt in range(6):
        try:
            with urllib.request.urlopen(f"{URL}?latitude={lats}&longitude={lons}", timeout=40) as r:
                return json.load(r)["elevation"]
        except urllib.error.HTTPError as exc:
            wait = 30 * (attempt + 1) if exc.code == 429 else 5 * (attempt + 1)
            print(f"  HTTP {exc.code}, waiting {wait} s", file=sys.stderr)
            time.sleep(wait)
        except OSError as exc:
            print(f"  {exc}, retrying", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    raise SystemExit("the elevation API did not answer; try again later")


def main():
    out = {}
    for name, (lon0, lon1, lat0, lat1, step) in GRIDS.items():
        lons, lats = axis(lon0, lon1, step), axis(lat0, lat1, step)
        points = [(lat, lon) for lat in lats for lon in lons]
        print(f"{name}: {len(lons)} x {len(lats)} = {len(points)} points, {-(-len(points) // BATCH)} requests")
        heights = []
        for i in range(0, len(points), BATCH):
            heights += [max(0, int(round(h))) for h in fetch(points[i:i + BATCH])]
            time.sleep(PAUSE)
        out[name] = {"lon0": lon0, "lat0": lat0, "step": step, "cols": len(lons), "rows": len(lats), "h": heights}
    out["source"] = "Open-Meteo Elevation API (Copernicus DEM GLO-90)"
    path = Path(__file__).resolve().parent.parent / "web" / "public" / "data" / "relief.json"
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(f"written {path} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
