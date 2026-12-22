#!/usr/bin/env python3
"""Build data/code-boundaries.json: real NANP area-code region shapes.

Source: 1ec5/nanp-boundaries area-codes.geojson (97 MB), which republishes
"North America Telephone Area Code Boundaries", UCLA Geoportal,
Oct 14 2015, public domain (HSIP/HIFLD lineage, ~2007-era geometry).
Andrew approved processing it Dec 22, 2026 ("snag what we can before it
goes offline") - the simplified result is bundled in the app, no runtime
dependency on the source staying up.

Usage: build_code_boundaries.py /path/to/area-codes.geojson

Simplification: Douglas-Peucker per ring, tolerance 0.015 degrees
(~1.7 km), coordinates rounded to 3 decimals, sliver polygons/holes
under 0.0008 deg^2 dropped. 2.16M source points -> ~45k, ~0.8 MB.

Coverage merge with data/area-codes.json (454 mapped codes):
- 335 codes have their own polygon in the dataset ("real").
- 118 newer codes are overlays: they share an existing code's territory,
  so they attach to that territory's feature ("overlay", codes list).
- 721 (Sint Maarten) has neither; the client draws its Voronoi
  approximation and labels it approximate.
One feature per territory (not per code) so overlay duplicates never
stack translucent polygons on the globe.
"""
import json
import math
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOL = 0.015
MIN_AREA = 0.0008


def dp(pts, tol):
    """Iterative Douglas-Peucker on an open polyline."""
    if len(pts) <= 2:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        ax, ay = pts[i]
        bx, by = pts[j]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy) or 1e-12
        dmax, idx = -1, -1
        for k in range(i + 1, j):
            px, py = pts[k]
            d = abs((px - ax) * dy - (py - ay) * dx) / length
            if d > dmax:
                dmax, idx = d, k
        if dmax > tol:
            keep[idx] = True
            stack.append((i, idx))
            stack.append((idx, j))
    return [p for p, k in zip(pts, keep) if k]


def ring_area(r):
    return abs(sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1]
                   for i in range(len(r) - 1))) / 2


def simplify_ring(r):
    pts = r[:-1] if len(r) > 1 and r[0] == r[-1] else r
    if len(pts) > 3:
        ax, ay = pts[0]
        fi = max(range(len(pts)),
                 key=lambda i: (pts[i][0] - ax) ** 2 + (pts[i][1] - ay) ** 2)
        s = dp(pts[:fi + 1], TOL) + dp(pts[fi:] + [pts[0]], TOL)[1:]
    else:
        s = pts + [pts[0]] if pts else []
    out = []
    for x, y in s:
        p = [round(x, 3), round(y, 3)]
        if not out or out[-1] != p:
            out.append(p)
    if len(out) >= 4:
        if out[0] != out[-1]:
            out.append(out[0])
        return out
    return None


def simplify_geom(g):
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    out = []
    for poly in polys:
        rings = []
        for ri, r in enumerate(poly):
            if ri > 0 and ring_area(r) < MIN_AREA:
                continue  # tiny hole
            s = simplify_ring(r)
            if s:
                rings.append(s)
        if rings and ring_area(rings[0]) >= MIN_AREA:
            out.append(rings)
    if not out:
        return None
    if len(out) == 1:
        return {"type": "Polygon", "coordinates": out[0]}
    return {"type": "MultiPolygon", "coordinates": out}


def main():
    src = json.load(open(sys.argv[1]))
    codes = json.load(open(os.path.join(BASE, "data/area-codes.json")))["codes"]
    mapped = {c["code"]: c for c in codes if c.get("lat") is not None}

    features = {}
    for f in src["features"]:
        npa = f["properties"]["NPA"]
        if npa in features:
            continue  # 270 appears twice; first is the pre-split shape
        g = simplify_geom(f["geometry"])
        if g:
            features[npa] = {"type": "Feature",
                             "properties": {"kind": "cell", "code": npa,
                                            "codes": [npa], "src": "real"},
                             "geometry": g}

    overlay = {}
    for code, c in mapped.items():
        if code in features:
            continue
        for o in c.get("overlays") or []:
            if o in features:
                features[o]["properties"]["codes"].append(code)
                overlay[code] = o
                break
    fallback = sorted(set(mapped) - set(features) - set(overlay))

    out = {
        "source": "North America Telephone Area Code Boundaries, UCLA "
                  "Geoportal (Oct 14, 2015), public domain, via "
                  "1ec5/nanp-boundaries; simplified (Douglas-Peucker "
                  "0.015 deg) Dec 22, 2026",
        "coverage": {"mapped": len(mapped), "real": len(features),
                     "overlay": len(overlay), "fallback": fallback},
        "type": "FeatureCollection",
        "features": sorted(features.values(),
                           key=lambda f: f["properties"]["code"]),
    }
    path = os.path.join(BASE, "data/code-boundaries.json")
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    pts = 0
    for f in out["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        pts += sum(len(r) for p in polys for r in p)
    print(f"real={len(features)} overlay={len(overlay)} fallback={fallback} "
          f"points={pts} bytes={os.path.getsize(path)}")


if __name__ == "__main__":
    main()
