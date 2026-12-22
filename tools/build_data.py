#!/usr/bin/env python3
"""Build data/area-codes.json + data/boundaries.json.

Sources (see README):
- Area codes: BlueRival/areacodes src/data.ts (MIT), itself built from NANPA,
  CNAC and GeoNames (CC BY 4.0). Pass its path as argv[1].
- Boundaries: states.geojson / countries.geojson from Andrew's Earth & Mars
  Globe (Natural Earth-derived). Pass their paths as argv[2], argv[3].
Output is committed so the service runs with no network dependency.
"""
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

# Friendly descriptors for a few codes whose dataset "main city" undersells
# the region people actually ask about. Display-only.
NOTES = {
    "516": "Nassau County, Long Island",
    "363": "Nassau County, Long Island (overlay)",
    "631": "Suffolk County, Long Island",
    "212": "Manhattan, New York City",
    "646": "Manhattan, New York City (overlay)",
    "718": "Brooklyn / Queens / Bronx / Staten Island",
    "347": "Brooklyn / Queens / Bronx / Staten Island (overlay)",
    "917": "New York City (overlay)",
    "313": "Detroit",
    "616": "Grand Rapids / West Michigan",
    "269": "Southwest Michigan (Kalamazoo / Battle Creek)",
    "517": "Lansing / central Michigan",
    "231": "Northwest Michigan (Traverse City)",
    "906": "Upper Peninsula, Michigan",
}

NA_COUNTRIES = {"United States of America", "United States", "Canada", "Mexico"}


def build_codes(src: Path):
    rows = []
    for line in src.read_text().splitlines():
        line = line.strip().rstrip(",")
        if line.startswith('["'):
            rows.append(json.loads(line))
    codes = []
    for code, typ, country, region, region_name, city, loc, overlays in rows:
        codes.append({
            "code": code, "type": typ, "country": country, "region": region,
            "regionName": region_name, "city": city,
            "lat": loc[0] if loc else None, "lng": loc[1] if loc else None,
            "overlays": overlays, "note": NOTES.get(code),
        })
    return codes


def slim_ring(ring, nd=2):
    out, last = [], None
    for x, y in ring:
        p = [round(x, nd), round(y, nd)]
        if p != last:
            out.append(p)
            last = p
    return out


def slim_geom(geom):
    if geom["type"] == "Polygon":
        return {"type": "Polygon",
                "coordinates": [slim_ring(r) for r in geom["coordinates"]]}
    if geom["type"] == "MultiPolygon":
        polys = [[slim_ring(r) for r in poly] for poly in geom["coordinates"]]
        # Drop tiny island fragments to keep the payload phone-friendly.
        polys = [p for p in polys if len(p[0]) >= 4]
        return {"type": "MultiPolygon", "coordinates": polys}
    return geom


def build_boundaries(states_src: Path, countries_src: Path):
    states = json.loads(states_src.read_text())["features"]
    feats = []
    for f in states:
        p = f["properties"]
        if p.get("a") in NA_COUNTRIES:
            feats.append({"type": "Feature",
                          "properties": {"name": p["n"], "country": p["a"],
                                         "lat": p["y"], "lng": p["x"]},
                          "geometry": slim_geom(f["geometry"])})
    countries = json.loads(countries_src.read_text())["features"]
    labels = [{"name": f["properties"]["n"], "lat": f["properties"]["y"],
               "lng": f["properties"]["x"], "rank": f["properties"].get("r", 5)}
              for f in countries]
    return {"type": "FeatureCollection", "features": feats}, labels


def main():
    codes = build_codes(Path(sys.argv[1]))
    boundaries, labels = build_boundaries(Path(sys.argv[2]), Path(sys.argv[3]))
    out = BASE / "data"
    out.mkdir(exist_ok=True)
    (out / "area-codes.json").write_text(json.dumps(
        {"source": "BlueRival/areacodes (MIT) from NANPA + CNAC + GeoNames CC BY 4.0",
         "count": len(codes), "codes": codes}, separators=(",", ":")))
    (out / "boundaries.json").write_text(json.dumps(boundaries, separators=(",", ":")))
    (out / "countries.json").write_text(json.dumps(labels, separators=(",", ":")))
    print(f"codes={len(codes)} boundaries={len(boundaries['features'])} countries={len(labels)}")


if __name__ == "__main__":
    main()
