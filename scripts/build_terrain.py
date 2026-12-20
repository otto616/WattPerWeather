#!/usr/bin/env python3
"""Builds web/public/data/terrain.bin: a real elevation model of Catalonia and its surroundings (land and sea floor).

Source: Terrain Tiles on AWS Open Data (Terrarium PNG, zoom 9, no key). They merge SRTM, NASADEM, EU-DEM and ETOPO1;
the credit is on the web footer. The tiles are downloaded once (about 100 files, 10 MB) and resampled to an equirectangular
grid; only the result is kept in the repository (about 2 MB, 16 bit).

    python3 scripts/build_terrain.py            # needs numpy and Pillow

Run it by hand once; the web works without the file only as the old flat SVG map.
"""
import io
import json
import math
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ZOOM = 9
LON0, LON1 = -1.0, 4.6          # west, east
LAT0, LAT1 = 39.6, 43.7         # south, north
WIDTH = 1024                    # output columns
COS_LAT = math.cos(math.radians(41.7))
OFFSET, SCALE = 2800.0, 10.0    # uint16 = (metres + OFFSET) * SCALE, 0.1 m steps
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
OUT = Path(__file__).resolve().parent.parent / "web" / "public" / "data"


def tile_xy(lon, lat, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def fetch(args):
    z, x, y = args
    for attempt in range(4):
        try:
            with urllib.request.urlopen(URL.format(z=z, x=x, y=y), timeout=30) as r:
                return (x, y), np.asarray(Image.open(io.BytesIO(r.read())).convert("RGB"), dtype=np.float32)
        except Exception as error:  # network hiccup: wait and retry
            time.sleep(1.5 * (attempt + 1))
            last = error
    raise SystemExit(f"tile {z}/{x}/{y} failed: {last}")


def main():
    x0, y1 = tile_xy(LON0, LAT0, ZOOM)      # south-west corner (y grows southwards)
    x1, y0 = tile_xy(LON1, LAT1, ZOOM)      # north-east corner
    tx0, tx1, ty0, ty1 = int(x0), int(x1), int(y0), int(y1)
    jobs = [(ZOOM, x, y) for y in range(ty0, ty1 + 1) for x in range(tx0, tx1 + 1)]
    print(f"{len(jobs)} tiles at zoom {ZOOM}…", flush=True)
    with ThreadPoolExecutor(8) as pool:
        tiles = dict(pool.map(fetch, jobs))
    mosaic = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), dtype=np.float32)
    for (x, y), rgb in tiles.items():
        mosaic[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256] = rgb[..., 0] * 256 + rgb[..., 1] + rgb[..., 2] / 256 - 32768
    print("mosaic", mosaic.shape, "min/max", float(mosaic.min()), float(mosaic.max()), flush=True)

    height = round(WIDTH * (LAT1 - LAT0) / ((LON1 - LON0) * COS_LAT))
    lons = LON0 + (np.arange(WIDTH) + 0.5) / WIDTH * (LON1 - LON0)
    lats = LAT1 - (np.arange(height) + 0.5) / height * (LAT1 - LAT0)
    n = 2 ** ZOOM
    px = ((lons + 180.0) / 360.0 * n - tx0) * 256 - 0.5
    py = ((1.0 - np.arcsinh(np.tan(np.radians(lats))) / math.pi) / 2.0 * n - ty0) * 256 - 0.5
    ix = np.clip(np.floor(px).astype(int), 0, mosaic.shape[1] - 2)
    iy = np.clip(np.floor(py).astype(int), 0, mosaic.shape[0] - 2)
    fx = np.clip(px - ix, 0, 1)[None, :]
    fy = np.clip(py - iy, 0, 1)[:, None]
    a = mosaic[iy[:, None], ix[None, :]]
    b = mosaic[iy[:, None], ix[None, :] + 1]
    c = mosaic[iy[:, None] + 1, ix[None, :]]
    d = mosaic[iy[:, None] + 1, ix[None, :] + 1]
    grid = (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

    quantised = np.clip(np.round((grid + OFFSET) * SCALE), 0, 65535).astype("<u2")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "terrain.bin").write_bytes(quantised.tobytes())
    meta = {"lon0": LON0, "lon1": LON1, "lat0": LAT0, "lat1": LAT1, "width": WIDTH, "height": height,
            "offset": OFFSET, "scale": SCALE, "cos_lat": COS_LAT, "min": float(grid.min()), "max": float(grid.max()),
            "source": "Terrain Tiles on AWS Open Data (Terrarium, zoom 9: SRTM, NASADEM, EU-DEM, ETOPO1)"}
    (OUT / "terrain.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(f"terrain.bin {quantised.nbytes // 1024} KB, {WIDTH}x{height}, {grid.min():.0f}..{grid.max():.0f} m")


if __name__ == "__main__":
    sys.exit(main())
