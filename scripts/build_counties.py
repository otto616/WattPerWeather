"""Build the static county reference data used by the platform.

Downloads the official county boundaries of Catalonia (Generalitat open data,
dataset ``aasi-gwnd``) once and derives two committed files:

* ``backend/wpw/core/data/counties.json``: code, name, capital, area and the
  coordinates used to query Open-Meteo (one weather point and several river
  sampling points per county).
* ``web/public/data/comarques.geojson``: simplified polygons for the map.

This is reference data, not one of the two ingested sources, so it is built
offline and versioned instead of being fetched at runtime.

Usage:  python scripts/build_counties.py
"""

from __future__ import annotations

import json
import math
import urllib.request
from pathlib import Path

DATASET_URL = "https://analisi.transparenciacatalunya.cat/resource/aasi-gwnd.json?$limit=100"
ROOT = Path(__file__).resolve().parents[1]
COUNTIES_OUT = ROOT / "backend" / "wpw" / "core" / "data" / "counties.json"
GEOJSON_OUT = ROOT / "web" / "public" / "data" / "comarques.geojson"

SIMPLIFY_TOLERANCE_DEG = 0.004  # ~400 m: enough detail for a county map
RIVER_GRID = 5  # 5x5 candidate grid per county for river sampling points
MAX_RIVER_POINTS = 6


def perpendicular_distance(point, start, end):
    """Distance from ``point`` to the segment start-end (planar approximation)."""
    if start == end:
        return math.dist(point, start)
    (x, y), (x1, y1), (x2, y2) = point, start, end
    numerator = abs((y2 - y1) * x - (x2 - x1) * y + x2 * y1 - y2 * x1)
    return numerator / math.dist(start, end)


def simplify(points, tolerance):
    """Ramer-Douglas-Peucker line simplification (iterative)."""
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        max_dist, index = 0.0, first
        for i in range(first + 1, last):
            dist = perpendicular_distance(points[i], points[first], points[last])
            if dist > max_dist:
                max_dist, index = dist, i
        if max_dist > tolerance:
            keep[index] = True
            stack.append((first, index))
            stack.append((index, last))
    return [p for p, k in zip(points, keep) if k]


def ring_area(ring):
    """Signed planar area of a ring (shoelace formula)."""
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:])) / 2


def point_in_ring(x, y, ring):
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def point_in_multipolygon(x, y, polygons):
    for polygon in polygons:
        outer, holes = polygon[0], polygon[1:]
        if point_in_ring(x, y, outer) and not any(point_in_ring(x, y, h) for h in holes):
            return True
    return False


def centroid(polygons):
    """Area-weighted centroid of the outer rings."""
    total, cx, cy = 0.0, 0.0, 0.0
    for polygon in polygons:
        ring = polygon[0]
        for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
            cross = x1 * y2 - x2 * y1
            total += cross
            cx += (x1 + x2) * cross
            cy += (y1 + y2) * cross
    total /= 2
    return cx / (6 * total), cy / (6 * total)


def interior_grid(polygons, size):
    xs = [p[0] for poly in polygons for p in poly[0]]
    ys = [p[1] for poly in polygons for p in poly[0]]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    points = []
    for i in range(size):
        for j in range(size):
            x = min_x + (i + 0.5) * (max_x - min_x) / size
            y = min_y + (j + 0.5) * (max_y - min_y) / size
            if point_in_multipolygon(x, y, polygons):
                points.append((x, y))
    return points


def weather_point(polygons):
    """Centroid if it lies inside the county, otherwise the closest interior point."""
    cx, cy = centroid(polygons)
    if point_in_multipolygon(cx, cy, polygons):
        return cx, cy
    candidates = interior_grid(polygons, 15)
    return min(candidates, key=lambda p: math.dist(p, (cx, cy)))


def spread_points(points, count):
    """Pick ``count`` points far from each other (greedy farthest-point sampling)."""
    if len(points) <= count:
        return points
    chosen = [points[0]]
    while len(chosen) < count:
        chosen.append(max(points, key=lambda p: min(math.dist(p, c) for c in chosen)))
    return chosen


def main() -> None:
    with urllib.request.urlopen(DATASET_URL, timeout=120) as response:  # noqa: S310
        rows = json.load(response)

    counties, features = [], []
    for row in sorted(rows, key=lambda r: r["codicomar"]):
        polygons = row["georefer_ncia"]["coordinates"]
        lon, lat = weather_point(polygons)
        river_points = spread_points(interior_grid(polygons, RIVER_GRID), MAX_RIVER_POINTS)
        counties.append(
            {
                "code": row["codicomar"],
                "name": row["nomcomar"],
                "capital": row["capcomar"],
                "area_km2": round(float(row["areac5000"]), 2),
                "lat": round(lat, 4),
                "lon": round(lon, 4),
                "river_points": [[round(y, 4), round(x, 4)] for x, y in river_points],
            }
        )

        simplified = []
        for polygon in polygons:
            rings = [simplify(ring, SIMPLIFY_TOLERANCE_DEG) for ring in polygon]
            rings = [[[round(x, 4), round(y, 4)] for x, y in r] for r in rings if len(r) >= 4]
            if rings and abs(ring_area(rings[0])) > 1e-5:
                simplified.append(rings)
        features.append(
            {
                "type": "Feature",
                "properties": {"code": row["codicomar"], "name": row["nomcomar"]},
                "geometry": {"type": "MultiPolygon", "coordinates": simplified},
            }
        )

    COUNTIES_OUT.parent.mkdir(parents=True, exist_ok=True)
    GEOJSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    COUNTIES_OUT.write_text(json.dumps(counties, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    GEOJSON_OUT.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"{len(counties)} counties written to {COUNTIES_OUT.relative_to(ROOT)}")
    print(f"GeoJSON written to {GEOJSON_OUT.relative_to(ROOT)} ({GEOJSON_OUT.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
