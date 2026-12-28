"""Package existing results and projected paths without rebuilding the raster atlas."""
import json

import pandas as pd

from governorates import ROOT, OUT, clip, polygons


def export_governorates():
    zones, _ = clip()
    data = {}
    for key, (geom, info) in zones.items():
        rings = [ring for poly in polygons(geom) for ring in [poly.exterior, *poly.interiors]]
        path = "".join("M"+" ".join(f"{x:.1f},{-y:.1f}" for x, y in ring.coords)+"Z"
                       for ring in rings)
        data[key] = dict(info, path=path, cover={}, change={}, pressure={})
    for file, group in [("land_cover", "cover"), ("changes", "change"), ("vulnerability", "pressure")]:
        frame = pd.read_csv(OUT/f"governorate_{file}.csv")
        for row in json.loads(frame.to_json(orient="records")):
            key = row.pop("id")
            if key == "GAP":
                continue
            period = str(row["year"]) if "year" in row else f"{row['start']}–{row['end']}"
            data[key][group][period] = {k: v for k, v in row.items()
                                        if k not in {"pixels", "name", "area_km2", "coverage_pct"}}
    path = ROOT/"docs/assets/governorates.json"
    path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False), encoding="utf8")
    print("Governorates (bytes):", path.stat().st_size)


if __name__ == "__main__":
    export_governorates()
